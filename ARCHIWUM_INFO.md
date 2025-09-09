# 📦 Archiwum Produkcyjne TWP Magazyn App

## 📁 Utworzone archiwum: `twp_app_production_20250908_215114.tar.gz`
**Rozmiar:** 0.87 MB  
**Data utworzenia:** 8 września 2025, 21:51

## 📋 Zawartość archiwum

### ✅ Uwzględnione pliki:
- **Kod aplikacji:** Wszystkie moduły Python (clients, core, dashboard, maintenance, products, sales)
- **Konfiguracja:** .env.example, requirements.txt, requirements-prod.txt
- **Deployment:** Wszystkie skrypty w folderze `deployment/`
- **Statyczne pliki:** `static/` (pliki źródłowe)
- **Dokumentacja:** README.md, README_DEPLOYMENT.md
- **Django:** manage.py, templates/
- **Migracje:** Wszystkie pliki migracji

### ❌ Wykluczone pliki (.deployignore):
- `.venv/` - środowisko wirtualne (będzie utworzone na serwerze)
- `__pycache__/`, `*.pyc` - cache Python
- `.env` - lokalny plik konfiguracyjny
- `staticfiles/` - będzie regenerowane przez collectstatic
- `*.sqlite3`, `*.db` - lokalne bazy danych
- `logs/`, `*.log` - pliki logów
- `backups/` - lokalne backupy
- `.git/` - repozytorium Git
- IDE files (`.vscode/`, `.idea/`)

## 🚀 Instrukcja użycia na serwerze

### 1. Kopiowanie na serwer:
```bash
scp twp_app_production_20250908_215114.tar.gz user@your-server:/tmp/
```

### 2. Rozpakowywanie:
```bash
ssh user@your-server
cd /var/www/magazyn_app/app
sudo tar -xzf /tmp/twp_app_production_20250908_215114.tar.gz
sudo chown -R twp:twp /var/www/magazyn_app/app
```

### 3. Deployment:
```bash
# Jeśli pierwszy raz:
sudo /var/www/magazyn_app/app/deployment/ubuntu_setup.sh
sudo /var/www/magazyn_app/app/deployment/deploy_app.sh

# Jeśli aktualizacja:
sudo systemctl stop magazyn_app
sudo -u twp /var/www/magazyn_app/venv/bin/pip install -r requirements-prod.txt
sudo -u twp /var/www/magazyn_app/venv/bin/python manage.py migrate
sudo -u twp /var/www/magazyn_app/venv/bin/python manage.py collectstatic --noinput
sudo systemctl start magazyn_app
```

## 💾 Backup
To archiwum może służyć jako backup kompletnego kodu aplikacji. 
Przechowuj kopie z różnych dat dla możliwości rollback.

## ⚠️ Ważne uwagi
1. **NIE zawiera** danych użytkowników ani bazy danych
2. **NIE zawiera** plików .env z hasłami
3. **Wymaga** konfiguracji .env na serwerze docelowym
4. **Wymaga** instalacji zależności Python z requirements-prod.txt

---
**Wygenerowano automatycznie:** 8 września 2025
