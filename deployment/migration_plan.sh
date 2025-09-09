#!/bin/bash

# ================================================================
# MIGRACJA TWP Magazyn App na nową domenę twp-app.aerialsilks.eu
# Z Ubuntu serwera 192.168.18.249 na Plesk/hosting
# ================================================================

set -e

# Kolory
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_header() {
    echo -e "${BLUE}===========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}===========================================${NC}"
}

print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# Zmienne migracji
OLD_SERVER="192.168.18.249"
NEW_DOMAIN="twp-app.aerialsilks.eu"
OLD_DB_NAME="twp_db"
OLD_DB_USER="situ_db"
NEW_DB_NAME="magazyn_app_prod"
NEW_DB_USER="twp_user"

print_header "PLAN MIGRACJI TWP MAGAZYN APP"

echo "📋 PARAMETRY MIGRACJI:"
echo "   Stary serwer: $OLD_SERVER (lokalny Ubuntu)"
echo "   Nowa domena: $NEW_DOMAIN (Plesk hosting)"
echo "   Stara baza: $OLD_DB_NAME ($OLD_DB_USER)"
echo "   Nowa baza: $NEW_DB_NAME ($NEW_DB_USER)"
echo ""

print_header "KROK 1: BACKUP OBECNEJ APLIKACJI"

print_info "Na starym serwerze Ubuntu ($OLD_SERVER):"
echo "
# 1.1 Backup bazy danych
sudo -u postgres pg_dump $OLD_DB_NAME > /tmp/twp_backup_$(date +%Y%m%d_%H%M%S).sql

# 1.2 Backup plików aplikacji  
cd /var/www/magazyn_app  # lub gdzie masz aplikację
tar -czf /tmp/twp_app_backup_$(date +%Y%m%d_%H%M%S).tar.gz .

# 1.3 Backup plików użytkownika (PDF, dokumenty)
tar -czf /tmp/twp_documents_backup_$(date +%Y%m%d_%H%M%S).tar.gz Wyceny/ Faktury/ 2>/dev/null || true

# 1.4 Export danych Django (dodatkowy backup)
python manage.py dumpdata > /tmp/twp_django_data_$(date +%Y%m%d_%H%M%S).json
"

print_header "KROK 2: PRZYGOTOWANIE NOWEGO ŚRODOWISKA"

print_info "Na nowym serwerze (twp-app.aerialsilks.eu):"
echo "
# 2.1 Utwórz bazę PostgreSQL w Plesk
# Dashboard → Bazy danych → Dodaj PostgreSQL:
# Nazwa: $NEW_DB_NAME
# Użytkownik: $NEW_DB_USER  
# Hasło: [nowe bezpieczne hasło]

# 2.2 Sprawdź wersje Python/PostgreSQL
python3 --version
psql --version
"

print_header "KROK 3: TRANSFER PLIKÓW"

print_info "Transfer z Ubuntu na nowy serwer:"
echo "
# 3.1 Skopiuj backup na nowy serwer
scp user@$OLD_SERVER:/tmp/twp_*backup*.* user@new-server:/tmp/

# 3.2 Lub użyj FTP/SFTP przez Plesk File Manager
# Upload plików backup do katalogu tymczasowego
"

print_header "KROK 4: KONFIGURACJA .ENV DLA NOWEJ DOMENY"

print_info "Nowy plik .env dla $NEW_DOMAIN:"
cat > /tmp/new_env_template << 'ENV_TEMPLATE'
# ========================
# DJANGO CORE - NOWA DOMENA  
# ========================
SECRET_KEY="+c-oedtn++-3xao6-8-wvrfkteo(18bwu$9&nd_ndnb(-%-x!-"
DEBUG=False
ALLOWED_HOSTS=twp-app.aerialsilks.eu,www.twp-app.aerialsilks.eu

# ========================
# DATABASE - NOWA KONFIGURACJA
# ========================
DB_NAME=magazyn_app_prod
DB_USER=twp_user
DB_PASSWORD=[NOWE_HASŁO_Z_PLESK]
DB_HOST=localhost
DB_PORT=5432

# ========================
# SECURITY - HTTPS PLESK
# ========================
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
SECURE_PROXY_SSL_HEADER=HTTP_X_FORWARDED_PROTO,https

# ========================
# PATHS - PLESK HOSTING
# ========================
QUOTES_DIR=/var/www/vhosts/twp-app.aerialsilks.eu/documents/wyceny
INVOICES_DIR=/var/www/vhosts/twp-app.aerialsilks.eu/documents/faktury  
BACKUPS_DIR=/var/www/vhosts/twp-app.aerialsilks.eu/backups

# ========================
# FIRMA - ZACHOWANE DANE
# ========================
COMPANY_NAME="Taniec w Powietrzu"
COMPANY_STREET="Ul.Pabianicka 119/131"
COMPANY_POSTAL_CODE="93-490"
COMPANY_CITY="Łódź"
COMPANY_PHONE="+48728108033"
COMPANY_EMAIL="sklep@taniecwpowietrzu.pl"

# ========================
# OTHER - NOWA DOMENA
# ========================
SITE_URL=https://twp-app.aerialsilks.eu
TIME_ZONE="Europe/Warsaw"
START_SCHEDULER=true
BACKUPS_RETENTION_DAYS=30
HISTORY_RETENTION_DAYS=365
ENV_TEMPLATE

