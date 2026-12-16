from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def healthz_view(request):
    """Health check simples para Coolify/Docker."""
    return JsonResponse({"ok": True})
