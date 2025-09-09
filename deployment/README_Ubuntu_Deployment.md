# ================================================================
# Instrukcja deployment na Ubuntu Server LTS
# TWP Magazyn App
# ================================================================

## 📋 Wymagania systemu

- **Ubuntu Server 22.04 LTS** lub nowszy
- **Minimum 2GB RAM** (zalecane 4GB)
- **20GB wolnego miejsca** na dysku
- **Dostęp root** do serwera
- **Domena** skierowana na serwer (opcjonalnie)

---

## 🚀 Instrukcja instalacji

### Krok 1: Przygotowanie serwera

```bash
# Zaloguj się na serwer jako root
ssh root@your-server-ip

# Lub przez użytkownika z sudo
ssh username@your-server-ip
sudo su -
```

### Krok 2: Pobranie skryptów instalacyjnych

```bash
# Pobierz repozytorium lub skopiuj pliki deployment/
# Opcja A: Przez git (jeśli repo jest publiczne)
git clone https://github.com/yourusername/twp-magazyn-app.git
cd twp-magazyn-app/deployment/

# Opcja B: Skopiuj ręcznie pliki:
# - ubuntu_setup.sh
# - deploy_app.sh
# - .env.example (do głównego katalogu app)
```

### Krok 3: Konfiguracja podstawowa

```bash
# Nadaj uprawnienia wykonywania
chmod +x ubuntu_setup.sh deploy_app.sh

# EDYTUJ ZMIENNE W ubuntu_setup.sh:
nano ubuntu_setup.sh
# Zmień:
# - DOMAIN="yourdomain.com" na właściwą domenę
# - DB_NAME, DB_USER (jeśli chcesz inne nazwy)
```

### Krok 4: Instalacja podstawowego środowiska

```bash
# Uruchom skrypt instalacyjny
./ubuntu_setup.sh
```

**Ten skrypt zainstaluje:**
- Python 3.12
- PostgreSQL + Redis
- Nginx + SSL (Certbot)
- Firewall (UFW) + Fail2Ban
- Użytkownika systemowego 'twp'
- Strukturę katalogów
- Usługi systemd

**⚠️ ZAPISZ HASŁO BAZY DANYCH wyświetlone na końcu!**

### Krok 5: Deployment aplikacji

```bash
# EDYTUJ URL repozytorium w deploy_app.sh
nano deploy_app.sh
# Zmień REPO_URL na właściwy adres

# Skopiuj kod aplikacji do /var/www/magazyn_app/app/
# Opcja A: przez git (automatycznie w skrypcie)
# Opcja B: skopiuj ręcznie przez scp/rsync

# Uruchom deployment
./deploy_app.sh
```

### Krok 6: Konfiguracja .env

```bash
# Przejdź do katalogu aplikacji
cd /var/www/magazyn_app/app/

# Edytuj plik .env (został utworzony z .env.example)
nano .env
```

**Wypełnij wymagane zmienne:**
```env
SECRET_KEY=wygenerowany-klucz-z-deploy-app.sh
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com,ip-serwera
DB_PASSWORD=hasło-z-ubuntu-setup.sh
```

### Krok 7: Finalizacja

```bash
# Uruchom ponownie deploy_app.sh po edycji .env
./deploy_app.sh

# Utwórz superusera (jeśli nie został utworzony)
sudo -u twp /var/www/magazyn_app/venv/bin/python /var/www/magazyn_app/app/manage.py createsuperuser
```

### Krok 8: SSL Certificate

```bash
# Skonfiguruj SSL przez Let's Encrypt
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Testuj automatyczne odnowienie
sudo certbot renew --dry-run
```

---

## 🔧 Zarządzanie aplikacją

### Podstawowe komendy

```bash
# Status usług
sudo systemctl status magazyn_app
sudo systemctl status nginx
sudo systemctl status postgresql
sudo systemctl status redis

# Restart aplikacji
sudo systemctl restart magazyn_app

# Logi w czasie rzeczywistym
sudo journalctl -u magazyn_app -f

# Logi Nginx
sudo tail -f /var/log/nginx/magazyn_app_access.log
sudo tail -f /var/log/nginx/magazyn_app_error.log

# Shell Django
sudo -u twp /var/www/magazyn_app/venv/bin/python /var/www/magazyn_app/app/manage.py shell
```

