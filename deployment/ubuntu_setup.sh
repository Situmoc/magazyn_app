#!/bin/bash

# ================================================================
# Skrypt instalacyjny dla TWP Magazyn App na Ubuntu Server LTS
# ================================================================

set -e  # Zatrzymaj przy błędzie

echo "=== Instalacja TWP Magazyn App na Ubuntu Server LTS ==="

# Zmienne konfiguracyjne
APP_NAME="magazyn_app"

APP_USER="situ-twp"
APP_DIR="/var/www/magazyn_app"
DOMAIN="yourdomain.com"  # Zmień na właściwą domenę
DB_NAME="twp_db"
DB_USER="situ_db"
DB_PASSWORD="Situmoc8909!"

# Kolory dla output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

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

print_status "Aktualizacja systemu..."
apt update && apt upgrade -y

print_status "Instalacja podstawowych pakietów..."
apt install -y software-properties-common curl wget git vim ufw fail2ban

# ========================
# PYTHON 3.12
# ========================
print_status "Instalacja Python 3.12..."
add-apt-repository ppa:deadsnakes/ppa -y
apt update
apt install -y python3.12 python3.12-venv python3.12-dev python3-pip
apt install -y build-essential libpq-dev

# Ustaw Python 3.12 jako domyślny
update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.12 1

# ========================
# POSTGRESQL
# ========================
print_status "Instalacja PostgreSQL..."
apt install -y postgresql postgresql-contrib

# Uruchom PostgreSQL
systemctl start postgresql
systemctl enable postgresql

print_status "Konfiguracja bazy danych PostgreSQL..."
# Wygeneruj hasło dla bazy danych
DB_PASSWORD=$(openssl rand -base64 32)

# Utwórz użytkownika i bazę danych
sudo -u postgres psql << EOF
CREATE USER ${DB_USER} WITH PASSWORD '${DB_PASSWORD}';
CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};
GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USER};
ALTER USER ${DB_USER} CREATEDB;
\q
EOF

print_status "Hasło bazy danych: ${DB_PASSWORD}"
echo "ZAPISZ TO HASŁO - będzie potrzebne w pliku .env!"

# ========================
# REDIS
# ========================
print_status "Instalacja Redis..."
apt install -y redis-server

# Konfiguracja Redis
sed -i 's/^# maxmemory <bytes>/maxmemory 256mb/' /etc/redis/redis.conf
sed -i 's/^# maxmemory-policy noeviction/maxmemory-policy allkeys-lru/' /etc/redis/redis.conf

systemctl restart redis-server
systemctl enable redis-server

# ========================
# NGINX
# ========================
print_status "Instalacja Nginx..."
apt install -y nginx

# ========================
# UŻYTKOWNIK APLIKACJI
# ========================
print_status "Tworzenie użytkownika aplikacji..."
useradd --system --shell /bin/bash --home-dir $APP_DIR --create-home $APP_USER
usermod -aG www-data $APP_USER

# ========================
# STRUKTURA KATALOGÓW
# ========================
print_status "Tworzenie struktury katalogów..."
mkdir -p $APP_DIR/{app,logs,backups,documents/{wyceny,faktury},venv}
mkdir -p /var/log/magazyn_app

# Ustaw właściciela
chown -R $APP_USER:$APP_USER $APP_DIR
chown -R $APP_USER:$APP_USER /var/log/magazyn_app

# ========================
# WKHTMLTOPDF (dla PDF)
# ========================
print_status "Instalacja wkhtmltopdf..."
apt install -y wkhtmltopdf

# ========================
# FIREWALL
# ========================
print_status "Konfiguracja firewall..."
ufw --force enable
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw allow 'Nginx Full'

# ========================
# FAIL2BAN
# ========================
print_status "Konfiguracja Fail2Ban..."
cat > /etc/fail2ban/jail.local << EOF
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 3

