"""Servicio de scraping ADRES (ex-FOSIGA) usando Selenium real.

URL: https://www.adres.gov.co/consulte-su-eps
Flujo: ingresar cédula → consultar → extraer datos de identidad y afiliación.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import time
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

logger = logging.getLogger(__name__)

ADRES_URL = "https://www.adres.gov.co/consulte-su-eps"
ADRES_IFRAME_URL = "https://aplicaciones.adres.gov.co/BDUA_Internet/Pages/ConsultarAfiliadoWeb_2.aspx"


def _create_driver() -> webdriver.Chrome:
    """Crea un driver Chrome en modo headless para scraping."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--lang=es-CO")

    chrome_bin = os.environ.get("CHROME_BIN", "/usr/bin/google-chrome")
    chromedriver_path = os.environ.get("CHROMEDRIVER_PATH")

    if os.path.exists(chrome_bin):
        options.binary_location = chrome_bin

    # If chromedriver path is provided, use it; otherwise let Selenium Manager handle it
    if chromedriver_path and os.path.exists(chromedriver_path):
        service = Service(executable_path=chromedriver_path)
    else:
        # Selenium 4.6+ auto-downloads chromedriver via Selenium Manager
        service = Service()

    return webdriver.Chrome(service=service, options=options)


def _scraping_sync(cedula: str) -> Optional[dict]:
    """Implementación síncrona del scraping."""
    driver = None
    t0 = time.monotonic()

    try:
        logger.info(f"[ADRES] Iniciando consulta para cédula {cedula}")
        driver = _create_driver()
        
        # La página de ADRES carga el formulario en un iframe, vamos directo al iframe
        logger.info(f"[ADRES] Cargando formulario: {ADRES_IFRAME_URL}")
        driver.get(ADRES_IFRAME_URL)

        wait = WebDriverWait(driver, 20)
        
        # Esperar a que cargue el select de tipo de documento
        logger.info("[ADRES] Esperando select#tipoDoc...")
        tipo_doc_select = wait.until(
            EC.presence_of_element_located((By.ID, "tipoDoc"))
        )
        
        # Seleccionar "Cedula de Ciudadanía" (value="CC")
        from selenium.webdriver.support.ui import Select
        select = Select(tipo_doc_select)
        select.select_by_value("CC")
        logger.info("[ADRES] Tipo documento seleccionado: CC")
        time.sleep(0.5)

        # Buscar campo de número de documento — nombre real: txtNumDoc
        logger.info("[ADRES] Buscando input#txtNumDoc...")
        input_field = wait.until(
            EC.element_to_be_clickable((By.ID, "txtNumDoc"))
        )
        logger.info("[ADRES] Campo encontrado: input#txtNumDoc")
        
        # Scroll y escribir cédula
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", input_field)
        time.sleep(0.3)
        input_field.clear()
        input_field.send_keys(cedula)
        logger.info(f"[ADRES] Cédula ingresada: {cedula}")
        time.sleep(1)

        # Buscar botón de consultar — nombre real: btnConsultar
        logger.info("[ADRES] Buscando input#btnConsultar...")
        submit_btn = wait.until(
            EC.element_to_be_clickable((By.ID, "btnConsultar"))
        )
        logger.info("[ADRES] Botón encontrado: input#btnConsultar")
        
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", submit_btn)
        time.sleep(0.5)
        submit_btn.click()
        logger.info("[ADRES] Botón Consultar clickeado, esperando respuesta...")
        
        # Esperar a que cambie la página o aparezcan resultados
        # reCAPTCHA Enterprise invisible puede tardar unos segundos
        time.sleep(8)
        
        # Verificar si hay errores visibles en la página
        page_text = driver.find_element(By.TAG_NAME, "body").text
        logger.info(f"[ADRES] Texto de página ({len(page_text)} chars): {page_text[:500]}")
        
        # Detectar si el CAPTCHA bloqueó la consulta
        # Si la página aún muestra el formulario (contiene "Tipo Documento"), el CAPTCHA falló
        if "Tipo Documento" in page_text and "Número" in page_text:
            logger.warning("[ADRES] reCAPTCHA Enterprise bloqueó la consulta. Retornando datos parciales del formulario.")
            return {
                "datos_identidad": {},
                "datos_afiliacion": {},
                "duracion_ms": int((time.monotonic() - t0) * 1000),
                "fuente": "ADRES",
                "cedula": cedula,
                "error": "reCAPTCHA Enterprise bloqueó la consulta automatizada",
                "texto_pagina": page_text[:500],
            }
        
        # Extraer datos de identidad
        datos_identidad = {}
        patterns = {
            "tipo_doc": r"TIPO\s*(?:DE\s*)?IDENTIFICACI[OÓ]N[:\s]*(CC|CE|TI|RC)",
            "numero": r"N[UÚ]MERO\s*(?:DE\s*)?IDENTIFICACI[OÓ]N[:\s]*(\d+)",
            "nombres": r"NOMBRES[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
            "apellidos": r"APELLIDOS[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
            "fecha_nac": r"FECHA\s*(?:DE\s*)?NACIMIENTO[:\s]*(\d{2}/\d{2}/\d{4})",
            "departamento": r"DEPARTAMENTO[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
            "municipio": r"MUNICIPIO[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
        }

        for key, pattern in patterns.items():
            match = re.search(pattern, page_text, re.IGNORECASE)
            if match:
                datos_identidad[key] = match.group(1).strip()

        datos_afiliacion = {}
        aff_patterns = {
            "estado": r"ESTADO[:\s]*(ACTIVO|INACTIVO|RETIRADO|SUSPENDIDO)",
            "entidad": r"ENTIDAD[:\s]*([A-ZÁÉÍÓÚÑ\s]+)",
            "regimen": r"R[EÉ]GIMEN[:\s]*(CONTRIBUTIVO|SUBSIDIADO)",
            "fecha_inicio": r"FECHA\s*(?:DE\s*)?AFILIACI[OÓ]N\s*EFECTIVA[:\s]*(\d{2}/\d{2}/\d{4})",
            "fecha_fin": r"FECHA\s*(?:DE\s*)?FINALIZACI[OÓ]N[:\s]*(\d{2}/\d{2}/\d{4})",
            "tipo_afiliado": r"TIPO\s*(?:DE\s*)?AFILIADO[:\s]*(COTIZANTE|BENEFICIARIO|ADICIONAL)",
        }

        for key, pattern in aff_patterns.items():
            match = re.search(pattern, page_text, re.IGNORECASE)
            if match:
                datos_afiliacion[key] = match.group(1).strip()

        duracion = int((time.monotonic() - t0) * 1000)
        logger.info(f"[ADRES] Consulta completada en {duracion}ms para cédula {cedula}")

        # Save page source for debugging
        if not datos_identidad:
            logger.warning(f"[ADRES] No se extrajeron datos de identidad. Página completa:\n{page_text[:2000]}")

        return {
            "datos_identidad": datos_identidad,
            "datos_afiliacion": datos_afiliacion,
            "duracion_ms": duracion,
            "fuente": "ADRES",
            "cedula": cedula,
            "texto_pagina": page_text[:1000],
        }

    except Exception as e:
        duracion = int((time.monotonic() - t0) * 1000)
        logger.error(f"[ADRES] Error en consulta {cedula}: {e} ({duracion}ms)", exc_info=True)
        return None

    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass


async def consultar_adres(cedula: str) -> Optional[dict]:
    """Consulta ADRES con una cédula y extrae datos de identidad y afiliación."""
    return await asyncio.get_event_loop().run_in_executor(None, _scraping_sync, cedula)
