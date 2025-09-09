#!/bin/bash

# ================================================================
# Skrypt aktualizacji TWP Magazyn App na Ubuntu Server
# ================================================================

set -e

APP_DIR="/var/www/magazyn_app"
APP_USER="situ-twp"
BACKUP_DIR="$APP_DIR/backups"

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

# Sprawdź czy skrypt jest uruchamiany jako root
if [[ $EUID -ne 0 ]]; then
   print_error "Ten skrypt musi być uruchamiany jako root (sudo)"
   exit 1
fi

print_status "Rozpoczynam aktualizację aplikacji..."

# ========================
# BACKUP PRZED AKTUALIZACJĄ
# ========================
print_status "Tworzenie backupu przed aktualizacją..."

BACKUP_TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Backup bazy danych
sudo -u postgres pg_dump twp_db | gzip > "$BACKUP_DIR/pre_update_db_$BACKUP_TIMESTAMP.sql.gz"

# Backup kodu aplikacji
tar -czf "$BACKUP_DIR/pre_update_code_$BACKUP_TIMESTAMP.tar.gz" -C "$APP_DIR" app

# Backup plików statycznych
if [ -d "$APP_DIR/app/staticfiles" ]; then
    tar -czf "$BACKUP_DIR/pre_update_static_$BACKUP_TIMESTAMP.tar.gz" -C "$APP_DIR/app" staticfiles
fi

chown -R $APP_USER:$APP_USER "$BACKUP_DIR"
print_status "Backup utworzony: $BACKUP_TIMESTAMP"

# ========================
# AKTUALIZACJA KODU
# ========================
print_status "Pobieranie najnowszego kodu..."

cd "$APP_DIR/app"

# Sprawdź czy są lokalne zmiany
if [ -n "$(sudo -u $APP_USER git status --porcelain)" ]; then
    print_warning "Znaleziono lokalne zmiany w kodzie!"
    sudo -u $APP_USER git status
    
    read -p "Czy chcesz kontynuować? Lokalne zmiany zostaną zachowane (stash). [y/N]: " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_error "Aktualizacja przerwana"
        exit 1
    fi
    
    # Schowaj lokalne zmiany
    sudo -u $APP_USER git stash push -m "Auto-stash before update $BACKUP_TIMESTAMP"
fi

# Pobierz najnowszy kod
sudo -u $APP_USER git fetch origin
sudo -u $APP_USER git pull origin main

# ========================
# AKTUALIZACJA ŚRODOWISKA
# ========================
print_status "Aktualizacja środowiska Python..."

# Sprawdź czy requirements się zmieniły
if git diff HEAD~1 HEAD --name-only | grep -q requirements; then
    print_status "Wykryto zmiany w requirements, aktualizuję pakiety..."
    sudo -u $APP_USER $APP_DIR/venv/bin/pip install --upgrade pip
    sudo -u $APP_USER $APP_DIR/venv/bin/pip install -r requirements-prod.txt
else
    print_status "Brak zmian w requirements"
fi

# ========================
# DJANGO CHECKS
# ========================
print_status "Sprawdzanie konfiguracji Django..."

# Sprawdź deployment
if ! sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py check --deploy; then
    print_error "Błąd w konfiguracji Django!"
    exit 1
fi

# Sprawdź czy są nowe migracje
if sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py showmigrations | grep -q "\[ \]"; then
    print_status "Wykryto nowe migracje, wykonuję..."
    
    # Backup przed migracjami
    sudo -u postgres pg_dump twp_db | gzip > "$BACKUP_DIR/pre_migration_$BACKUP_TIMESTAMP.sql.gz"
    
    # Wykonaj migracje
    sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py migrate
    
    print_status "Migracje wykonane pomyślnie"
else
    print_status "Brak nowych migracji"
fi

# ========================
# PLIKI STATYCZNE
# ========================
print_status "Aktualizacja plików statycznych..."

sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py collectstatic --noinput --clear

# ========================
# RESTART USŁUG
# ========================
print_status "Restart usług..."

# Test konfiguracji przed restartem
systemctl stop magazyn_app

# Sprawdź czy aplikacja startuje
if sudo -u $APP_USER timeout 30 $APP_DIR/venv/bin/python manage.py check; then
    print_status "Test startu aplikacji: OK"
else
    print_error "Aplikacja nie może wystartować!"
    
    # Przywróć z backupu
    print_status "Przywracanie z backupu..."
    cd "$APP_DIR"
    rm -rf app_backup 2>/dev/null || true
    mv app app_backup
    tar -xzf "$BACKUP_DIR/pre_update_code_$BACKUP_TIMESTAMP.tar.gz"
    
    systemctl start magazyn_app
    exit 1
