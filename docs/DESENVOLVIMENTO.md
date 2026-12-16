# Desenvolvimento

## Requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- (opcional) Docker, para testar a imagem de produção

## Preparar o ambiente

```bash
cd consultar_nif
cp .env.example .env
uv sync
uv run manage.py migrate
uv run manage.py runserver
```

A app fica em <http://127.0.0.1:8000/>. O admin em <http://127.0.0.1:8000/gestao/>.

Para criar um superutilizador:

```bash
uv run manage.py createsuperuser
```

## Testes e qualidade

```bash
uv run manage.py test apps.nif      # 24 testes (parser, serviços, views, API)
uv run ruff check .                 # lint
```

Os testes não fazem chamadas de rede reais: usam um provider falso e HTML
sintético do portal para validar o parser.

## Modelo de configuração

Toda a configuração passa por variáveis de ambiente (lidas por `django-environ`
em `config/settings/base.py`). `.env` é ignorado pelo git; `.env.example` documenta
as chaves.

| Variável | Omissão | Descrição |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | valor inseguro | Obrigatório em produção. |
| `DJANGO_DEBUG` | `False` | `True` em `config.settings.dev`. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Lista separada por vírgulas. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | vazio | Origens HTTPS completas. |
| `DATABASE_URL` | `sqlite:///db.sqlite3` | Suporta PostgreSQL. |
| `NIF_PROVIDER` | `portal` | Nome do provider registado. |
| `NIF_CACHE_TTL` | `86400` | TTL de resultados encontrados (segundos). |
| `NIF_NOT_FOUND_CACHE_TTL` | `300` | TTL de inexistentes (segundos). |
| `NIF_PORTAL_URL` | portal oficial | URL da página de consulta. |
| `NIF_PORTAL_TIMEOUT` | `30` | Timeout HTTP (segundos). |
| `NIF_PORTAL_TLS_VERIFY` | `True` | Verificação TLS do portal. |
| `NIF_API_KEY` | vazio | Protege o endpoint JSON quando definida. |
| `NIF_RECENTES_LIMITE` | `8` | Linhas de histórico na página inicial. |
| `NIF_LOG_LEVEL` | `INFO` | Nível dos logs de `apps.nif`. |

## Nota sobre TLS no portal

O portal do contribuinte envia uma cadeia de certificados incompleta (falta a CA
intermédia da DigiCert) em alguns ambientes. Browsers completam a cadeia via AIA,
mas `requests`/OpenSSL falha com `unable to verify the first certificate`.

- Localmente, `.env` usa `NIF_PORTAL_TLS_VERIFY=False`.
- Em produção, se a cadeia validar no contentor, mantém `True`; caso contrário,
  define `False` conscientemente e revê quando o portal corrigir a cadeia.

## Adicionar um provider (ex.: webservice oficial da AGT)

1. Cria `apps/nif/providers/agt.py` com uma classe que implemente
   `lookup(self, nif: str) -> NifResult` (contrato em `providers/base.py`).
2. Levanta:
   - `NifNotFound` quando a AGT confirmar inexistência;
   - `NifProviderUnavailable` em timeout/erro HTTP/resposta inválida;
   - devolve `NifResult(..., provider="agt")` em sucesso.
3. Regista o provider em `apps/nif/providers/__init__.py` (`get_provider`) e define
   `NIF_PROVIDER=agt` no `.env`.

A cache, o registo no modelo, as views, a API e os testes existentes não precisam
de alterações.

## Estrutura do projecto

```
config/
  settings/{base,dev,prod}.py
  urls.py, asgi.py, wsgi.py
apps/nif/
  admin.py, models.py, selectors.py, services.py, urls.py
  providers/{base,portal}.py + __init__.py
  views/public/{consulta,api,health}.py
  templates/nif/{consulta.html, partials/resultado.html}
  tests/{test_portal_provider,test_services,test_views}.py
  migrations/0001_initial.py
templates/base.html + templates/cotton/field.html
assets/css/{daisyui,daisyui-themes,app}.css
assets/js/{htmx.min,alpine,tailwindcss}.js
docs/{ARQUITETURA,API,DEPLOY,DESENVOLVIMENTO}.md
Dockerfile, entrypoint.sh, Makefile, README.md
```
