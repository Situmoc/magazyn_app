#!/bin/bash

# ================================================================
# Skrypt deployment dla TWP Magazyn App na Ubuntu Server
# Uruchom po ubuntu_setup.sh
# ================================================================

set -e

# Zmienne
APP_NAME="magazyn_app"
APP_USER="situ-twp"
APP_DIR="/var/www/magazyn_app"
REPO_URL="https://github.com/yourusername/twp-magazyn-app.git"  # Zmień na właściwy URL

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

print_status "Rozpoczynam deployment aplikacji..."

# ========================
# POBRANIE KODU
# ========================
print_status "Pobieranie kodu aplikacji..."

# Jeśli kod już istnieje, zaktualizuj
if [ -d "$APP_DIR/app/.git" ]; then
    print_status "Aktualizowanie istniejącego kodu..."
    cd $APP_DIR/app
    sudo -u $APP_USER git pull origin main
else
    print_status "Klonowanie repozytorium..."
    # Usuń katalog jeśli istnieje i jest pusty
    if [ -d "$APP_DIR/app" ]; then
        rmdir $APP_DIR/app 2>/dev/null || rm -rf $APP_DIR/app
    fi
    sudo -u $APP_USER git clone $REPO_URL $APP_DIR/app
fi

cd $APP_DIR/app

# ========================
# ŚRODOWISKO PYTHON
# ========================
print_status "Konfiguracja środowiska Python..."

# Utwórz virtual environment jeśli nie istnieje
if [ ! -d "$APP_DIR/venv" ]; then
    sudo -u $APP_USER python3.12 -m venv $APP_DIR/venv
fi

# Aktywuj venv i zainstaluj pakiety
sudo -u $APP_USER $APP_DIR/venv/bin/pip install --upgrade pip
sudo -u $APP_USER $APP_DIR/venv/bin/pip install -r requirements-prod.txt

# ========================
# PLIK .ENV
# ========================
if [ ! -f ".env" ]; then
    print_warning "Brak pliku .env! Tworzenie z przykładu..."
    sudo -u $APP_USER cp .env.example .env
    
    # Generuj SECRET_KEY
    SECRET_KEY=$(python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')
    
    print_warning "MUSISZ EDYTOWAĆ PLIK .env I UZUPEŁNIĆ:"
    echo "  - SECRET_KEY (wygenerowany): $SECRET_KEY"
    echo "  - DB_PASSWORD (z ubuntu_setup.sh)"
    echo "  - ALLOWED_HOSTS (twoja domena)"
    echo "  - Inne ustawienia..."
    
    # Zamień podstawowe wartości
    sed -i "s/your-very-long-secret-key-minimum-50-characters-with-special-chars!@#$%^&*/$SECRET_KEY/" .env
    sed -i "s/yourdomain.com/$(hostname -I | awk '{print $1}')/" .env
    
    print_error "ZATRZYMUJĘ - edytuj plik .env i uruchom ponownie"
    exit 1
fi

# ========================
# DJANGO SETUP
# ========================
print_status "Konfiguracja Django..."

# Testuj połączenie z bazą
sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py check --deploy

# Wykonaj migracje
sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py makemigrations
sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py migrate

# Zbierz pliki statyczne
sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py collectstatic --noinput

# Utwórz superuser jeśli nie istnieje
if ! sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py shell -c "from django.contrib.auth.models import User; print(User.objects.filter(is_superuser=True).exists())" | grep -q "True"; then
    print_status "Tworzenie superuser..."
    sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py createsuperuser
fi

# ========================
# UPRAWNIENIA
# ========================
print_status "Ustawianie uprawnień..."
chown -R $APP_USER:$APP_USER $APP_DIR
chmod -R 755 $APP_DIR
chmod -R 755 /var/log/magazyn_app

# Socket directory
mkdir -p /run/magazyn_app
chown $APP_USER:www-data /run/magazyn_app
chmod 755 /run/magazyn_app

# ========================
# SYSTEMD SERVICE
# ========================
print_status "Uruchamianie usług..."

# Reload systemd
systemctl daemon-reload

# Włącz i uruchom aplikację
systemctl enable magazyn_app
systemctl restart magazyn_app

# Sprawdź status
sleep 5
if systemctl is-active --quiet magazyn_app; then
    print_status "Aplikacja działa poprawnie!"
else
    print_error "Błąd uruchamiania aplikacji!"
    systemctl status magazyn_app
    exit 1
fi

# ========================
# NGINX
# ========================
print_status "Restart Nginx..."
systemctl restart nginx

if systemctl is-active --quiet nginx; then
    print_status "Nginx działa poprawnie!"
else
    print_error "Błąd Nginx!"
    systemctl status nginx
    exit 1
fi

# ========================
# TESTY
# ========================
print_status "Testowanie aplikacji..."

# Test health check
if curl -f -s http://localhost/health/ > /dev/null; then
    print_status "Health check: OK"
else
    print_warning "Health check: FAILED"
fi

# Test static files
if curl -f -s http://localhost/static/css/style.css > /dev/null; then
    print_status "Static files: OK"
else
    print_warning "Static files: problem (może nie istnieć plik CSS)"
fi

# ========================
# BACKUP SETUP
# ========================
print_status "Konfiguracja backupów..."

# Utwórz pierwszy backup
sudo -u $APP_USER $APP_DIR/venv/bin/python manage.py dumpdata > $APP_DIR/backups/initial_data_$(date +%Y%m%d_%H%M%S).json

# Backup bazy danych
sudo -u postgres pg_dump twp_db | gzip > $APP_DIR/backups/initial_db_$(date +%Y%m%d_%H%M%S).sql.gz

chown -R $APP_USER:$APP_USER $APP_DIR/backups

# ========================
# MONITORING SETUP
# ========================
print_status "Konfiguracja monitoringu..."

# Prosty skrypt monitorujący
cat > /usr/local/bin/check_magazyn_app << 'EOF'
#!/bin/bash

APP_NAME="magazyn_app"
LOG_FILE="/var/log/magazyn_app/monitor.log"

# Funkcja logowania
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> $LOG_FILE
}

