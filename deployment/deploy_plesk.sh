#!/bin/bash

# ================================================================
# Deployment TWP Magazyn App na serwerze z Plesk Obsidian
# Specjalna wersja dla środowiska shared hosting
# ================================================================

set -e

# Zmienne dla Plesk
DOMAIN="twp-app.aerialsilks.eu"
APP_DIR="/var/www/vhosts/$DOMAIN/httpdocs"
APP_USER="$USER"  # Użytkownik Plesk

# Kolory
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_status "Deployment TWP Magazyn App na Plesk..."

# ========================
# SPRAWDZENIE ŚRODOWISKA
# ========================
print_status "Sprawdzanie środowiska Plesk..."

# Sprawdź czy jesteśmy w katalogu domeny
if [[ ! "$PWD" =~ "$DOMAIN" ]]; then
    print_warning "Uruchom skrypt z katalogu domeny: $APP_DIR"
fi

# Sprawdź Python
if command -v python3 >/dev/null 2>&1; then
    PYTHON_VERSION=$(python3 --version)
    print_status "Python dostępny: $PYTHON_VERSION"
else
    print_error "Python3 nie jest dostępny!"
    exit 1
fi

# ========================
# VIRTUAL ENVIRONMENT
# ========================
print_status "Konfiguracja virtual environment..."

if [ ! -d "venv" ]; then
    print_status "Tworzenie venv..."
    python3 -m venv venv
fi

# Aktywuj venv
source venv/bin/activate

# Update pip
pip install --upgrade pip

# ========================
# INSTALACJA ZALEŻNOŚCI
# ========================
print_status "Instalacja pakietów Python..."

if [ -f "requirements-prod.txt" ]; then
    pip install -r requirements-prod.txt
else
    print_error "Brak pliku requirements-prod.txt!"
    exit 1
fi

# ========================
# KONFIGURACJA .ENV
# ========================
print_status "Konfiguracja .env..."

if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        print_status "Skopiowano .env.example do .env"
        
        # Podstawowe zamienniki dla Plesk
        sed -i "s/yourdomain.com/$DOMAIN/g" .env
        sed -i "s/localhost/localhost/g" .env  # DB host zostaje localhost
        
        print_warning "EDYTUJ plik .env przed kontynuowaniem!"
        print_warning "Szczególnie: SECRET_KEY, DB_PASSWORD, ALLOWED_HOSTS"
        
        read -p "Czy edytowałeś już plik .env? [y/N]: " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_error "Edytuj plik .env i uruchom ponownie"
            exit 1
        fi
    else
        print_error "Brak pliku .env.example!"
        exit 1
    fi
fi

# ========================
# DJANGO SETUP
# ========================
print_status "Konfiguracja Django..."

# Django check
python manage.py check

# Migracje
print_status "Wykonywanie migracji..."
python manage.py migrate

# Collectstatic
print_status "Zbieranie plików statycznych..."
python manage.py collectstatic --noinput

# ========================
# KONFIGURACJA PLESK
# ========================
print_status "Konfiguracja dla Plesk..."

# Utwórz .htaccess dla przekierowań (jeśli Apache)
cat > .htaccess << 'EOF'
# Przekierowanie na HTTPS
RewriteEngine On
RewriteCond %{HTTPS} off
RewriteRule ^(.*)$ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]

# Obsługa plików statycznych
Alias /static /var/www/vhosts/twp-app.aerialsilks.eu/httpdocs/staticfiles
<Directory "/var/www/vhosts/twp-app.aerialsilks.eu/httpdocs/staticfiles">
    Require all granted
</Directory>
EOF

# Passenger wsgi.py (jeśli Plesk używa Passenger)
cat > passenger_wsgi.py << 'EOF'
#!/usr/bin/python3
import sys
import os

# Dodaj ścieżkę do projektu
sys.path.insert(0, os.path.dirname(__file__))

# Aktywuj virtual environment
activate_this = os.path.join(os.path.dirname(__file__), 'venv/bin/activate_this.py')
if os.path.exists(activate_this):
    exec(open(activate_this).read(), {'__file__': activate_this})

# Django WSGI
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
EOF

# ========================
# UPRAWNIENIA
# ========================
print_status "Ustawianie uprawnień..."
chmod +x passenger_wsgi.py
chmod -R 755 staticfiles/ || true
chmod -R 755 media/ || true

# ========================
# TESTOWANIE
# ========================
print_status "Testowanie konfiguracji..."

# Test Django
python manage.py check --deploy || print_warning "Ostrzeżenia deployment - sprawdź konfigurację SSL"

# Test importów
python -c "
import django
django.setup()
from django.conf import settings
print('Django konfiguracja: OK')
print(f'Debug mode: {settings.DEBUG}')
print(f'Allowed hosts: {settings.ALLOWED_HOSTS}')
"

# ========================
# PODSUMOWANIE
# ========================
print_status "Deployment zakończony!"
echo ""
print_status "NASTĘPNE KROKI W PLESK:"
echo "1. Sprawdź czy SSL jest aktywny (Let's Encrypt)"
echo "2. Skonfiguruj Python App w Plesk (jeśli dostępne)"
echo "3. Ustaw document root na katalog projektu"
echo "4. Testuj: https://$DOMAIN"

echo ""
print_status "PLIKI UTWORZONE:"
echo "- .htaccess (przekierowania)"
echo "- passenger_wsgi.py (WSGI entry point)"
echo "- staticfiles/ (pliki statyczne)"

echo ""
print_warning "SPRAWDŹ W PLESK:"
echo "- Hosting Settings → Python support"
echo "- SSL/TLS Certificate → Let's Encrypt"
echo "- File Manager → uprawnienia plików"

print_status "Aplikacja powinna być dostępna na: https://$DOMAIN"
