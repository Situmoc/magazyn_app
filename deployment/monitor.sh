#!/bin/bash

# ================================================================
# Skrypt monitoringu TWP Magazyn App
# Uruchamiany przez cron co 5 minut
# ================================================================

APP_NAME="magazyn_app"
APP_DIR="/var/www/magazyn_app"
LOG_FILE="/var/log/magazyn_app/monitor.log"
ALERT_EMAIL="admin@yourdomain.com"  # Zmień na właściwy email

# Thresholds
DISK_THRESHOLD=85
MEMORY_THRESHOLD=90
CPU_THRESHOLD=80
LOAD_THRESHOLD=4.0

# Funkcja logowania
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a $LOG_FILE
}

# Funkcja wysyłania alertów (opcjonalna)
send_alert() {
    local subject="$1"
    local message="$2"
    
    # Jeśli masz skonfigurowany email
    # echo "$message" | mail -s "$subject" $ALERT_EMAIL
    
    log "ALERT: $subject - $message"
}

# ========================
# SPRAWDZENIE APLIKACJI
# ========================

# Sprawdź czy aplikacja działa
if ! systemctl is-active --quiet $APP_NAME; then
    log "ERROR: Aplikacja $APP_NAME nie działa, próbuję restart..."
    send_alert "App Down" "Aplikacja $APP_NAME nie działa"
    
    systemctl restart $APP_NAME
    sleep 15
    
    if systemctl is-active --quiet $APP_NAME; then
        log "INFO: Aplikacja $APP_NAME została pomyślnie zrestartowana"
        send_alert "App Restarted" "Aplikacja $APP_NAME została zrestartowana"
    else
        log "CRITICAL: Nie udało się zrestartować aplikacji $APP_NAME!"
        send_alert "App Critical" "Nie udało się zrestartować aplikacji $APP_NAME"
        exit 1
    fi
fi

# ========================
# SPRAWDZENIE NGINX
# ========================

if ! systemctl is-active --quiet nginx; then
    log "ERROR: Nginx nie działa, próbuję restart..."
    systemctl restart nginx
    sleep 5
    
    if systemctl is-active --quiet nginx; then
        log "INFO: Nginx został zrestartowany"
    else
        log "CRITICAL: Nie udało się zrestartować Nginx!"
        send_alert "Nginx Critical" "Nie udało się zrestartować Nginx"
    fi
fi

# ========================
# SPRAWDZENIE HTTP
# ========================

# Health check
if ! curl -f -s -m 10 http://localhost/health/ > /dev/null; then
    log "WARNING: Health check nie odpowiada"
    
    # Sprawdź czy to problem z socketem
    if [ ! -S "$APP_DIR/magazyn_app.sock" ]; then
        log "ERROR: Socket aplikacji nie istnieje"
        systemctl restart $APP_NAME
    fi
fi

# Test głównej strony
if ! curl -f -s -m 10 http://localhost/ > /dev/null; then
    log "WARNING: Główna strona nie odpowiada"
fi

# ========================
# SPRAWDZENIE ZASOBÓW
# ========================

# Zużycie dysku
DISK_USAGE=$(df /var/www | tail -1 | awk '{print $5}' | sed 's/%//')
if [ $DISK_USAGE -gt $DISK_THRESHOLD ]; then
    log "WARNING: Wysokie zużycie dysku: ${DISK_USAGE}%"
    send_alert "High Disk Usage" "Zużycie dysku: ${DISK_USAGE}%"
fi

# Zużycie pamięci
MEM_USAGE=$(free | grep Mem | awk '{printf("%.0f", $3/$2 * 100.0)}')
if [ $MEM_USAGE -gt $MEMORY_THRESHOLD ]; then
    log "WARNING: Wysokie zużycie pamięci: ${MEM_USAGE}%"
    send_alert "High Memory Usage" "Zużycie pamięci: ${MEM_USAGE}%"
fi

# Zużycie CPU (średnia z ostatnich 5 minut)
CPU_USAGE=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | sed 's/%us,//')
if (( $(echo "$CPU_USAGE > $CPU_THRESHOLD" | bc -l) )); then
    log "WARNING: Wysokie zużycie CPU: ${CPU_USAGE}%"
fi

# Load average
LOAD_AVG=$(uptime | awk -F'load average:' '{print $2}' | awk -F',' '{print $1}' | tr -d ' ')
if (( $(echo "$LOAD_AVG > $LOAD_THRESHOLD" | bc -l) )); then
    log "WARNING: Wysokie obciążenie systemu: $LOAD_AVG"
fi

# ========================
# SPRAWDZENIE BAZY DANYCH
# ========================

# Test połączenia z PostgreSQL
if ! sudo -u twp $APP_DIR/venv/bin/python $APP_DIR/app/manage.py check --database default &>/dev/null; then
    log "ERROR: Problem z połączeniem do bazy danych"
    send_alert "Database Error" "Problem z połączeniem do bazy danych"
fi

# ========================
# SPRAWDZENIE REDIS
# ========================

if ! redis-cli ping &>/dev/null; then
    log "WARNING: Redis nie odpowiada"
    systemctl restart redis-server
fi

# ========================
# SPRAWDZENIE LOGÓW
# ========================

# Sprawdź czy nie ma błędów w logach aplikacji
ERROR_COUNT=$(tail -100 /var/log/magazyn_app/errors.log 2>/dev/null | grep -c "$(date '+%Y-%m-%d')" || echo 0)
if [ $ERROR_COUNT -gt 10 ]; then
    log "WARNING: Dużo błędów w logach aplikacji: $ERROR_COUNT"
fi

# Sprawdź rozmiar logów
LOG_SIZE=$(du -sh /var/log/magazyn_app/ | cut -f1)
if [[ $LOG_SIZE =~ ^[0-9]+G ]]; then
    log "WARNING: Duże logi: $LOG_SIZE"
fi

# ========================
# CZYSZCZENIE STARYCH PLIKÓW
# ========================

# Usuń stare backupy (starsze niż 30 dni)
find $APP_DIR/backups -name "*.sql.gz" -mtime +30 -delete 2>/dev/null

# Usuń stare logi monitoringu (starsze niż 7 dni)
find /var/log/magazyn_app -name "monitor.log.*" -mtime +7 -delete 2>/dev/null

# ========================
# RAPORT KOŃCOWY
# ========================

# Co godzinę wyślij raport statusu (jeśli jest pełna godzina)
CURRENT_MINUTE=$(date +%M)
if [ "$CURRENT_MINUTE" = "00" ]; then
    log "INFO: Raport godzinny - Disk: ${DISK_USAGE}%, Memory: ${MEM_USAGE}%, CPU: ${CPU_USAGE}%, Load: $LOAD_AVG"
fi

# Sprawdź czy plik logów nie jest za duży (powyżej 50MB)
LOG_SIZE_BYTES=$(stat -c%s "$LOG_FILE" 2>/dev/null || echo 0)
if [ $LOG_SIZE_BYTES -gt 52428800 ]; then  # 50MB
    # Zachowaj ostatnie 1000 linii
    tail -1000 "$LOG_FILE" > "${LOG_FILE}.tmp"
    mv "${LOG_FILE}.tmp" "$LOG_FILE"
    log "INFO: Log został skrócony z powodu rozmiaru"
fi
