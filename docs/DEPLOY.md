# Deploy

## Variáveis de produção

Mínimas para o contentor (`config.settings.prod`):

| Variável | Exemplo | Notas |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | string longa aleatória | Obrigatório. |
| `DJANGO_ALLOWED_HOSTS` | `consultar-nif.mulemba.digital,127.0.0.1` | Inclui o domínio público e `127.0.0.1` para o health check. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://consultar-nif.mulemba.digital` | Obrigatório para POSTs atrás de proxy. |
| `DATABASE_URL` | `sqlite:////app/data/db.sqlite3` | Volume persistente em `/app/data` recomendado. |
| `NIF_PORTAL_TLS_VERIFY` | `false` (ver nota) | O portal apresenta cadeia incompleta em alguns ambientes. |
| `NIF_API_KEY` | opcional | Se definida, protege `/api/nif/...`. |

O resto das variáveis está documentado em `docs/DESENVOLVIMENTO.md`.

## Docker local

```bash
docker build -t consultar-nif .
docker run --rm -p 8000:8000 \
  -e DJANGO_SECRET_KEY=dev \
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1 \
  -e NIF_PORTAL_TLS_VERIFY=false \
  consultar-nif
```

Verificar:

```bash
curl -s http://127.0.0.1:8000/healthz/          # {"ok": true}
curl -s http://127.0.0.1:8000/api/nif/5000088927/
```

## Coolify (ambiente Mulemba)

- **Projecto:** `Consultar NIF`
- **Aplicação:** `consultar-nif`
- **Repositório:** `https://github.com/mulembadigital/consultar-nif` (público)
- **Branch:** `main`
- **Build pack:** Dockerfile (`/Dockerfile`, base `/`)
- **Porta:** `8000`
- **Health check:** `GET /healthz/` (porta 8000, HTTP)
- **Domínio:** `https://consultar-nif.mulemba.digital`
- **Volume:** `/app/data` (opcional, para persistir `db.sqlite3` entre deploys)

### Criar via API do Coolify

```bash
# 1. Criar projecto
curl -X POST "$COOLIFY/api/v1/projects" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"Consultar NIF","description":"Consulta pública de NIF (AGT) + API JSON"}'

# 2. Criar aplicação a partir do repositório público (Dockerfile)
curl -X POST "$COOLIFY/api/v1/applications/public" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{
    "project_uuid":"<PROJECT_UUID>",
    "server_uuid":"<SERVER_UUID>",
    "environment_name":"production",
    "git_repository":"https://github.com/mulembadigital/consultar-nif",
    "git_branch":"main",
    "build_pack":"dockerfile",
    "dockerfile_location":"/Dockerfile",
    "base_directory":"/",
    "ports_exposes":"8000",
    "name":"consultar-nif",
    "domains":"https://consultar-nif.mulemba.digital",
    "instant_deploy":true
  }'

# 3. Variáveis de ambiente e deploy
curl -X PATCH "$COOLIFY/api/v1/applications/<APP_UUID>/envs" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"key":"DJANGO_SECRET_KEY","value":"<gerada>","is_preview":false}'

curl -X POST "$COOLIFY/api/v1/deploy" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"uuid":"<APP_UUID>","force":false}'
```

### DNS e TLS

- Criar um registo `A` para `consultar-nif.mulemba.digital` apontando para o IP
  do servidor (ou `CNAME` para `mulemba.digital`).
- Com Cloudflare: começar em **DNS only** até o Let's Encrypt do Coolify ser
  emitido; depois ativar o proxy com SSL **Full (strict)**.
- O certificado é emitido/renovado automaticamente pelo Traefik do Coolify.

### Health check

`GET /healthz/` devolve `200 {"ok": true}`. É o mesmo endpoint usado pelo
`HEALTHCHECK` do Dockerfile e deve ser configurado no Coolify (`health_check_path:
/healthz/`, `health_check_port: 8000`).

## Atualizar o deploy

```bash
git push origin main
```

Com auto-deploy ativo, o Coolify reconstrói a imagem; caso contrário, dispara-se
o deploy pela API/interface. O `entrypoint.sh` aplica migrações e recolhe estáticos
antes de arrancar o gunicorn.

## Notas de segurança

- `DEBUG=False` obrigatório; `prod.py` recusa arrancar com a `SECRET_KEY` de exemplo.
- Cookies de sessão/CSRF com `Secure=True`; proxy TLS via `X-Forwarded-Proto`.
- `SECURE_SSL_REDIRECT=False` por omissão no `prod.py` (o TLS é terminado no
  proxy). Ativar com `DJANGO_SECURE_SSL_REDIRECT=true` se o Traefik não fizer o
  redirecionamento.
- O endpoint JSON pode ser protegido com `NIF_API_KEY`.
- O histórico em `ConsultaNif` contém dados pessoais (nome/NIF): usar volume
  restrito e definir uma política de retenção se necessário.
