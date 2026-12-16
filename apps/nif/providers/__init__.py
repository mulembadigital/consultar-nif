"""Fábrica de provedores de consulta de NIF."""
from __future__ import annotations

from functools import lru_cache

from django.conf import settings

from .base import (
    NifError,
    NifInvalid,
    NifNotFound,
    NifProviderUnavailable,
    NifResult,
)
from .portal import PortalContribuinteProvider

__all__ = [
    "NifError",
    "NifInvalid",
    "NifNotFound",
    "NifProviderUnavailable",
    "NifResult",
    "get_provider",
]


@lru_cache(maxsize=1)
def _portal_provider() -> PortalContribuinteProvider:
    return PortalContribuinteProvider(
        page_url=settings.NIF_PORTAL_URL,
        timeout=settings.NIF_PORTAL_TIMEOUT,
        verify_tls=settings.NIF_PORTAL_TLS_VERIFY,
    )


def get_provider(nome: str | None = None):
    nome = nome or settings.NIF_PROVIDER
    if nome == "portal":
        return _portal_provider()
    raise NifProviderUnavailable(f"Provedor de NIF desconhecido: {nome!r}")
