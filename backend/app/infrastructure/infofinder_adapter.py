"""Adaptador para INFOFINDER_PRO — OSINT real.

Usa las funciones del script INFOFINDER_PRO para:
- Análisis de email (breaches, redes sociales, Gravatar, GitHub)
- Scraping de usernames en múltiples plataformas
- Análisis de números de teléfono

Referencia: https://github.com/techenthusiast167/INFOFINDER_PRO
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import time
from typing import Optional

import aiohttp

logger = logging.getLogger(__name__)

# ─────────────────── Funciones de INFOFINDER_PRO ──────────────────
# Reimplementamos las funciones clave del script original para
# mantener limpio el código y evitar importar el script completo.


def validate_email_syntax(email: str) -> bool:
    """Valida sintaxis de email."""
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return re.match(pattern, email) is not None


def is_disposable(email: str) -> bool:
    """Detecta emails desechables."""
    disposable_domains = [
        "mailinator.com", "10minutemail.com", "guerrillamail.com",
        "throwawaymail.com", "tempmail.com", "yopmail.com",
        "fakeinbox.com", "temp-mail.org", "disposable.com",
        "trashmail.com", "sharklasers.com", "grr.la",
    ]
    domain = email.split("@")[1].lower()
    return domain in disposable_domains


def social_media_search(email: str) -> dict:
    """Genera URLs de búsqueda en redes sociales basadas en el email."""
    username = email.split("@")[0]
    return {
        "twitter": f"https://twitter.com/search?q={email}",
        "instagram": f"https://www.instagram.com/{username}/",
        "linkedin": f"https://www.linkedin.com/search/results/all/?keywords={email}",
        "facebook": f"https://www.facebook.com/search/top?q={email}",
        "medium": f"https://medium.com/@{username}",
        "telegram": f"https://t.me/{username}",
        "reddit": f"https://www.reddit.com/search/?q={email}",
    }


async def social_media_search_async(email: str) -> dict:
    """Genera URLs de búsqueda en redes sociales (alias async)."""
    return social_media_search(email)


async def social_media_scraper(username: str) -> dict:
    """Verifica existencia de username en múltiples plataformas."""
    platforms = {
        "Twitter": f"https://twitter.com/{username}",
        "Instagram": f"https://www.instagram.com/{username}/",
        "Facebook": f"https://www.facebook.com/{username}",
        "LinkedIn": f"https://www.linkedin.com/in/{username}",
        "YouTube": f"https://www.youtube.com/@{username}",
        "Reddit": f"https://www.reddit.com/user/{username}",
        "TikTok": f"https://www.tiktok.com/@{username}",
        "GitHub": f"https://github.com/{username}",
    }

    results = {}
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

    connector = aiohttp.TCPConnector(ssl=False, limit=10)
    async with aiohttp.ClientSession(connector=connector, headers=headers) as session:
        for platform, url in platforms.items():
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10), allow_redirects=False) as response:
                    results[platform] = {
                        "url": url,
                        "status_code": response.status,
                        "existe": response.status == 200,
                    }
            except Exception as e:
                results[platform] = {
                    "url": url,
                    "status_code": None,
                    "existe": False,
                    "error": str(e),
                }

    return results


def phone_analysis(phone_number: str) -> dict:
    """Analiza un número de teléfono (validación, operador, ubicación)."""
    try:
        import phonenumbers
        from phonenumbers import carrier, geocoder, timezone as tz

        parsed = phonenumbers.parse(phone_number, "CO")
        is_valid = phonenumbers.is_valid_number(parsed)

        return {
            "valido": is_valid,
            "formato_internacional": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
            "formato_nacional": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL),
            "pais": geocoder.description_for_number(parsed, "es"),
            "operador": carrier.name_for_number(parsed, "es"),
            "zona_horaria": ", ".join(tz.time_zones_for_number(parsed)),
        }
    except Exception as e:
        return {"valido": False, "error": str(e)}


def extract_name_from_email(email: str) -> Optional[str]:
    """Extrae un nombre potencial del email."""
    username = email.split("@")[0].lower()
    # Remover números
    username_no_numbers = re.sub(r"\d+", "", username)
    if not username_no_numbers:
        username_no_numbers = username
    # Separar por guiones, puntos, underscores
    parts = re.split(r"[-._]", username_no_numbers)
    if len(parts) >= 2:
        return " ".join(p.capitalize() for p in parts[:2])
    return username_no_numbers.capitalize()


async def gravatar_profile(email: str) -> Optional[dict]:
    """Busca perfil de Gravatar."""
    email_hash = hashlib.md5(email.strip().lower().encode()).hexdigest()
    url = f"https://www.gravatar.com/{email_hash}.json"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    return await response.json()
    except Exception:
        pass
    return None


def email_reputation(email: str) -> dict:
    """Evalúa reputación del email (sintaxis, dominio, desechable)."""
    domain = email.split("@")[1].lower()
    return {
        "email": email,
        "sintaxis_valida": validate_email_syntax(email),
        "desechable": is_disposable(email),
        "dominio": domain,
        "nombre_extraido": extract_name_from_email(email),
    }


# ─────────────────── Adaptador Principal ──────────────────────────
async def consultar_infofinder(
    email: Optional[str] = None,
    telefono: Optional[str] = None,
    username: Optional[str] = None,
) -> dict:
    """Consulta INFOFINDER_PRO con los datos disponibles.

    Retorna un diccionario con:
    - redes_sociales: URLs y estado de cada plataforma
    - reputacion_email: análisis del email
    - perfil_gravatar: datos de Gravatar si existe
    - analisis_telefono: datos del teléfono
    - riesgo_externo: BAJO/MEDIO/ALTO basado en hallazgos
    """
    return await _infofinder_async(email, telefono, username)


async def _infofinder_async(
    email: Optional[str] = None,
    telefono: Optional[str] = None,
    username: Optional[str] = None,
) -> dict:
    """Implementación async de INFOFINDER_PRO."""
    t0 = time.monotonic()
    resultados = {
        "fuente": "INFOFINDER_PRO",
        "redes_sociales": {},
        "reputacion_email": None,
        "perfil_gravatar": None,
        "analisis_telefono": None,
        "riesgo_externo": "BAJO",
    }

    try:
        # 1. Análisis de email
        if email:
            logger.info(f"[INFOFINDER] Analizando email: {email}")
            resultados["reputacion_email"] = email_reputation(email)
            resultados["redes_sociales"] = await social_media_search_async(email)
            resultados["perfil_gravatar"] = await gravatar_profile(email)

            # Si hay username diferente al del email, scrappear también
            if username and username != email.split("@")[0]:
                resultados["scraper_username"] = await social_media_scraper(username)

        # 2. Análisis de teléfono
        if telefono:
            logger.info(f"[INFOFINDER] Analizando teléfono: {telefono}")
            resultados["analisis_telefono"] = phone_analysis(telefono)

        # 3. Scraper de username
        if username and not email:
            logger.info(f"[INFOFINDER] Scraping username: {username}")
            resultados["scraper_username"] = await social_media_scraper(username)

        # 4. Calcular riesgo externo
        riesgo_score = 0
        if resultados["reputacion_email"]:
            if resultados["reputacion_email"]["desechable"]:
                riesgo_score += 30
            if not resultados["reputacion_email"]["sintaxis_valida"]:
                riesgo_score += 20

        if resultados["analisis_telefono"]:
            if not resultados["analisis_telefono"].get("valido", True):
                riesgo_score += 15

        if riesgo_score >= 40:
            resultados["riesgo_externo"] = "ALTO"
        elif riesgo_score >= 20:
            resultados["riesgo_externo"] = "MEDIO"
        else:
            resultados["riesgo_externo"] = "BAJO"

        duracion = int((time.monotonic() - t0) * 1000)
        resultados["duracion_ms"] = duracion
        logger.info(f"[INFOFINDER] Análisis completado en {duracion}ms | Riesgo: {resultados['riesgo_externo']}")

    except Exception as e:
        duracion = int((time.monotonic() - t0) * 1000)
        logger.error(f"[INFOFINDER] Error: {e} ({duracion}ms)", exc_info=True)
        resultados["error"] = str(e)
        resultados["duracion_ms"] = duracion

    return resultados