# Sprawdź czy aplikacja działa
if ! systemctl is-active --quiet $APP_NAME; then
    log "ERROR: Aplikacja nie działa, restartuję..."
    systemctl restart $APP_NAME
    sleep 10
    
    if systemctl is-active --quiet $APP_NAME; then
        log "INFO: Aplikacja została pomyślnie zrestartowana"
    else
        log "CRITICAL: Nie udało się zrestartować aplikacji!"
    fi
fi

# Sprawdź połączenie HTTP
if ! curl -f -s http://localhost/health/ > /dev/null; then
    log "WARNING: Health check nie odpowiada"
fi

# Sprawdź zużycie dysku
DISK_USAGE=$(df /var/www | tail -1 | awk '{print $5}' | sed 's/%//')
if [ $DISK_USAGE -gt 85 ]; then
    log "WARNING: Wysokie zużycie dysku: ${DISK_USAGE}%"
fi

# Sprawdź pamięć
MEM_USAGE=$(free | grep Mem | awk '{printf("%.0f", $3/$2 * 100.0)}')
if [ $MEM_USAGE -gt 90 ]; then
    log "WARNING: Wysokie zużycie pamięci: ${MEM_USAGE}%"
fi
EOF

chmod +x /usr/local/bin/check_magazyn_app

# Dodaj do crontab
echo "*/5 * * * * /usr/local/bin/check_magazyn_app" | crontab -u $APP_USER -

# ========================
# PODSUMOWANIE
# ========================
print_status "Deployment zakończony pomyślnie!"
echo ""
print_status "STATUS USŁUG:"
systemctl is-active magazyn_app && echo "✅ Magazyn App: RUNNING" || echo "❌ Magazyn App: STOPPED"
systemctl is-active nginx && echo "✅ Nginx: RUNNING" || echo "❌ Nginx: STOPPED"
systemctl is-active postgresql && echo "✅ PostgreSQL: RUNNING" || echo "❌ PostgreSQL: STOPPED"
systemctl is-active redis && echo "✅ Redis: RUNNING" || echo "❌ Redis: STOPPED"

echo ""
print_status "NASTĘPNE KROKI:"
echo "1. Skonfiguruj SSL: sudo certbot --nginx -d yourdomain.com"
echo "2. Sprawdź logi: journalctl -u magazyn_app -f"
echo "3. Testuj aplikację na: http://$(hostname -I | awk '{print $1}')"
echo "4. Panel admin: http://$(hostname -I | awk '{print $1}')/admin/"

echo ""
print_status "PRZYDATNE KOMENDY:"
echo "- Restart aplikacji: sudo systemctl restart magazyn_app"
echo "- Logi aplikacji: sudo journalctl -u magazyn_app -f"
echo "- Logi Nginx: sudo tail -f /var/log/nginx/magazyn_app_*.log"
echo "- Status: sudo systemctl status magazyn_app"
echo "- Shell Django: sudo -u situ-twp /var/www/magazyn_app/venv/bin/python /var/www/magazyn_app/app/manage.py shell"

print_status "Aplikacja powinna być dostępna na: http://$(hostname -I | awk '{print $1}')/"
