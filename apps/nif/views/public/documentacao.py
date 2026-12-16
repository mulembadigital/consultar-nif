"""Manual de instruções público (página de documentação)."""
from django.shortcuts import render
from django.utils import timezone

SEO = {
    "title": "Documentação e manual de instruções",
    "description": (
        "Manual do Consultar NIF: como consultar um NIF na interface, usar a API JSON, "
        "interpretar os códigos de erro, integrar no seu sistema e proteger dados."
    ),
    "type": "article",
}


def documentacao_view(request):
    return render(
        request,
        "nif/documentacao.html",
        {"seo": SEO, "atualizado_em": timezone.localdate()},
    )
