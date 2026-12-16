# Consultar NIF

[![Django](https://img.shields.io/badge/Django-6.1-092e20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.12+-3776ab?logo=python&logoColor=white)](https://www.python.org/)
[![HTMX](https://img.shields.io/badge/HTMX-2-3366cc)](https://htmx.org/)
[![Tailwind + DaisyUI](https://img.shields.io/badge/Tailwind%20%2B%20DaisyUI-5-38bdf8?logo=tailwindcss&logoColor=white)](https://daisyui.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Aplicação web e API JSON para **consultar NIF de contribuintes angolanos** a partir
da fonte pública oficial (Portal do Contribuinte — AGT/Minfin). Devolve nome, tipo
de contribuinte, estado, regime de IVA, residência fiscal e situação de
inadimplência, com cache automático e distinção clara entre NIF inexistente e
fonte indisponível.

**Demo:** <https://dev-consultar-nif.mulemba.digital> · **API:** `GET /api/nif/<nif>/`

## Funcionalidades

- Página pública em HTMX: valida o NIF e mostra o cartão do contribuinte sem
  recarregar a página.
- Manual de instruções completo em `/documentacao/` (interface, API, erros, FAQ).
- Endpoint JSON para integração com outros sistemas, com códigos de erro
  semânticos (`404 NIF_NOT_FOUND` vs `503 SOURCE_UNAVAILABLE`).
- Cache de 24 h para resultados encontrados e 5 min para inexistentes.
- Registo de consultas em `ConsultaNif` (visível na página e no admin).
- Provider desacoplado (`NifProvider`) para trocar para o webservice oficial da AGT
  sem tocar em views/API/serviços.
- Admin Django em `/gestao/` e health check em `/healthz/`.
- SEO/AEO: meta tags, Open Graph, JSON-LD (WebApplication, FAQPage, TechArticle),
  `robots.txt`, `sitemap.xml` e `llms.txt`.
- Dockerfile de produção (gunicorn + whitenoise) e deploy em Coolify.

## Stack

- Python 3.12+, [uv](https://docs.astral.sh/uv/), Django 6
- django-htmx, django-cotton, django-environ, BeautifulSoup + requests
- HTMX 2, Alpine.js 3, Tailwind CSS + DaisyUI 5 (runtime local em `assets/`, sem
  passo de build); gunicorn + whitenoise em produção
- SQLite por omissão; suporta PostgreSQL via `DATABASE_URL`

## Documentação

- [Arquitetura](docs/ARQUITETURA.md) — fluxo, camadas, cache, semântica de erros e provider
- [Manual de instruções](docs/MANUAL.md) — guia completo de utilização (também em `/documentacao/`)
- [API](docs/API.md) — endpoint JSON, campos, erros, exemplos
- [Desenvolvimento](docs/DESENVOLVIMENTO.md) — setup, testes, variáveis de ambiente, adicionar provider AGT
- [Deploy](docs/DEPLOY.md) — Docker, Coolify, DNS/TLS e segurança

## Arranque rápido

```bash
cd consultar_nif
cp .env.example .env
uv sync
uv run manage.py migrate
uv run manage.py runserver
```

Abrir <http://127.0.0.1:8000/>. Admin: <http://127.0.0.1:8000/gestao/>.

```bash
uv run manage.py test apps.nif   # testes
uv run ruff check .              # lint
```

## API

```bash
curl "http://127.0.0.1:8000/api/nif/5000088927/"
```

```json
{
  "success": true,
  "data": {
    "nif": "5000088927",
    "nome": "ANGOHOST - PRESTAÇÃO DE SERVIÇOS, LDA",
    "tipo": "COLECTIVO - Empresa",
    "is_empresa": true,
    "estado": "Activo",
    "regime_iva": "Regime de Exclusão (Não factura IVA)",
    "residencia_fiscal": "Residente Fiscal",
    "inadimplente": "Sim",
    "provider": "portal_contribuinte",
    "extra": {}
  },
  "cached": false
}
```

| HTTP | `error` | Significado |
| --- | --- | --- |
| 422 | `INVALID_NIF` | Formato inválido (9–15 caracteres alfanuméricos) |
| 404 | `NIF_NOT_FOUND` | A fonte confirmou que o NIF não existe |
| 503 | `SOURCE_UNAVAILABLE` | Não foi possível confirmar agora — repetir mais tarde |
| 401 | `UNAUTHORIZED` | Só se `NIF_API_KEY` estiver definida |

Detalhes completos em [docs/API.md](docs/API.md).

## Como funciona a fonte

O provider por omissão consulta o [Portal do Contribuinte](https://portaldocontribuinte.minfin.gov.ao/consultar-nif-do-contribuinte)
(JSF/PrimeFaces): obtém o `javax.faces.ViewState`, submete o NIF e extrai os
campos do painel de resultado com BeautifulSoup. Em caso de NIF inexistente, lê a
mensagem do growl do PrimeFaces; em falha de rede ou resposta inesperada, levanta
`NifProviderUnavailable` (nunca é tratado como inexistente).

> **TLS:** nalguns ambientes a cadeia de certificados do portal está incompleta;
> o `.env` local usa `NIF_PORTAL_TLS_VERIFY=False` por esse motivo. Confirma em
> produção se a cadeia valida e mantém `True` sempre que possível.

Para passar a usar o webservice oficial da AGT com credenciais, basta criar um
novo provider em `apps/nif/providers/` e ativar `NIF_PROVIDER=agt` — ver
[docs/DESENVOLVIMENTO.md](docs/DESENVOLVIMENTO.md#adicionar-um-provider-ex-webservice-oficial-da-agt).

## Deploy

- **Coolify (Mulemba):** projecto `Consultar NIF`, app `consultar-nif`, em
  execução em <https://dev-consultar-nif.mulemba.digital> (HTTPS via
  Cloudflare/Traefik). Instruções em [docs/DEPLOY.md](docs/DEPLOY.md).
- **Repositório:** <https://github.com/mulembadigital/consultar-nif>
- Instruções de Docker, variáveis, DNS e TLS em [docs/DEPLOY.md](docs/DEPLOY.md).

## Estrutura

```
config/                 settings (base/dev/prod), urls, asgi/wsgi
apps/nif/
  models.py             ConsultaNif (registo de consultas)
  providers/            contrato + PortalContribuinteProvider
  services.py           normalização, cache, registo e orquestração
  views/public/         página HTMX, documentação, endpoint JSON, healthz, SEO
  templates/nif/        consulta.html, documentacao.html + partials/resultado.html
  tests/                parser, serviços, views, API
templates/              base.html + cotton/field.html
assets/                 CSS (DaisyUI) e JS (HTMX, Alpine, Tailwind runtime)
docs/                   arquitetura, API, desenvolvimento, deploy
Dockerfile, entrypoint.sh, Makefile
```

## Licença

[MIT](LICENSE) © 2026 Mulemba Digital
