# Manual de instruções

Guia completo do **Consultar NIF**. A mesma documentação está publicada em
`/documentacao/` na aplicação.

## 1. O que é

O Consultar NIF valida um Número de Identificação Fiscal (NIF) de Angola e
devolve os dados do contribuinte registados no Portal do Contribuinte da
Administração Geral Tributária (AGT): nome ou denominação, tipo (empresa ou
pessoa singular), estado, regime de IVA, residência fiscal e situação de
inadimplência.

Há duas formas de usar:

- **Interface web** (`/`) — consulta manual, sem instalação.
- **API JSON** (`GET /api/nif/<nif>/`) — integração automática em ERPs, CRMs,
  portais de onboarding e sistemas de faturação.

O NIF tem de ter **9 a 15 caracteres alfanuméricos**. Espaços, pontos e
minúsculas são normalizados automaticamente. Não existe validação por dígito de
controlo: é sempre necessário consultar a base oficial.

## 2. Interface web

1. Abra a página de consulta.
2. Escreva ou cole o NIF no campo *Número de Identificação Fiscal*.
3. Clique em **Consultar**.
4. O resultado aparece abaixo do formulário sem recarregar a página (HTMX).

O cartão mostra:

| Campo | Significado |
| --- | --- |
| NIF | Número normalizado |
| Nome / denominação | Nome registado na AGT |
| Tipo de contribuinte | Coletivo (empresa) ou singular |
| Estado | Ex.: `Activo` |
| Regime de IVA | Ex.: `Regime de Exclusão (Não factura IVA)` |
| Residência fiscal | Ex.: `Residente Fiscal` |
| Inadimplente | `Sim` / `Não` quando disponível |

O rodapé do cartão indica a fonte e se a resposta veio da cache.

## 3. API JSON

### Endpoint

```
GET https://<domínio>/api/nif/<nif>/
```

### Autenticação

Aberta por omissão. Se o operador definir `NIF_API_KEY`, enviar:

```
X-API-Key: A_SUA_CHAVE
# ou
Authorization: Bearer A_SUA_CHAVE
```

### Exemplo com cURL

```bash
curl -s "https://dev-consultar-nif.mulemba.digital/api/nif/5000088927/" \
  -H "Accept: application/json"
```

### Exemplo com Python

```python
import requests

resposta = requests.get(
    "https://dev-consultar-nif.mulemba.digital/api/nif/5000088927/",
    timeout=30,
)
if resposta.status_code == 404:
    raise ValueError("NIF não existe")
if resposta.status_code == 503:
    raise RuntimeError("Fonte indisponível, tentar mais tarde")
resposta.raise_for_status()
dados = resposta.json()["data"]
```

### Exemplo com JavaScript

```js
const resposta = await fetch("/api/nif/5000088927/", {
  headers: { Accept: "application/json" },
});
const corpo = await resposta.json();
if (!corpo.success) throw new Error(`${corpo.error}: ${corpo.message}`);
const contribuinte = corpo.data;
```

### Resposta de sucesso (200)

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

Campos vazios significam que a fonte oficial não forneceu o valor. O serviço
nunca inventa dados.

## 4. Códigos de erro

| HTTP | Código | Significado | O que fazer |
| --- | --- | --- | --- |
| 200 | — | Sucesso | Usar os dados |
| 401 | `UNAUTHORIZED` | API key em falta ou inválida | Enviar a chave correta |
| 404 | `NIF_NOT_FOUND` | A fonte confirmou que o NIF não existe | Confirmar o número com o cliente |
| 422 | `INVALID_NIF` | Formato inválido (fora de 9–15 alfanuméricos) | Corrigir o NIF |
| 429 | `RATE_LIMITED` | Limite de pedidos atingido | Aguardar e reduzir frequência |
| 503 | `SOURCE_UNAVAILABLE` | Não foi possível confirmar agora | Repetir mais tarde; **não** assumir inexistência |

A distinção entre `404` e `503` é essencial: um `503` significa que a fonte está
indisponível, não que o NIF não exista.

## 5. Cache e limites

- Resultados encontrados: cache de 24 horas (configurável).
- NIF inexistentes: cache de 5 minutos (configurável).
- Falhas da fonte: não são cacheadas.
- Recomendação: no máximo 10 pedidos por minuto para o mesmo NIF.
- Guarde os resultados do seu lado para reduzir chamadas repetidas.

## 6. Integrar no seu sistema

1. **Escolha o ponto de integração** (registo de cliente, criação de conta,
   emissão de fatura ou contrato).
2. **Normalize o NIF** (sem espaços) e chame o endpoint com timeout de 30 s.
3. **Trate cada resposta**: 200 usa dados; 404 bloqueia ou pede correção;
   422 valida formato; 503 repete com backoff e permite fluxo manual.
4. **Guarde evidência**: NIF, nome devolvido, data/hora e código de resposta,
   para auditoria e prevenção de fraude.
5. **Proteja os dados**: HTTPS, chave em variável de ambiente e acesso
   restrito.

Não faça recolha massiva, bases de dados paralelas, marketing, scraping
automatizado ou revenda dos dados.

## 7. Perguntas frequentes

**Qual é a diferença entre 404 e 503?**
404 significa NIF confirmado como inexistente. 503 significa que não foi
possível confirmar agora; repita mais tarde.

**A consulta é gratuita?**
Sim, a consulta básica e o endpoint JSON são gratuitos.

**Preciso de chave?**
Só se o operador tiver definido `NIF_API_KEY` no ambiente.

**Posso alojar a aplicação?**
Sim. O código é público em
[github.com/mulembadigital/consultar-nif](https://github.com/mulembadigital/consultar-nif)
(licença MIT), com Dockerfile e documentação.

**Que tecnologia usa?**
Django 6 (Python 3.12), HTMX 2, Alpine.js, Tailwind CSS + DaisyUI,
django-cotton e BeautifulSoup. Em produção: gunicorn + whitenoise em Docker.

## 8. Privacidade e uso responsável

- As consultas ficam registadas internamente (NIF, resultado, data/hora) para
  auditoria no admin.
- Os dados fiscais são dados pessoais: use-os com base legal e apenas para as
  finalidades do seu processo comercial.
- Não guarde mais dados do que precisa nem por mais tempo do que a lei permite.
- Não utilize o serviço para investigação de pessoas, marketing ou criação de
  bases de dados de contribuintes.

## 9. Ajuda

- Repositório e issues: <https://github.com/mulembadigital/consultar-nif>
- Email: <geral@mulemba.digital>
