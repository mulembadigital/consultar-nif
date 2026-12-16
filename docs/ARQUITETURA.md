# Arquitetura

## Visão geral

```
Browser / Sistema cliente
        │  HTML+HTMX                JSON (GET /api/nif/<nif>/)
        ▼                                    ▼
┌─────────────────────────────────────────────────────────┐
│ Django 6 (apps.nif)                                     │
│  views → services (cache + regras) → providers          │
│             │                          │                │
│             ▼                          ▼                │
│        Django cache            PortalContribuinteProvider│
│      (LocMem; TTL config.)     (JSF/PrimeFaces client)  │
│             │                          │                │
│             ▼                          ▼                │
│     ConsultaNif (SQLite)      Portal do Contribuinte    │
│       (histórico)             (AGT/Minfin — público)    │
└─────────────────────────────────────────────────────────┘
```

O projecto segue uma separação simples em camadas, unidirecional:

```
views → services → providers → fonte externa
views → models (registo de consultas)
```

## Apps e módulos

| Módulo | Responsabilidade |
| --- | --- |
| `apps/nif/models.py` | `ConsultaNif`: registo de cada consulta (NIF, nome, tipo, estado, regime, residência, inadimplente, cache, provider, erro). |
| `apps/nif/providers/base.py` | Contrato `NifProvider.lookup(nif) -> NifResult` e exceções de domínio (`NifInvalid`, `NifNotFound`, `NifProviderUnavailable`). |
| `apps/nif/providers/portal.py` | Cliente HTTP do Portal do Contribuinte: obtém `ViewState`, submete o formulário, faz parsing com BeautifulSoup. |
| `apps/nif/services.py` | Normalização do NIF, cache, chamada ao provider, distinção de erros e registo. |
| `apps/nif/views/public/consulta.py` | Página pública e resposta parcial HTMX. |
| `apps/nif/views/public/api.py` | Endpoint JSON, autenticação opcional por API key. |
| `apps/nif/views/public/documentacao.py` | Manual de instruções público (`/documentacao/`). |
| `apps/nif/views/public/seo.py` | `robots.txt`, `sitemap.xml` e `llms.txt` (SEO/AEO). |
| `apps/nif/views/public/health.py` | `GET /healthz/` para health checks de infraestrutura. |

## Fluxo de uma consulta

1. A view recebe o NIF (formulário HTMX ou endpoint JSON).
2. `services.consultar_nif` normaliza: remove separadores, passa a maiúsculas e
   exige 9–15 caracteres alfanuméricos. Falha com `NifInvalid`.
3. Verifica a cache:
   - chave `nif:lookup:<nif>`;
   - sucesso → `NifResult` (TTL `NIF_CACHE_TTL`, por omissão 24 h);
   - inexistente → `NifNotFound` (TTL `NIF_NOT_FOUND_CACHE_TTL`, 5 min).
4. Em falta de cache, chama o provider configurado (`NIF_PROVIDER`).
5. Consoante a resposta:
   - sucesso → guarda em cache, regista em `ConsultaNif` e devolve `(resultado, from_cache)`;
   - `NifNotFound` → guarda em cache negativa, regista e propaga;
   - `NifProviderUnavailable` → **não** guarda em cache, regista e propaga.
6. A view traduz em:
   - HTMX: cartão de resultado ou alerta apropriado;
   - JSON: `200`, `404`, `422`, `503` (ver `API.md`).

## Semântica de erros

A distinção entre "não existe" e "não foi possível confirmar" é levada a sério:

| Situação | Exceção | HTTP | UI |
| --- | --- | --- | --- |
| Formato inválido | `NifInvalid` | 422 | alerta de erro |
| Fonte confirmou inexistência | `NifNotFound` | 404 | alerta âmbar "NIF não encontrado" |
| Fonte em baixo / resposta inesperada | `NifProviderUnavailable` | 503 | alerta vermelho "Fonte temporariamente indisponível" |

## Provider do Portal do Contribuinte

O portal (`https://portaldocontribuinte.minfin.gov.ao/consultar-nif-do-contribuinte`)
é uma aplicação JSF/PrimeFaces. O provider:

1. faz `GET` à página e extrai o valor de `javax.faces.ViewState`;
2. faz `POST` para o `action` do formulário (`/consultar-headNifId-do-contribuinte`)
   com `j_id_2x_SUBMIT=1`, `ViewState`, `j_id_2x:txtNIFNumber=<nif>` e o botão
   `j_id_2x:j_id_34`;
3. se existir o painel `#panelNIF_content`, extrai os pares rótulo/valor de cada
   `div.form-group` (NIF, Nome, Tipo, Estado, Inadimplente, Regime de IVA,
   Residência Fiscal);
4. se não existir painel, procura a mensagem do growl PrimeFaces
   (`detail:"NIF não encontrado"` → `NifNotFound`); qualquer outra mensagem ou
   ausência de resposta → `NifProviderUnavailable`.

O parser ignora comentários HTML, porque o portal deixa alguns rótulos dentro de
comentários (ex.: "Indicador de Não Residentes").

## Cache

- Backend padrão: `LocMemCache` (suficiente para um processo/worker; em várias
  instâncias exige backend partilhado, ex.: Redis — basta alterar `CACHES`).
- Chaves: `nif:lookup:<nif>`.
- Valor de sucesso: `{"found": true, "data": <NifResult.as_dict()>}`.
- Valor de inexistente: `{"found": false, "message": "..."}`.
- Falhas de fonte não são cacheadas.

## Decisões de design

- **Sem dependência de serviços pagos**: o provider por omissão usa o portal
  público da AGT. O contrato de provider permite adicionar o webservice oficial da
  AGT quando existirem credenciais, sem alterar views, cache ou API.
- **Cache obrigatório para simpatia com a fonte**: evita repetir consultas em
  fluxos de formulário (blur, re-submissão, etc.).
- **Dados de registo no modelo**: o histórico serve de auditoria no admin; não
  aparece na página pública nem é usado para enriquecer respostas.
- **SEO/AEO**: JSON-LD (`WebApplication`, `FAQPage`, `TechArticle`,
  `BreadcrumbList`), FAQ com respostas diretas, `llms.txt` e robots que permitem
  explicitamente os robôs dos motores de resposta.
- **Tailwind/DaisyUI em runtime local**: `assets/js/tailwindcss.js` gera estilos
  no browser a partir de `assets/css/daisyui.css` e do bloco
  `<style type="text/tailwindcss">` em `templates/base.html`. Não requer Node nem
  passo de build em produção.
