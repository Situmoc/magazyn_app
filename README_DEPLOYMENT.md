# Instrukcja Wdrożenia TWP Magazyn App na Ubuntu Server LTS

## 📋 Przegląd
Ten dokument opisuje proces wdrożenia aplikacji TWP Magazyn App na serwerze Ubuntu Server LTS z bazą danych PostgreSQL.

## 🛠️ Wymagania Systemowe
- **OS**: Ubuntu Server LTS 22.04 lub nowszy
- **Python**: 3.12
- **Baza danych**: PostgreSQL 14+
- **Serwer web**: Nginx
- **Process manager**: Systemd + Gunicorn
- **RAM**: Minimum 2GB, rekomendowane 4GB
- **Miejsce na dysku**: Minimum 10GB

## 🚀 Proces Wdrożenia

### Krok 1: Przygotowanie Serwera
```bash
# Skopiuj pliki deployment na serwer
scp -r deployment/ user@your-server:/tmp/

# Uruchom skrypt instalacyjny
sudo chmod +x /tmp/deployment/ubuntu_setup.sh
sudo /tmp/deployment/ubuntu_setup.sh
```

**Co zostanie zainstalowane:**
- Python 3.12 + pip
- PostgreSQL 14+
- Nginx
- Redis (opcjonalne, dla cache)
- wkhtmltopdf (dla generowania PDF)
- Firewall (UFW) + Fail2Ban
- Certbot (dla SSL)

### Krok 2: Deployment Aplikacji
```bash
# Skopiuj kod aplikacji na serwer
# Opcja A: Git (rekomendowane)
cd /var/www/magazyn_app/app
sudo -u twp git clone https://github.com/your-repo/twp-magazyn-app.git .

# Opcja B: SCP/RSYNC
rsync -av --exclude='.venv' --exclude='*.pyc' ./ user@server:/var/www/magazyn_app/app/

# Uruchom deployment
sudo chmod +x /var/www/magazyn_app/app/deployment/deploy_app.sh
sudo /var/www/magazyn_app/app/deployment/deploy_app.sh
```

### Krok 3: Konfiguracja .env
```bash
# Skopiuj przykładowy plik
sudo -u twp cp /var/www/magazyn_app/app/.env.example /var/www/magazyn_app/app/.env

# Edytuj konfigurację
sudo -u twp nano /var/www/magazyn_app/app/.env
```

**Kluczowe ustawienia w .env:**
```bash
SECRET_KEY=your-generated-secret-key-50-chars-minimum
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DB_PASSWORD=password-from-ubuntu-setup-sh
SITE_URL=https://yourdomain.com
```

### Krok 4: SSL/HTTPS
```bash
# Skonfiguruj SSL certyfikat
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Lub jeśli używasz Plesk
# Włącz Let's Encrypt w panelu Plesk
```

## 🔧 Zarządzanie Aplikacją

### Podstawowe Komendy
```bash
# Status aplikacji
sudo systemctl status magazyn_app

# Restart aplikacji
sudo systemctl restart magazyn_app

# Logi aplikacji
sudo journalctl -u magazyn_app -f

# Logi Nginx
sudo tail -f /var/log/nginx/magazyn_app_error.log
```

### Django Management
```bash
# Zmiana na użytkownika aplikacji
sudo -u twp -s

# Migracje
cd /var/www/magazyn_app/app
./venv/bin/python manage.py migrate

# Collectstatic
./venv/bin/python manage.py collectstatic --noinput

# Tworzenie superuser
./venv/bin/python manage.py createsuperuser
```

## 💾 Backup i Przywracanie

### Backup Bazy Danych
```bash
# Automatyczny backup (cron)
sudo -u twp pg_dump magazyn_app_prod > /var/www/magazyn_app/backups/backup_$(date +%Y%m%d_%H%M%S).sql

# Kompresja
gzip /var/www/magazyn_app/backups/backup_*.sql
```

### Przywracanie
```bash
# Przywróć bazę
sudo -u postgres psql -c "DROP DATABASE IF EXISTS magazyn_app_prod;"
sudo -u postgres psql -c "CREATE DATABASE magazyn_app_prod OWNER magazyn_user;"
sudo -u postgres psql magazyn_app_prod < backup_file.sql
```

## 🛡️ Bezpieczeństwo

### Konfiguracja Firewall
```bash
# Status UFW
sudo ufw status

# Dozwolone porty
sudo ufw allow ssh
sudo ufw allow 'Nginx Full'
```

### Monitorowanie
```bash
# Fail2Ban status
sudo fail2ban-client status

# Sprawdź zbanowane IP
sudo fail2ban-client status sshd
```

## 📊 Monitoring i Logowanie

### Lokalizacje Logów
- **Django**: `/var/log/magazyn_app/django.log`
- **Gunicorn**: `/var/log/magazyn_app/gunicorn.log`
- **Nginx**: `/var/log/nginx/magazyn_app_error.log`
- **System**: `sudo journalctl -u magazyn_app`

### Rotacja Logów
Automatycznie skonfigurowana przez logrotate:
- Rotacja: codziennie
- Retencja: 14 dni
- Kompresja: tak

## ⚡ Optymalizacja Wydajności

### Gunicorn Workers
```bash
# Oblicz liczbę workers
# Formula: (2 x CPU cores) + 1
nproc  # sprawdź liczbę cores

# Edytuj /etc/systemd/system/magazyn_app.service
# --workers 3  # dla 1 CPU
# --workers 5  # dla 2 CPU
```

### PostgreSQL Tuning
```bash
# Edytuj /etc/postgresql/14/main/postgresql.conf
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 4MB
```

## 🔍 Troubleshooting

### Aplikacja nie startuje
```bash
# Sprawdź logi
sudo journalctl -u magazyn_app -n 50

# Sprawdź konfigurację
sudo -u twp /var/www/magazyn_app/venv/bin/python /var/www/magazyn_app/app/manage.py check --deploy

# Sprawdź uprawnienia
ls -la /var/www/magazyn_app/
```

### Błędy bazy danych
```bash
# Test połączenia
sudo -u twp /var/www/magazyn_app/venv/bin/python /var/www/magazyn_app/app/manage.py dbshell

# Sprawdź czy PostgreSQL działa
sudo systemctl status postgresql
```

### Problemy z SSL
```bash
# Sprawdź certyfikat
sudo certbot certificates

# Odnów certyfikat
sudo certbot renew --dry-run

# Test konfiguracji Nginx
sudo nginx -t
```

## 📞 Wsparcie

### Sprawdzenia przed kontaktem z supportem
1. Status wszystkich serwisów: `sudo systemctl status magazyn_app nginx postgresql`
2. Logi błędów: `sudo journalctl -u magazyn_app -n 100`
3. Test konfiguracji: `sudo nginx -t`
4. Dostępne miejsce: `df -h`
5. Pamięć RAM: `free -h`

### Przydatne komendy diagnostyczne
```bash
# System info
uname -a
cat /etc/os-release

# Service status
sudo systemctl list-units --failed

# Network
sudo netstat -tulpn | grep :80
sudo netstat -tulpn | grep :443

# Disk usage
sudo du -sh /var/www/magazyn_app/*
```

---

📝 **Notatka**: Ten dokument opisuje standardowe wdrożenie. W przypadku specyficznych wymagań lub problemów, skonsultuj się z administratorem systemu.