### Aktualizacja aplikacji

```bash
cd /var/www/magazyn_app/app/

# Pobierz najnowszy kod
sudo -u twp git pull origin main

# Zainstaluj nowe zależności
sudo -u twp /var/www/magazyn_app/venv/bin/pip install -r requirements-prod.txt

# Wykonaj migracje
sudo -u twp /var/www/magazyn_app/venv/bin/python manage.py migrate

# Zbierz pliki statyczne
sudo -u twp /var/www/magazyn_app/venv/bin/python manage.py collectstatic --noinput

# Restart aplikacji
sudo systemctl restart magazyn_app
```

### Backup i restore

```bash
# Backup bazy danych
sudo -u postgres pg_dump magazyn_app_prod | gzip > backup_$(date +%Y%m%d_%H%M%S).sql.gz

# Backup aplikacji (Django dumpdata)
sudo -u twp /var/www/magazyn_app/venv/bin/python /var/www/magazyn_app/app/manage.py dumpdata > data_backup_$(date +%Y%m%d_%H%M%S).json

# Restore bazy danych
sudo -u postgres psql magazyn_app_prod < backup_file.sql
```

---

## 🔒 Bezpieczeństwo

### Firewall (UFW)
```bash
# Status firewall
sudo ufw status

# Dodaj nowy port (jeśli potrzebny)
sudo ufw allow 8080

# Usuń regułę
sudo ufw delete allow 8080
```

### Fail2Ban
```bash
# Status Fail2Ban
sudo fail2ban-client status

# Status konkretnego jail
sudo fail2ban-client status sshd
sudo fail2ban-client status nginx-http-auth

# Odblokuj IP
sudo fail2ban-client set sshd unbanip IP_ADDRESS
```

### Monitoring logów
```bash
# Logi bezpieczeństwa
sudo tail -f /var/log/auth.log

# Logi aplikacji
sudo tail -f /var/log/magazyn_app/django.log

# Błędy aplikacji
sudo tail -f /var/log/magazyn_app/errors.log
```

---

## 🚨 Rozwiązywanie problemów

### Aplikacja nie startuje

```bash
# Sprawdź logi systemd
sudo journalctl -u magazyn_app -n 50

# Sprawdź konfigurację Django
sudo -u twp /var/www/magazyn_app/venv/bin/python /var/www/magazyn_app/app/manage.py check --deploy

# Sprawdź połączenie z bazą
sudo -u twp /var/www/magazyn_app/venv/bin/python /var/www/magazyn_app/app/manage.py dbshell
```

### Nginx 502 Bad Gateway

```bash
# Sprawdź czy aplikacja działa
sudo systemctl status magazyn_app

# Sprawdź socket
ls -la /var/www/magazyn_app/magazyn_app.sock

# Sprawdź logi Nginx
sudo tail -f /var/log/nginx/magazyn_app_error.log
```

### Problemy z plikami statycznymi

```bash
# Zbierz ponownie pliki statyczne
sudo -u twp /var/www/magazyn_app/venv/bin/python /var/www/magazyn_app/app/manage.py collectstatic --noinput --clear

# Sprawdź uprawnienia
ls -la /var/www/magazyn_app/app/staticfiles/

# Test bezpośredni
curl -I http://localhost/static/css/style.css
```

---

## 📞 Wsparcie

W przypadku problemów sprawdź:

1. **Logi systemowe**: `sudo journalctl -u magazyn_app -f`
2. **Logi Nginx**: `/var/log/nginx/magazyn_app_*.log`
3. **Logi aplikacji**: `/var/log/magazyn_app/*.log`
4. **Status usług**: `systemctl status magazyn_app nginx postgresql redis`

---

## 📁 Struktura katalogów

```
/var/www/magazyn_app/
├── app/                    # Kod aplikacji Django
├── venv/                   # Virtual environment Python
├── logs/                   # Logi aplikacji
├── backups/               # Backupy bazy i danych
├── documents/             # Dokumenty generowane
│   ├── wyceny/           # Wyceny PDF
│   └── faktury/          # Faktury PDF
└── magazyn_app.sock      # Socket Gunicorn

/var/log/magazyn_app/      # Logi aplikacji
├── django.log
├── errors.log
├── access.log
├── gunicorn.log
└── monitor.log
```
