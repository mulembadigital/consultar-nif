"""Regras de negócio da consulta de NIF: normalização, cache, provedor e registo."""
from __future__ import annotations

import logging
import re

from django.conf import settings
from django.core.cache import cache

from .models import ConsultaNif
from .providers import NifInvalid, NifNotFound, NifProviderUnavailable, NifResult, get_provider

logger = logging.getLogger("apps.nif")

_PADRAO_NIF = re.compile(r"^[0-9A-Z]{9,15}$")


def normalizar_nif(valor: str) -> str:
    """Remove espaços/separadores, passa a maiúsculas e valida 9–15 caracteres alfanuméricos."""
    normalizado = re.sub(r"[^0-9A-Za-z]", "", valor or "").upper()
    if not _PADRAO_NIF.match(normalizado):
        raise NifInvalid("NIF inválido. Deve ter entre 9 e 15 caracteres alfanuméricos.")
    return normalizado


def _cache_key(nif: str) -> str:
    return f"nif:lookup:{nif}"


def _registar(
    *,
    nif: str,
    resultado: NifResult | None = None,
    encontrado: bool = False,
    from_cache: bool = False,
    provider: str = "",
    erro: str = "",
) -> None:
    ConsultaNif.objects.create(
        nif=nif,
        nome=resultado.nome if resultado else "",
        tipo=resultado.tipo if resultado else "",
        estado=resultado.estado if resultado else "",
        regime_iva=resultado.regime_iva if resultado else "",
        residencia_fiscal=resultado.residencia_fiscal if resultado else "",
        inadimplente=resultado.inadimplente if resultado else "",
        encontrado=encontrado,
        from_cache=from_cache,
        provider=resultado.provider if resultado and resultado.provider else provider,
        erro=erro[:255],
    )


def consultar_nif(nif: str, *, provider=None, usar_cache: bool = True) -> tuple[NifResult, bool]:
    """Consulta um NIF e devolve `(resultado, veio_da_cache)`.

    Lança NifInvalid, NifNotFound ou NifProviderUnavailable.
    """
    normalizado = normalizar_nif(nif)
    chave = _cache_key(normalizado)

    if usar_cache:
        em_cache = cache.get(chave)
        if em_cache is not None:
            if em_cache.get("found"):
                dados = dict(em_cache["data"])
                resultado = NifResult(**dados)
                _registar(
                    nif=normalizado,
                    resultado=resultado,
                    encontrado=True,
                    from_cache=True,
                    provider=resultado.provider,
                )
                return resultado, True
            _registar(nif=normalizado, encontrado=False, from_cache=True, erro="NIF não encontrado (cache)")
            raise NifNotFound(em_cache.get("message") or "NIF não encontrado")

    provedor = provider or get_provider()
    try:
        resultado = provedor.lookup(normalizado)
    except NifNotFound as exc:
        if usar_cache:
            cache.set(
                chave,
                {"found": False, "message": str(exc) or "NIF não encontrado"},
                timeout=settings.NIF_NOT_FOUND_CACHE_TTL,
            )
        _registar(nif=normalizado, encontrado=False, provider=getattr(provedor, "name", ""), erro=str(exc))
        raise
    except NifProviderUnavailable as exc:
        logger.warning("Fonte indisponível para o NIF %s: %s", normalizado, exc)
        _registar(nif=normalizado, provider=getattr(provedor, "name", ""), erro=str(exc))
        raise

    if usar_cache:
        cache.set(
            chave,
            {"found": True, "data": resultado.as_dict()},
            timeout=settings.NIF_CACHE_TTL,
        )
    _registar(
        nif=normalizado,
        resultado=resultado,
        encontrado=True,
        from_cache=False,
        provider=resultado.provider or getattr(provedor, "name", ""),
    )
    return resultado, False