fi

# Restart aplikacji
systemctl start magazyn_app

# Sprawdź czy aplikacja działa
sleep 10
if systemctl is-active --quiet magazyn_app; then
    print_status "Aplikacja uruchomiona pomyślnie"
else
    print_error "Błąd uruchamiania aplikacji!"
    journalctl -u magazyn_app -n 20 --no-pager
    exit 1
fi

# Restart Nginx (na wszelki wypadek)
systemctl reload nginx

# ========================
# TESTY POST-UPDATE
# ========================
print_status "Testowanie aplikacji po aktualizacji..."

# Test health check
sleep 5
if curl -f -s -m 10 http://localhost/health/ > /dev/null; then
    print_status "Health check: OK"
else
    print_warning "Health check: FAILED"
fi

# Test admin panel
if curl -f -s -m 10 http://localhost/admin/login/ | grep -q "Django"; then
    print_status "Admin panel: OK"
else
    print_warning "Admin panel: problem"
fi

# Test static files
if curl -f -s -m 10 http://localhost/static/css/style.css > /dev/null 2>&1; then
    print_status "Static files: OK"
else
    print_warning "Static files: problem (może nie istnieć plik CSS)"
fi

# ========================
# CZYSZCZENIE
# ========================
print_status "Czyszczenie starych plików..."

# Usuń stare backupy (starsze niż 7 dni - zachowaj więcej podczas aktualizacji)
find "$BACKUP_DIR" -name "pre_update_*" -mtime +7 -delete 2>/dev/null || true

# Wyczyść cache Django (jeśli używany)
sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py shell -c "from django.core.cache import cache; cache.clear()" 2>/dev/null || true

# ========================
# PODSUMOWANIE
# ========================
print_status "Aktualizacja zakończona pomyślnie!"

echo ""
print_status "PODSUMOWANIE AKTUALIZACJI:"
echo "- Timestamp: $BACKUP_TIMESTAMP"
echo "- Backup lokalizacja: $BACKUP_DIR/pre_update_*_$BACKUP_TIMESTAMP.*"
echo "- Status aplikacji: $(systemctl is-active magazyn_app)"
echo "- Status Nginx: $(systemctl is-active nginx)"

echo ""
print_status "SPRAWDŹ APLIKACJĘ:"
SERVER_IP=$(hostname -I | awk '{print $1}')
echo "- http://$SERVER_IP/"
echo "- http://$SERVER_IP/admin/"

echo ""
print_status "PRZYDATNE KOMENDY:"
echo "- Logi aplikacji: sudo journalctl -u magazyn_app -f"
echo "- Status: sudo systemctl status magazyn_app"
echo "- Rollback: sudo /root/rollback_app.sh $BACKUP_TIMESTAMP"

# ========================
# TWORZENIE SKRYPTU ROLLBACK
# ========================
cat > /root/rollback_app.sh << 'EOF'
#!/bin/bash

if [ -z "$1" ]; then
    echo "Użycie: $0 TIMESTAMP"
    echo "Dostępne backupy:"
    ls -la /var/www/magazyn_app/backups/pre_update_*
    exit 1
fi

TIMESTAMP=$1
APP_DIR="/var/www/magazyn_app"
BACKUP_DIR="$APP_DIR/backups"

echo "Rollback do: $TIMESTAMP"

# Stop aplikacji
systemctl stop magazyn_app

# Przywróć kod
cd "$APP_DIR"
mv app app_broken_$(date +%Y%m%d_%H%M%S)
tar -xzf "$BACKUP_DIR/pre_update_code_$TIMESTAMP.tar.gz"

# Przywróć bazę danych
sudo -u postgres dropdb twp_db
sudo -u postgres createdb twp_db -O situ_db
zcat "$BACKUP_DIR/pre_update_db_$TIMESTAMP.sql.gz" | sudo -u postgres psql magazyn_app_prod
zcat "$BACKUP_DIR/pre_update_db_$TIMESTAMP.sql.gz" | sudo -u postgres psql twp_db

# Przywróć static files
if [ -f "$BACKUP_DIR/pre_update_static_$TIMESTAMP.tar.gz" ]; then
    cd "$APP_DIR/app"
    rm -rf staticfiles
    tar -xzf "$BACKUP_DIR/pre_update_static_$TIMESTAMP.tar.gz"
fi

# Restart
systemctl start magazyn_app
systemctl reload nginx

echo "Rollback zakończony"
EOF

chmod +x /root/rollback_app.sh

print_status "Skrypt rollback utworzony: /root/rollback_app.sh"
