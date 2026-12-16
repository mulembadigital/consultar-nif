"""Endpoint JSON para outros sistemas consultarem NIFs."""
from __future__ import annotations

import hmac

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from apps.nif.providers import NifInvalid, NifNotFound, NifProviderUnavailable
from apps.nif.services import consultar_nif


def _autorizado(request) -> bool:
    if not settings.NIF_API_KEY:
        return True
    chave = request.headers.get("X-API-Key", "").strip()
    auth = request.headers.get("Authorization", "").strip()
    if auth.lower().startswith("bearer "):
        chave = auth[7:].strip()
    return hmac.compare_digest(chave, settings.NIF_API_KEY)


def _erro(codigo: str, mensagem: str, status: int) -> JsonResponse:
    return JsonResponse({"success": False, "error": codigo, "message": mensagem}, status=status)


@require_GET
def api_consulta_nif(request, nif: str):
    if not _autorizado(request):
        resposta = _erro("UNAUTHORIZED", "API key em falta ou inválida.", 401)
        resposta["WWW-Authenticate"] = "Bearer"
        return resposta

    try:
        resultado, from_cache = consultar_nif(nif)
    except NifInvalid as exc:
        return _erro("INVALID_NIF", str(exc), 422)
    except NifNotFound:
        return _erro("NIF_NOT_FOUND", "NIF confirmado como inexistente pela fonte.", 404)
    except NifProviderUnavailable:
        return _erro(
            "SOURCE_UNAVAILABLE",
            "Não foi possível confirmar o NIF agora. Repita a consulta mais tarde.",
            503,
        )

    return JsonResponse(
        {"success": True, "data": resultado.as_dict(), "cached": from_cache},
        json_dumps_params={"ensure_ascii": False},
    )
