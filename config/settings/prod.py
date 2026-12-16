"""Produção (ex.: Docker/Coolify)."""
from .base import *  # noqa: F403

DEBUG = False

if SECRET_KEY == "django-insecure-dev-only-change-me":  # noqa: F405
    raise RuntimeError("Define DJANGO_SECRET_KEY em produção.")

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

SESSION_COOKIE_SECURE = env.bool("DJANGO_SESSION_COOKIE_SECURE", default=True)  # noqa: F405
CSRF_COOKIE_SECURE = env.bool("DJANGO_CSRF_COOKIE_SECURE", default=True)  # noqa: F405
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# O TLS é terminado no proxy (Coolify/Traefik/Cloudflare). Mantém-se desligado
# por omissão para não quebrar health checks internos em HTTP; ativa se necessário.
SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=False)  # noqa: F405
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