[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log

[nginx-http-auth]
enabled = true
filter = nginx-http-auth
logpath = /var/log/nginx/error.log

[nginx-limit-req]
enabled = true
filter = nginx-limit-req
logpath = /var/log/nginx/error.log
EOF

systemctl restart fail2ban
systemctl enable fail2ban

# ========================
# LOGROTATE
# ========================
print_status "Konfiguracja logrotate..."
cat > /etc/logrotate.d/magazyn_app << EOF
/var/log/magazyn_app/*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    create 0644 $APP_USER $APP_USER
    postrotate
        systemctl reload nginx
    endscript
}
EOF

# ========================
# SYSTEMD SERVICE
# ========================
print_status "Tworzenie usługi systemd..."
cat > /etc/systemd/system/magazyn_app.service << EOF
[Unit]
Description=TWP Magazyn App
After=network.target postgresql.service redis.service
Wants=postgresql.service redis.service

[Service]
Type=notify
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR/app
Environment=DJANGO_SETTINGS_MODULE=core.settings
ExecStart=$APP_DIR/venv/bin/gunicorn core.wsgi:application \\
    --bind unix:$APP_DIR/magazyn_app.sock \\
    --workers 3 \\
    --timeout 120 \\
    --max-requests 1000 \\
    --max-requests-jitter 100 \\
    --preload \\
    --access-logfile /var/log/magazyn_app/access.log \\
    --error-logfile /var/log/magazyn_app/gunicorn.log \\
    --log-level info
ExecReload=/bin/kill -s HUP \$MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# ========================
# NGINX KONFIGURACJA
# ========================
print_status "Konfiguracja Nginx..."
cat > /etc/nginx/sites-available/magazyn_app << EOF
server {
    listen 80;
    server_name $DOMAIN www.$DOMAIN;
    
    # Przekierowanie na HTTPS
    return 301 https://\$server_name\$request_uri;
}

server {
    listen 443 ssl http2;
    server_name $DOMAIN www.$DOMAIN;
    
    # SSL będzie skonfigurowane przez Certbot
    # ssl_certificate /etc/letsencrypt/live/$DOMAIN/fullchain.pem;
    # ssl_certificate_key /etc/letsencrypt/live/$DOMAIN/privkey.pem;
    
    # Bezpieczeństwo SSL
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options nosniff;
    add_header X-Frame-Options DENY;
    add_header X-XSS-Protection "1; mode=block";
    add_header Referrer-Policy "strict-origin-when-cross-origin";
    
    # Maksymalny rozmiar uploadu
    client_max_body_size 10M;
    
    # Logi
    access_log /var/log/nginx/magazyn_app_access.log;
    error_log /var/log/nginx/magazyn_app_error.log;
    
    # Statyczne pliki
    location /static/ {
        alias $APP_DIR/app/staticfiles/;
        expires 1y;
        add_header Cache-Control "public, immutable";
        add_header Vary Accept-Encoding;
        gzip_static on;
    }
    
    # Media pliki (jeśli są)
    location /media/ {
        alias $APP_DIR/app/media/;
        expires 1y;
        add_header Cache-Control "public";
    }
    
    # Favicon
    location = /favicon.ico {
        alias $APP_DIR/app/staticfiles/img/favicon.ico;
        expires 1y;
        add_header Cache-Control "public";
    }
    
    # Robots.txt
    location = /robots.txt {
        alias $APP_DIR/app/staticfiles/robots.txt;
        expires 1y;
        add_header Cache-Control "public";
    }
    
    # Główna aplikacja
    location / {
        proxy_pass http://unix:$APP_DIR/magazyn_app.sock;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_redirect off;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # Buffering
        proxy_buffering on;
        proxy_buffer_size 8k;
        proxy_buffers 8 8k;
    }
    
    # Health check
    location /health/ {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }
}
EOF

# Włącz konfigurację Nginx
ln -sf /etc/nginx/sites-available/magazyn_app /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# Test konfiguracji Nginx
nginx -t

# ========================
# SSL/CERTBOT
# ========================
print_status "Instalacja Certbot dla SSL..."
apt install -y certbot python3-certbot-nginx

print_status "CERTBOT SSL będzie skonfigurowane później. Uruchom:"
print_warning "sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN"
print_status "LUB skonfiguruj SSL przez Plesk Obsidian (Let's Encrypt)"

# ========================
# CRON JOBS
# ========================
print_status "Konfiguracja cron jobs..."
cat > /tmp/crontab_twp << EOF
# Certbot SSL renewal
0 12 * * * /usr/bin/certbot renew --quiet

# Backup bazy danych (codziennie o 2:00)
0 2 * * * cd $APP_DIR/app && ./venv/bin/python manage.py dbbackup

# Czyszczenie starych backupów (raz w tygodniu)
0 3 * * 0 find $APP_DIR/backups -name "*.sql.gz" -mtime +30 -delete

# Restart Gunicorn (raz w tygodniu)
0 4 * * 0 systemctl restart magazyn_app
EOF

crontab -u $APP_USER /tmp/crontab_twp
rm /tmp/crontab_twp

# ========================
# PODSUMOWANIE
# ========================
print_status "Instalacja podstawowa zakończona!"
echo ""
print_warning "NASTĘPNE KROKI:"
echo "1. Skopiuj kod aplikacji do $APP_DIR/app/"
echo "2. Utwórz plik .env z danymi:"
echo "   - SECRET_KEY (wygeneruj nowy!)"
echo "   - DB_PASSWORD=$DB_PASSWORD"
echo "   - ALLOWED_HOSTS=$DOMAIN,www.$DOMAIN"
echo "3. Uruchom skrypt deploy_app.sh"
echo "4. Skonfiguruj SSL: sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN"
echo ""
print_status "Hasło bazy danych: $DB_PASSWORD"
echo "ZAPISZ TO HASŁO!"
