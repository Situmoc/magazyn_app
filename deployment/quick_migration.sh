#!/bin/bash

# ================================================================
# SZYBKIE POLECENIA MIGRACJI
# TWP Magazyn App → twp-app.aerialsilks.eu  
# ================================================================

echo "🚀 SZYBKA MIGRACJA - POLECENIA DO SKOPIOWANIA"
echo "=============================================="

echo ""
echo "📋 KROK 1: BACKUP NA STARYM SERWERZE (192.168.18.249)"
echo "======================================================"
cat << 'EOF'
# Zaloguj się na stary serwer Ubuntu
ssh user@192.168.18.249

# Przejdź do katalogu aplikacji
cd /var/www/magazyn_app  # lub gdzie masz aplikację

# Backup bazy danych
sudo -u postgres pg_dump twp_db > /tmp/twp_backup_$(date +%Y%m%d_%H%M%S).sql

# Backup aplikacji (bez .venv)
tar --exclude='venv' --exclude='__pycache__' --exclude='*.pyc' \
    -czf /tmp/twp_app_backup_$(date +%Y%m%d_%H%M%S).tar.gz .

# Backup dokumentów (jeśli istnieją)
tar -czf /tmp/twp_documents_backup_$(date +%Y%m%d_%H%M%S).tar.gz \
    Wyceny/ Faktury/ documents/ 2>/dev/null || echo "Brak katalogów dokumentów"

# Django dumpdata (dodatkowy backup)
source venv/bin/activate  # jeśli masz venv
python manage.py dumpdata > /tmp/twp_django_data_$(date +%Y%m%d_%H%M%S).json

# Sprawdź backupy
ls -la /tmp/twp_*backup* /tmp/twp_*data*
EOF

echo ""
echo "📋 KROK 2: PRZYGOTOWANIE PLESK"
echo "=============================="
echo "W panelu Plesk (twp-app.aerialsilks.eu):"
echo "1. Dashboard → Bazy danych → Dodaj PostgreSQL"
echo "   Nazwa: magazyn_app_prod"
echo "   Użytkownik: twp_user"
echo "   Hasło: [wygeneruj silne hasło]"
echo ""
echo "2. Pliki → Utwórz katalogi:"
echo "   - documents/wyceny"
echo "   - documents/faktury" 
echo "   - backups"
echo "   - logs"

echo ""
echo "📋 KROK 3: TRANSFER PLIKÓW"
echo "=========================="
echo "# Opcja A: SCP (jeśli masz dostęp SSH do nowego serwera)"
cat << 'EOF'
scp user@192.168.18.249:/tmp/twp_*backup* user@new-server:/tmp/
scp user@192.168.18.249:/tmp/twp_*data* user@new-server:/tmp/
EOF

echo ""
echo "# Opcja B: Download i Upload przez FTP/Plesk File Manager"
echo "1. Pobierz pliki z /tmp/ ze starego serwera"
echo "2. Upload do /tmp/ na nowym serwerze przez Plesk File Manager"

echo ""
echo "📋 KROK 4: DEPLOYMENT NA NOWYM SERWERZE"
echo "========================================"
cat << 'EOF'
# Zaloguj się na nowy serwer lub użyj SSH w Plesk
cd /var/www/vhosts/twp-app.aerialsilks.eu/httpdocs

# Wypakuj kod aplikacji
tar -xzf /tmp/twp_app_backup_*.tar.gz

# Skopiuj nowy .env (z repozytorium deployment/.env_new_domain)
cp deployment/.env_new_domain .env

# EDYTUJ .env - WSTAW HASŁO BAZY DANYCH Z PLESK!
nano .env
# Zmień: DB_PASSWORD=WSTAW_NOWE_HASŁO_Z_PLESK

# Setup Python environment
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements-prod.txt

# Przywróć bazę danych
psql -h localhost -U twp_user -d magazyn_app_prod < /tmp/twp_backup_*.sql
# Wpisz hasło bazy gdy zapyta

# Django setup
python manage.py check
python manage.py migrate  # Aktualizuje schema jeśli potrzeba
python manage.py collectstatic --noinput

# Test bazy danych
python manage.py shell -c "
from django.db import connection
cursor = connection.cursor()
cursor.execute('SELECT COUNT(*) FROM products_product')
print('Produkty w bazie:', cursor.fetchone()[0])
"
EOF

echo ""
echo "📋 KROK 5: KONFIGURACJA PLESK"
echo "============================="
echo "W panelu Plesk:"
echo "1. Hosting Settings → Sprawdź czy Python jest włączony"
echo "2. SSL/TLS Certificates → Włącz 'Redirect HTTP to HTTPS'"
echo "3. Jeśli dostępne: Python App → Ustaw passenger_wsgi.py"

echo ""
echo "📋 KROK 6: TESTOWANIE"
echo "===================="
cat << 'EOF'
# Test połączenia
curl -I https://twp-app.aerialsilks.eu

# Test admin panelu
curl -L https://twp-app.aerialsilks.eu/admin/login/

# Sprawdź w przeglądarce:
# https://twp-app.aerialsilks.eu
# https://twp-app.aerialsilks.eu/admin/
EOF

echo ""
echo "📋 MOŻLIWE PROBLEMY"
echo "=================="
echo "❌ Błąd 500: Sprawdź logi w Plesk → Logs"
echo "❌ Błąd bazy: Sprawdź hasło w .env i połączenie"
echo "❌ Static files: python manage.py collectstatic --clear"
echo "❌ Permissions: chmod -R 755 staticfiles/"

echo ""
echo "✅ SUCCESS: Aplikacja działa na https://twp-app.aerialsilks.eu"
echo "🗑️  CLEANUP: Usuń /tmp/twp_*backup* po potwierdzeniu"

echo ""
echo "📞 WSPARCIE:"
echo "- Wszystkie pliki migracji w deployment/"
echo "- Plan szczegółowy: deployment/migration_plan.sh"
echo "- Nowy .env: deployment/.env_new_domain"
