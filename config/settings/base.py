"""Project settings — shared base (Django 6+ / uv / HTMX / Tailwind + DaisyUI runtime)."""
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="django-insecure-dev-only-change-me")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS", default=[])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "django_htmx",
    "django_cotton",
    # Local
    "apps.nif",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-pt"
TIME_ZONE = "Africa/Luanda"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "assets"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "consultar-nif",
    }
}

# ── Domínio: consulta de NIF ────────────────────────────────────────────────
NIF_PROVIDER = env("NIF_PROVIDER", default="portal")
NIF_CACHE_TTL = env.int("NIF_CACHE_TTL", default=60 * 60 * 24)
NIF_NOT_FOUND_CACHE_TTL = env.int("NIF_NOT_FOUND_CACHE_TTL", default=60 * 5)

# Portal do Contribuinte (AGT) — fonte pública gratuita
NIF_PORTAL_URL = env(
    "NIF_PORTAL_URL",
    default="https://portaldocontribuinte.minfin.gov.ao/consultar-nif-do-contribuinte",
)
NIF_PORTAL_TIMEOUT = env.int("NIF_PORTAL_TIMEOUT", default=30)
# O portal apresenta cadeia TLS incompleta nalguns ambientes; usa True sempre que possível.
NIF_PORTAL_TLS_VERIFY = env.bool("NIF_PORTAL_TLS_VERIFY", default=True)

# Opcional: protege o endpoint JSON com X-API-Key / Authorization: Bearer.
# Vazio = endpoint aberto.
NIF_API_KEY = env("NIF_API_KEY", default="")
NIF_RECENTES_LIMITE = env.int("NIF_RECENTES_LIMITE", default=8)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "apps.nif": {"handlers": ["console"], "level": env("NIF_LOG_LEVEL", default="INFO")},
    },
}
