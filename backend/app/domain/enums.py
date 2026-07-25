"""Enumeraciones del dominio de afiliación y crédito Colsubsidio."""

import enum


class CategoriaAfiliacion(str, enum.Enum):
    """Categorías de afiliación según rango salarial."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"


class RegimenEPS(str, enum.Enum):
    CONTRIBUTIVO = "CONTRIBUTIVO"
    SUBSIDIADO = "SUBSIDIADO"


class EstadoAfiliado(str, enum.Enum):
    ACTIVO = "ACTIVO"
    RETIRADO = "RETIRADO"
    SUSPENDIDO = "SUSPENDIDO"


class TipoAfiliado(str, enum.Enum):
    COTIZANTE = "COTIZANTE"
    BENEFICIARIO = "BENEFICIARIO"
    ADICIONAL = "ADICIONAL"


class FuenteDato(str, enum.Enum):
    """Fuentes de datos para enriquecimiento y auditoría."""

    ADRES = "ADRES"
    INFOFINDER = "INFOFINDER"
    REGLAS_NEGOCIO = "REGLAS_NEGOCIO"
    BD_INTERNA = "BD_INTERNA"


class TipoEvento(str, enum.Enum):
    QUERY = "QUERY"
    RESPONSE = "RESPONSE"
    ERROR = "ERROR"
    ENRIQUECIMIENTO = "ENRIQUECIMIENTO"
    OFERTA = "OFERTA"


class EstadoEvento(str, enum.Enum):
    OK = "OK"
    ERROR = "ERROR"
    PENDING = "PENDING"


class ProductoCredito(str, enum.Enum):
    """Productos del portafolio Colsubsidio."""

    CUPO_ROTATIVO = "Cupo Rotativo"
    CREDITO_MUJER = "Crédito Mujer"
    COMPRA_CARTERA = "Compra de Cartera"
    EDUCACION = "Crédito Educación"
    VIVIENDA = "Crédito Vivienda"
    MICROCRÉDITO = "Microcrédito"
