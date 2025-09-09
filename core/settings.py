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
                "core.context_processors.company_details",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"


# ========================
# Baza danych (PostgreSQL)
# ========================

# Dynamiczne wybieranie silnika bazy danych
DB_ENGINE = os.getenv("DB_ENGINE", "postgresql")

if DB_ENGINE.lower() == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / os.getenv("DB_NAME", "db.sqlite3"),
        }
    }
else:
    # Domyślnie PostgreSQL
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

WATERMARK_COLOR = "#4b909f"

# ========================
# Dane firmy (dla PDF i szablonów)
# ========================
# Mogą być nadpisane w .env
COMPANY_NAME = os.getenv("COMPANY_NAME", "Twoja Firma Sp. z o.o.")
COMPANY_ADDRESS = os.getenv("COMPANY_ADDRESS", "Adres ulicy 1, 00-000 Miasto")
COMPANY_NIP = os.getenv("COMPANY_NIP", "0000000000")
COMPANY_CONTACT = os.getenv("COMPANY_CONTACT", "tel. 000 000 000, email@firma.pl")
COMPANY_STREET = os.getenv("COMPANY_STREET", "")
COMPANY_POSTAL_CODE = os.getenv("COMPANY_POSTAL_CODE", "")
COMPANY_CITY = os.getenv("COMPANY_CITY", "")
COMPANY_PHONE = os.getenv("COMPANY_PHONE", "")
COMPANY_EMAIL = os.getenv("COMPANY_EMAIL", "")

# Adres bazowy aplikacji do budowania linków w e‑mailach/adminie
SITE_URL = os.getenv("SITE_URL", "http://localhost:8000")

# Minimalna konfiguracja e‑mail; nadpisz w .env odpowiednimi backendami (np. SMTP)
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "no-reply@localhost")


# ========================
# BEZPIECZEŃSTWO PRODUKCYJNE
# ========================

# Wymuszanie HTTPS (tylko w produkcji gdy DEBUG=False)
if not DEBUG:
    # HTTPS redirect
    SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "True").lower() == "true"
    
    # Proxy headers (dla reverse proxy jak nginx)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    
    # HSTS - wymusza HTTPS na 1 rok
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))  # 1 rok
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    
    # Bezpieczne cookies
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    CSRF_COOKIE_HTTPONLY = True
    
    # Dodatkowe zabezpieczenia
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_BROWSER_XSS_FILTER = True
    X_FRAME_OPTIONS = "DENY"
    SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# ========================
# CACHE (Redis/Memcached)
# ========================

# Podstawowy cache dla produkcji
if not DEBUG:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": os.getenv("REDIS_URL", "redis://127.0.0.1:6379/1"),
            "TIMEOUT": 300,  # 5 minut domyślnie
            "OPTIONS": {
                "CLIENT_CLASS": "django_redis.client.DefaultClient",
            }
        }
    }
    # Cache dla sesji
    SESSION_ENGINE = "django.contrib.sessions.backends.cache"
    SESSION_CACHE_ALIAS = "default"
else:
    # Development - dummy cache
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.dummy.DummyCache",
        }
    }


# ========================
# LOGOWANIE PRODUKCYJNE
# ========================

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "file": {
            "level": "INFO",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": os.getenv("LOG_FILE", str(BASE_DIR / "logs" / "django.log")),
            "maxBytes": 15728640,  # 15MB
            "backupCount": 5,
            "formatter": "verbose",
        },
        "console": {
            "level": "DEBUG" if DEBUG else "INFO",
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
        "error_file": {
            "level": "ERROR",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": os.getenv("ERROR_LOG_FILE", str(BASE_DIR / "logs" / "errors.log")),
            "maxBytes": 15728640,  # 15MB
            "backupCount": 5,
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
    },
    "loggers": {
        "django": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console", "error_file"],
            "level": "ERROR",
            "propagate": False,
        },
        "products": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
        "sales": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
        "clients": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
