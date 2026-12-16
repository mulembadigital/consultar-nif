# Referência da API

Produção: `https://dev-consultar-nif.mulemba.digital` · Local: `http://127.0.0.1:8000`

## `GET /api/nif/<nif>/`

Consulta um NIF junto da fonte configurada (cache incluída).

### Parâmetros

| Nome | Local | Tipo | Descrição |
| --- | --- | --- | --- |
| `nif` | caminho | string | NIF angolano. Aceita espaços e minúsculas; é normalizado para 9–15 caracteres alfanuméricos em maiúsculas. |

### Autenticação

O endpoint é aberto por omissão. Se a variável de ambiente `NIF_API_KEY` estiver
definida, é obrigatório enviar a chave num destes formatos:

```
X-API-Key: <chave>
Authorization: Bearer <chave>
```

Chave em falta ou inválida devolve `401 UNAUTHORIZED`.

### Resposta de sucesso — `200 OK`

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

| Campo | Tipo | Descrição |
| --- | --- | --- |
| `success` | boolean | `true` quando há resultado. |
| `data.nif` | string | NIF normalizado. |
| `data.nome` | string | Nome ou denominação social registados. |
| `data.tipo` | string | Tipo devolvido pela fonte (ex.: `COLECTIVO - Empresa`, `SINGULAR`). |
| `data.is_empresa` | boolean \| null | `true` para colectivo/empresa, `false` para singular, `null` se indeterminado. |
| `data.estado` | string | Estado do contribuinte (ex.: `Activo`). |
| `data.regime_iva` | string | Regime de IVA indicado pela fonte. |
| `data.residencia_fiscal` | string | Ex.: `Residente Fiscal`. |
| `data.inadimplente` | string | `Sim` / `Não` (quando disponível). |
| `data.provider` | string | Identificador do provider que respondeu. |
| `data.extra` | object | Reservado para campos adicionais de providers futuros. |
| `cached` | boolean | `true` se a resposta veio da cache local. |

### Erros

| HTTP | `error` | Quando | Corpo |
| --- | --- | --- | --- |
| `401` | `UNAUTHORIZED` | `NIF_API_KEY` definida e chave ausente/errada. | `{"success": false, "error": "UNAUTHORIZED", "message": "..."}` |
| `422` | `INVALID_NIF` | Formato fora de 9–15 caracteres alfanuméricos. | `{"success": false, "error": "INVALID_NIF", "message": "..."}` |
| `404` | `NIF_NOT_FOUND` | A fonte confirmou que o NIF não existe. | `{"success": false, "error": "NIF_NOT_FOUND", "message": "..."}` |
| `503` | `SOURCE_UNAVAILABLE` | Não foi possível contactar ou interpretar a fonte. **Repetir mais tarde**; não assumir que o NIF não existe. | `{"success": false, "error": "SOURCE_UNAVAILABLE", "message": "..."}` |

### Exemplos

```bash
curl -s "http://127.0.0.1:8000/api/nif/5000088927/"

curl -s "http://127.0.0.1:8000/api/nif/006887386BE049/" \
  -H "Accept: application/json"
```

Com API key:

```bash
curl -s "http://127.0.0.1:8000/api/nif/5000088927/" \
  -H "X-API-Key: $NIF_API_KEY"
```

### Integração (Python)

```python
import requests


def consultar_nif(nif: str) -> dict:
    resposta = requests.get(
        f"https://SEU_DOMINIO/api/nif/{nif}/",
        headers={"X-API-Key": "A_SUA_CHAVE"},
        timeout=30,
    )
    if resposta.status_code == 404:
        raise ValueError("NIF não existe")
    if resposta.status_code == 503:
        raise RuntimeError("Fonte indisponível; tentar mais tarde")
    resposta.raise_for_status()
    return resposta.json()["data"]
```

### Integração (JavaScript)

```js
async function consultarNif(nif) {
  const resposta = await fetch(`/api/nif/${encodeURIComponent(nif)}/`, {
    headers: { "X-API-Key": CHAVE },
  });
  const corpo = await resposta.json();
  if (!corpo.success) {
    throw new Error(`${corpo.error}: ${corpo.message}`);
  }
  return corpo.data;
}
```

## `GET /documentacao/`

Manual de instruções público (HTML) com a referência completa da interface, da
API, dos erros e das boas práticas de integração.

## `GET /robots.txt` · `GET /sitemap.xml` · `GET /llms.txt`

Ficheiros de descoberta para motores de busca e motores de resposta (SEO/AEO).
O `robots.txt` permite explicitamente `GPTBot`, `ChatGPT-User`, `PerplexityBot`,
`ClaudeBot`, `anthropic-ai`, `Google-Extended` e `Bingbot`.

## `GET /healthz/`

Health check de infraestrutura. Devolve `200` com `{"ok": true}`.

## `GET /`

Página pública com formulário HTMX. O formulário faz `POST /` com o campo `nif`
e, quando o pedido tem o header `HX-Request: true`, devolve apenas o partial
`nif/partials/resultado.html` para inserção em `#resultado`.
