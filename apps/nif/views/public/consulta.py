"""Página pública de consulta de NIF (HTMX)."""
from django.shortcuts import render

from apps.nif.providers import NifInvalid, NifNotFound, NifProviderUnavailable
from apps.nif.services import consultar_nif

SEO = {
    "title": "Consultar NIF de contribuinte em Angola",
    "description": (
        "Consulte gratuitamente os dados fiscais de um contribuinte angolano pelo NIF: "
        "nome, tipo, estado, regime de IVA e residência fiscal. Inclui API JSON."
    ),
    "type": "website",
}


def _consultar(request):
    """Executa a consulta a partir do POST e devolve o contexto do resultado."""
    nif = (request.POST.get("nif") or "").strip()
    contexto = {
        "nif": nif,
        "resultado": None,
        "from_cache": False,
        "erro": "",
        "erro_tipo": "",
        "nif_consultado": "",
    }
    if not nif:
        return contexto

    try:
        resultado, from_cache = consultar_nif(nif)
        contexto.update(
            resultado=resultado,
            from_cache=from_cache,
            nif_consultado=resultado.nif,
        )
    except NifInvalid as exc:
        contexto.update(erro=str(exc), erro_tipo="invalido", nif_consultado=nif.upper())
    except NifNotFound:
        contexto.update(
            erro="NIF não encontrado. Confirme o número e tente novamente.",
            erro_tipo="nao_encontrado",
            nif_consultado=nif.strip().upper(),
        )
    except NifProviderUnavailable:
        contexto.update(
            erro=(
                "Não foi possível confirmar o NIF agora (fonte temporariamente indisponível). "
                "Isto não significa que o NIF não exista — tente novamente dentro de momentos."
            ),
            erro_tipo="indisponivel",
            nif_consultado=nif.strip().upper(),
        )
    return contexto


def consulta_view(request):
    veio_post = request.method == "POST"
    if veio_post:
        contexto = _consultar(request)
        contexto["consultou"] = True
    else:
        contexto = {
            "nif": "",
            "resultado": None,
            "from_cache": False,
            "erro": "",
            "erro_tipo": "",
            "nif_consultado": "",
            "consultou": False,
        }

    if veio_post and request.htmx:
        return render(request, "nif/partials/resultado.html", contexto)

    contexto["seo"] = SEO
    return render(request, "nif/consulta.html", contexto)
