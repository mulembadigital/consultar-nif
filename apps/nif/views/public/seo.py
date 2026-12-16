"""Ficheiros de descoberta para motores de busca e motores de resposta (SEO/AEO)."""
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

NOME_SITE = "Consultar NIF"
DESCRICAO_SITE = (
    "Consulta gratuita de NIF de contribuintes angolanos na fonte pública oficial "
    "(Portal do Contribuinte, AGT) com API JSON."
)


def _url(request, nome: str) -> str:
    return request.build_absolute_uri(reverse(nome))


def robots_txt(request):
    linhas = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /gestao/",
        "",
        "# Motores de resposta (AEO/GEO) explicitamente bem-vindos",
        "User-agent: GPTBot",
        "Allow: /",
        "User-agent: ChatGPT-User",
        "Allow: /",
        "User-agent: PerplexityBot",
        "Allow: /",
        "User-agent: ClaudeBot",
        "Allow: /",
        "User-agent: anthropic-ai",
        "Allow: /",
        "User-agent: Google-Extended",
        "Allow: /",
        "User-agent: Bingbot",
        "Allow: /",
        "",
        f"Sitemap: {_url(request, 'nif:sitemap')}",
    ]
    return HttpResponse("\n".join(linhas) + "\n", content_type="text/plain; charset=utf-8")


def sitemap_xml(request):
    hoje = timezone.localdate().isoformat()
    paginas = [
        ("nif:consulta", "1.0", "weekly"),
        ("nif:documentacao", "0.8", "weekly"),
    ]
    partes = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for nome, prioridade, frequencia in paginas:
        partes += [
            "  <url>",
            f"    <loc>{escape(_url(request, nome))}</loc>",
            f"    <lastmod>{hoje}</lastmod>",
            f"    <changefreq>{frequencia}</changefreq>",
            f"    <priority>{prioridade}</priority>",
            "  </url>",
        ]
    partes.append("</urlset>")
    return HttpResponse("\n".join(partes), content_type="application/xml; charset=utf-8")


def llms_txt(request):
    consulta = _url(request, "nif:consulta")
    documentacao = _url(request, "nif:documentacao")
    api = request.build_absolute_uri(reverse("nif:api_nif", args=["5000088927"]))
    linhas = [
        f"# {NOME_SITE}",
        f"> {DESCRICAO_SITE}",
        "",
        "## O que é",
        "Consulta um Número de Identificação Fiscal (NIF) de Angola e devolve nome,",
        "tipo de contribuinte (empresa ou singular), estado, regime de IVA,",
        "residência fiscal e situação de inadimplência. Os dados vêm do Portal do",
        "Contribuinte da Administração Geral Tributária (AGT).",
        "",
        "## Páginas",
        f"- [Consulta de NIF]({consulta}): formulário público de consulta por NIF.",
        f"- [Documentação e manual]({documentacao}): instruções, API, erros e FAQ.",
        "",
        "## API",
        f"- `GET {api}`: consulta um NIF e devolve JSON.",
        "- Resposta de sucesso: `{\"success\": true, \"data\": {...}, \"cached\": false}`.",
        "- Erros: `422 INVALID_NIF`, `404 NIF_NOT_FOUND`, `503 SOURCE_UNAVAILABLE`.",
        "- Autenticação opcional por `X-API-Key` ou `Authorization: Bearer <chave>`.",
        "",
        "## Factos úteis",
        "- A consulta básica é gratuita.",
        "- Resultados encontrados ficam em cache 24 horas; inexistentes 5 minutos.",
        "- Um `503` significa fonte indisponível, não NIF inexistente.",
        "",
        "## Atribuição",
        f'Por favor cite como: "{NOME_SITE} ({request.get_host()})"',
    ]
    return HttpResponse("\n".join(linhas) + "\n", content_type="text/plain; charset=utf-8")
