"""Ustawienia Django dla NocturneForge (interfejs WWW).

Dwa tryby, zależnie od zmiennej DB_NAME (NF_BAZA):
- z bazą: konta Django, grupy, przydziały modułów, sesje oraz kategorie, kontakty i lokalizacje w PostgreSQL,
- bez bazy: jak dotąd — lokalne konto z pliku, sesje w podpisanych ciasteczkach.
Pozostałe dane modułów w obu trybach pochodzą jeszcze z <modul>/mock.py.
Lokalnie zmienne DB_* tworzy skrypt skrypty/baza.sh w pliku lokalne/baza.env (poza Gitem).
"""

import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Lokalne dane bazy (poza Gitem). Zmienne już ustawione w środowisku mają pierwszeństwo.
_BAZA_ENV = BASE_DIR.parent / "lokalne" / "baza.env"
if _BAZA_ENV.is_file():
    from dotenv import load_dotenv

    load_dotenv(_BAZA_ENV, override=False)

# Czy aplikacja używa bazy danych (konta, grupy, przydziały, sesje).
NF_BAZA = bool(os.environ.get("DB_NAME"))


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
if NF_BAZA:
    INSTALLED_APPS.append("axes")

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

AUTHENTICATION_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]
if NF_BAZA:
    # Limit prób logowania: 5 błędnych haseł do jednego konta z jednego adresu = 15 minut przerwy.
    # Para (login, adres), żeby ktoś obcy nie mógł zablokować właściciela z innego komputera.
    AUTHENTICATION_BACKENDS.insert(0, "axes.backends.AxesStandaloneBackend")
    MIDDLEWARE.append("axes.middleware.AxesMiddleware")  # ostatni: podmienia odpowiedź po blokadzie
    AXES_FAILURE_LIMIT = 5
    AXES_COOLOFF_TIME = timedelta(minutes=15)
    AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
    AXES_RESET_ON_SUCCESS = True
    AXES_LOCKOUT_CALLABLE = "wspolne.osoby.odpowiedz_blokady"
    AXES_VERBOSE = False

# Podgląd ról z ciasteczek nf_rola / nf_osoba: tylko w trybie deweloperskim.
NF_PODGLAD_ROLI = DEBUG
# Gdy są prawdziwe konta, podglądu może użyć tylko zalogowany właściciel.
NF_PODGLAD_TYLKO_WLASCICIEL = NF_BAZA

# Tylko tryb bez bazy: lokalne konto właściciela (login + hash hasła), poza Gitem — patrz wspolne/konto.py.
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

# Wszystko z os.environ; bez DB_NAME aplikacja nie otwiera połączenia (NF_BAZA = False).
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

# Z bazą sesje są w bazie: usunięcie osoby albo zmiana jej hasła wylogowuje ją na wszystkich urządzeniach.
SESSION_ENGINE = ("django.contrib.sessions.backends.db" if NF_BAZA
                  else "django.contrib.sessions.backends.signed_cookies")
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
