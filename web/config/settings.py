"""Ustawienia Django dla NocturneForge (interfejs WWW).

Frontend działa bez bazy danych: dane pochodzą z <modul>/mock.py,
sesje są w podpisanych ciasteczkach, komunikaty w ciasteczkach.
Bazę i sekrety konfiguruje backend przez zmienne środowiskowe.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "tak", "yes", "on"}


DEBUG = _env_bool("DJANGO_DEBUG", False)

# SECRET_KEY tylko z os.environ. Wartość deweloperska wyłącznie przy DEBUG.
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-nocturneforge-nie-uzywac-na-produkcji"
    else:
        from django.core.exceptions import ImproperlyConfigured

        raise ImproperlyConfigured(
            "Ustaw DJANGO_SECRET_KEY albo uruchom z DJANGO_DEBUG=1 (tylko lokalnie)."
        )

ALLOWED_HOSTS = [h.strip() for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",") if h.strip()]
if DEBUG and not ALLOWED_HOSTS:
    ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", "testserver"]

MODULY_APPS = [
    "wspolne",
    "kalendarz",
    "magazyn",
    "biblioteka",
    "rzeczy_okresowe",
    "wiedza",
    "jedzenie",
    "wycieczki",
    "nieruchomosc",
    "planowanie",
    "praca",
    "projekty",
    "trening",
    "finanse",
    "homebase",
    "elektronika",
    "prezenty",
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "django_htmx",
    *MODULY_APPS,
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
    # Poziomy dostępu (wspolne/dostep.py): domyślnie odmów.
    "wspolne.middleware.DostepMiddleware",
]

# Podgląd ról z ciasteczek nf_rola / nf_osoba (makieta bez kont). Tylko w trybie deweloperskim;
# poza nim każdy jest anonimem. TODO(backend): po podłączeniu logowania wyłączyć na stałe.
NF_PODGLAD_ROLI = DEBUG

# Lokalne konto właściciela (login + hash hasła), poza Gitem — patrz wspolne/konto.py.
NF_POSTEP_PLIK = Path(os.environ.get("NF_POSTEP_PLIK", BASE_DIR.parent / "lokalne" / "postep_budowy.json"))
NF_KONTO_PLIK = Path(os.environ.get("NF_KONTO_PLIK", BASE_DIR.parent / "lokalne" / "konto_wlasciciela.json"))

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
                "wspolne.context_processors.nawigacja",
            ],
            "builtins": ["wspolne.templatetags.nf"],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Bazy nie konfigurujemy: wszystko z os.environ, domyślnie silnik PostgreSQL
# i puste dane logowania. Frontend nie otwiera połączenia (brak zapytań).
DATABASES = {
    "default": {
        "ENGINE": os.environ.get("DB_ENGINE", "django.db.backends.postgresql"),
        "NAME": os.environ.get("DB_NAME", ""),
        "USER": os.environ.get("DB_USER", ""),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", ""),
        "PORT": os.environ.get("DB_PORT", ""),
    }
}

# Strony działają bez bazy.
SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
SESSION_COOKIE_HTTPONLY = True
MESSAGE_STORAGE = "django.contrib.messages.storage.cookie.CookieStorage"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Język i formaty
LANGUAGE_CODE = "pl"
LANGUAGES = [("pl", "Polski")]
TIME_ZONE = "Europe/Warsaw"
USE_I18N = True
USE_TZ = True
FORMAT_MODULE_PATH = ["config.formats"]

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR.parent / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Bezpieczeństwo poza DEBUG (HTTPS za Caddy)
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}