print_status "Szablon .env zapisany w /tmp/new_env_template"

print_header "KROK 5: PRZYWRACANIE BAZY DANYCH"

print_info "Na nowym serwerze:"
echo "
# 5.1 Przywróć bazę danych z backupu
psql -h localhost -U $NEW_DB_USER -d $NEW_DB_NAME < /tmp/twp_backup_*.sql

# 5.2 Sprawdź czy dane zostały przywrócone
psql -h localhost -U $NEW_DB_USER -d $NEW_DB_NAME -c \"\\dt\"
psql -h localhost -U $NEW_DB_USER -d $NEW_DB_NAME -c \"SELECT COUNT(*) FROM products_product;\"
"

print_header "KROK 6: DEPLOYMENT APLIKACJI"

print_info "Deployment na nowym serwerze:"
echo "
# 6.1 Wypakuj kod aplikacji
cd /var/www/vhosts/twp-app.aerialsilks.eu/httpdocs
tar -xzf /tmp/twp_app_backup_*.tar.gz

# 6.2 Skopiuj nowy plik .env
cp /tmp/new_env_template .env
# EDYTUJ .env i wstaw właściwe hasło bazy!

# 6.3 Setup virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-prod.txt

# 6.4 Django setup
python manage.py check
python manage.py migrate  # Zaktualizuje schemę jeśli potrzeba
python manage.py collectstatic --noinput

# 6.5 Test połączenia z bazą
python manage.py shell -c \"
from django.db import connection
cursor = connection.cursor()
cursor.execute('SELECT COUNT(*) FROM products_product')
print('Produkty w bazie:', cursor.fetchone()[0])
\"
"

print_header "KROK 7: KONFIGURACJA PLESK"

print_info "Ustawienia w panelu Plesk:"
echo "
# 7.1 Python Application (jeśli dostępne)
# Hosting Settings → Python → 
#   - Python version: 3.x
#   - App root: /httpdocs
#   - App URL: /
#   - Startup file: passenger_wsgi.py

# 7.2 Nginx konfiguracja (jeśli potrzebna)
# Dodatkowe dyrektywy dla static files

# 7.3 SSL - już skonfigurowane ✅
# Let's Encrypt aktywny dla twp-app.aerialsilks.eu
"

print_header "KROK 8: TESTOWANIE"

print_info "Sprawdzenia po migracji:"
echo "
# 8.1 Test SSL
curl -I https://twp-app.aerialsilks.eu

# 8.2 Test aplikacji Django
curl -L https://twp-app.aerialsilks.eu/admin/login/

# 8.3 Test logowania admin
# Sprawdź czy możesz się zalogować na panel admin

# 8.4 Test funkcjonalności
# - Sprawdź listę produktów
# - Sprawdź generowanie PDF (wyceny)
# - Sprawdź dashboard z danymi
# - Sprawdź logi EventLog
"

print_header "KROK 9: PRZEŁĄCZENIE RUCHU"

print_info "Finalizacja migracji:"
echo "
# 9.1 Aktualizuj DNS (jeśli potrzeba)
# Skieruj domenę główną na nowy serwer

# 9.2 Informuj użytkowników
# Nowy adres: https://twp-app.aerialsilks.eu
# Stary adres: http://$OLD_SERVER (dezaktywuj później)

# 9.3 Monitoring
# Sprawdzaj logi w Plesk przez pierwsze dni
"

print_header "KROK 10: CLEANUP"

print_info "Po potwierdzeniu że wszystko działa:"
echo "
# 10.1 Usuń pliki backup z /tmp/
rm -f /tmp/twp_*backup*

# 10.2 Dezaktywuj starą aplikację (opcjonalnie)
# systemctl stop magazyn_app  # na starym serwerze

# 10.3 Konfiguruj automatyczne backupy na nowym serwerze
"

print_header "MOŻLIWE PROBLEMY I ROZWIĄZANIA"

echo "🔧 TROUBLESHOOTING:"
echo ""
print_warning "Problem: Aplikacja nie startuje"
echo "   Rozwiązanie: python manage.py check --deploy"
echo "   Sprawdź logi Plesk w panelu"
echo ""
print_warning "Problem: Błąd bazy danych"  
echo "   Rozwiązanie: Sprawdź credentials w .env"
echo "   Test: python manage.py dbshell"
echo ""
print_warning "Problem: Static files nie działają"
echo "   Rozwiązanie: python manage.py collectstatic --clear"
echo "   Sprawdź uprawnienia katalogów"
echo ""
print_warning "Problem: SSL nie przekierowuje"
echo "   Rozwiązanie: Włącz 'Redirect HTTP to HTTPS' w Plesk"
echo ""

print_header "WSPARCIE"

echo "📞 W razie problemów:"
echo "   1. Sprawdź logi w Plesk Panel → Logs"
echo "   2. Test Django: python manage.py shell"  
echo "   3. Test bazy: python manage.py dbshell"
echo "   4. Backup zawsze dostępny na starym serwerze"
echo ""
print_status "Plan migracji gotowy! Rozpocznij od Kroku 1 (backup)."
