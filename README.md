# 📦 Magazyn App - System Zarządzania Magazynem

Kompleksowy system zarządzania magazynem oparty na Django 5.2.6 z PostgreSQL, wspierający sprzedaż, wyceny, zarządzanie klientami i produktami.

## 🚀 **Funkcjonalności**

### 📊 **Moduły główne:**
- **Produkty**: Katalog produktów z wariantami, zarządzanie stanem magazynowym
- **Sprzedaż**: Wyceny, zamówienia, PDF export, śledzenie statusów
- **Klienci**: Baza klientów z walidacją NIP i historią
- **Dashboard**: Przegląd statystyk i alertów o niskim stanie
- **Konserwacja**: Automatyczne zadania (backup, czyszczenie historii)

### 🔧 **Technologie:**
- **Backend**: Django 5.2.6, PostgreSQL, WhiteNoise, django-simple-history
- **Frontend**: Bootstrap 5, HTMX, Alpine.js
- **Inne**: APScheduler, PDF generation (pdfkit), Redis cache

## 📋 **Wymagania**

### Systemowe:
- Python 3.11+
- PostgreSQL 13+
- Redis (opcjonalnie, dla cache)
- wkhtmltopdf (dla PDF)

### Python packages:
```bash
pip install -r requirements-prod.txt
```

## ⚙️ **Instalacja**

### 1. Klonowanie i środowisko:
```bash
git clone <repo-url>
cd magazyn_app
python -m venv venv
source venv/bin/activate
pip install -r requirements-prod.txt
```

### 2. Konfiguracja .env:
Skopiuj `.env.example` do `.env` i dostosuj:

```env
# Django Core
SECRET_KEY=your-very-long-secret-key-here
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database
DB_NAME=magazyn_app_prod
DB_USER=magazyn_user
DB_PASSWORD=strong-password
DB_HOST=localhost
DB_PORT=5432

# Security (production)
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000

# Redis (opcjonalnie)
REDIS_URL=redis://127.0.0.1:6379/1

# Firma (dla PDF)
COMPANY_NAME=Twoja Firma Sp. z o.o.
COMPANY_ADDRESS=Adres ulicy 1, 00-000 Miasto
COMPANY_NIP=0000000000
COMPANY_EMAIL=kontakt@firma.pl
COMPANY_PHONE=+48 123 456 789
```

### 3. Baza danych:
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic
```

### 4. Uruchomienie:
```bash
# Development
python manage.py runserver

# Production (Ubuntu Server - użyj skryptów z deployment/)
# Zobacz: deployment/README_Ubuntu_Deployment.md
```

## 🔐 **Bezpieczeństwo**

### Ustawienia produkcyjne:
- ✅ HTTPS wymuszane (SSL redirect)
- ✅ Bezpieczne cookies (Secure, HttpOnly)  
- ✅ HSTS headers (1 rok)
- ✅ Ochrona CSRF
- ✅ XSS protection
- ✅ Content type sniffing protection

### Sprawdzenie bezpieczeństwa:
```bash
python manage.py check --deploy
```

## 📁 **Struktura projektu**

```
magazyn_app/
├── core/                  # Ustawienia Django + autoryzacja
├── products/              # Katalog produktów i wariantów  
├── sales/                 # Wyceny i zamówienia
├── clients/               # Zarządzanie klientami
├── dashboard/             # Panel główny i statystyki
├── maintenance/           # Zadania automatyczne
├── templates/             # Szablony HTML
├── static/                # CSS, JS, obrazy
├── logs/                  # Logi aplikacji
├── requirements-prod.txt  # Zależności produkcyjne
└── manage.py
```

## 🛠️ **Maintenance**

### Zadania automatyczne (APScheduler):
- **Backup bazy danych**: codziennie o 02:00
- **Czyszczenie historii**: co tydzień (starsze niż 365 dni)
- **Alerty niskiego stanu**: codziennie o 08:00

### Logi:
- **Ogólne**: `logs/django.log` (rotacja 15MB, 5 plików)
- **Błędy**: `logs/errors.log` (tylko ERROR+)
- **Console**: STDOUT/STDERR

### Backup:
```bash
# Ręczny backup
python manage.py dumpdata --indent 2 > backup_$(date +%Y%m%d).json

# Restore
python manage.py loaddata backup_file.json
```

## 🚀 **Deploy na Ubuntu Server**

**Dla pełnej instrukcji deployment na Ubuntu Server LTS zobacz:**
📄 **[deployment/README_Ubuntu_Deployment.md](deployment/README_Ubuntu_Deployment.md)**

### Krótka instrukcja:
1. Skopiuj pliki z `deployment/` na serwer Ubuntu
2. Uruchom: `sudo ./ubuntu_setup.sh` 
3. Edytuj `.env` z właściwymi danymi
4. Uruchom: `sudo ./deploy_app.sh`
5. Skonfiguruj SSL: `sudo certbot --nginx`

Wszystkie skrypty automatycznie skonfigurują:
- Nginx + Gunicorn + PostgreSQL + Redis
- SSL/HTTPS z Let's Encrypt  
- Firewall + Fail2Ban + monitoring
- Systemd service + automatyczne backupy

## 📞 **Wsparcie**

### Przydatne komendy:
```bash
# Status migracji
python manage.py showmigrations

# Sprawdzenie systemu  
python manage.py check

# Shell Django
python manage.py shell

# Czyszczenie sesji
python manage.py clearsessions
```

### Diagnostyka:
- Sprawdź logi w `logs/` 
- Monitor PostgreSQL: `SELECT * FROM pg_stat_activity;`
- Redis monitor: `redis-cli monitor`

---
**Wersja**: 0.6  
**Python**: 3.11+  
**Django**: 5.2.6  
**Licencja**: Własnościowa
