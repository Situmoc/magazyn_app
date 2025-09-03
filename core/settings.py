"""
Django settings for core project.

Przystosowane do pracy z plikiem .env, PostgreSQL i WhiteNoise.
"""

from pathlib import Path
import os
from dotenv import load_dotenv

# Ścieżka bazowa
BASE_DIR = Path(__file__).resolve().parent.parent

# Wczytanie zmiennych środowiskowych
load_dotenv(BASE_DIR / ".env")

# ========================
# Podstawowe ustawienia
# ========================

SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-key-change-me")

DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() == "true"

ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "").split(",") if h.strip()]

TIME_ZONE = os.getenv("TIME_ZONE", "Europe/Warsaw")
USE_TZ = True

LANGUAGE_CODE = "pl-pl"
USE_I18N = True


# ========================
# Aplikacje
# ========================

INSTALLED_APPS = [
    "core.apps.CoreConfig",
    "clients.apps.ClientsConfig",
    "maintenance.apps.MaintenanceConfig",
    "django_apscheduler",
    "dashboard.apps.DashboardConfig",
    "sales.apps.SalesConfig",
    "products.apps.ProductsConfig",
    "simple_history",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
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
    "simple_history.middleware.HistoryRequestMiddleware",
]

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "products.context_processors.low_stock_alert",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"


# ========================
# Baza danych (PostgreSQL)
# ========================

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME", "twp_db"),
        "USER": os.getenv("DB_USER", "twp_user"),
        "PASSWORD": os.getenv("DB_PASSWORD", ""),
        "HOST": os.getenv("DB_HOST", "localhost"),
        "PORT": os.getenv("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,  # prosty keep-alive
    }
}


# ========================
# Walidacja haseł
# ========================

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    # Własne walidatory
    {"NAME": "core.validators.UppercaseLowerValidator"},
    {"NAME": "core.validators.SymbolValidator"},
]


# ========================
# Pliki statyczne
# ========================

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"


# ========================
# Sesje
# ========================

# Sesja wygasa po 30 minutach
SESSION_COOKIE_AGE = 1800
SESSION_SAVE_EVERY_REQUEST = True


# ========================
# Inne ustawienia
# ========================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Próg niskiego stanu magazynowego
LOW_STOCK_THRESHOLD = 5

# ========================
# Logowanie użytkownika
# ========================
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'


# ========================
# Ścieżki plikowe (z .env)
# ========================

# Katalogi robocze wykorzystywane przez aplikację. Można je nadpisać w .env
QUOTES_DIR = os.getenv("QUOTES_DIR", str(BASE_DIR / "Wyceny"))
INVOICES_DIR = os.getenv("INVOICES_DIR", str(BASE_DIR / "Faktury"))
BACKUPS_DIR = os.getenv("BACKUPS_DIR", str(BASE_DIR / "Backups"))
BACKUPS_RETENTION_DAYS = int(os.getenv("BACKUPS_RETENTION_DAYS", "30"))
BACKUPS_COMPRESS = os.getenv("BACKUPS_COMPRESS", "true").lower() == "true"

# Retencja historii (django-simple-history)
HISTORY_RETENTION_DAYS = int(os.getenv("HISTORY_RETENTION_DAYS", "365"))

# Czy uruchamiać harmonogram zadań (APScheduler). Może być nadpisane w .env
START_SCHEDULER = os.getenv("START_SCHEDULER", "true").lower() == "true"
