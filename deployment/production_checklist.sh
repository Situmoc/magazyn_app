#!/bin/bash

# ================================================================
# Checklist produkcyjny dla TWP Magazyn App
# Sprawdź przed deploymentem na Ubuntu Server
# ================================================================

echo "🔍 TWP Magazyn App - Checklist produkcyjny"
echo "=========================================="

# Kolory
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

check_ok() {
    echo -e "${GREEN}✅ $1${NC}"
}

check_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

check_error() {
    echo -e "${RED}❌ $1${NC}"
}

ERRORS=0
WARNINGS=0

echo ""
echo "📋 PODSTAWOWE PLIKI"
echo "==================="

# Sprawdź .env.example
if [ -f ".env.example" ]; then
    check_ok ".env.example istnieje"
else
    check_error ".env.example nie istnieje!"
    ERRORS=$((ERRORS + 1))
fi

# Sprawdź requirements-prod.txt
if [ -f "requirements-prod.txt" ]; then
    check_ok "requirements-prod.txt istnieje"
    
    # Sprawdź kluczowe pakiety
    if grep -q "gunicorn" requirements-prod.txt; then
        check_ok "Gunicorn w requirements"
    else
        check_error "Brak Gunicorn w requirements!"
        ERRORS=$((ERRORS + 1))
    fi
    
    if grep -q "psycopg" requirements-prod.txt; then
        check_ok "PostgreSQL driver w requirements"
    else
        check_error "Brak psycopg w requirements!"
        ERRORS=$((ERRORS + 1))
    fi
    
    if grep -q "whitenoise" requirements-prod.txt; then
        check_ok "WhiteNoise w requirements"
    else
        check_warning "Brak WhiteNoise - pliki statyczne mogą nie działać"
        WARNINGS=$((WARNINGS + 1))
    fi
else
    check_error "requirements-prod.txt nie istnieje!"
    ERRORS=$((ERRORS + 1))
fi

# Sprawdź manage.py
if [ -f "manage.py" ]; then
    check_ok "manage.py istnieje"
else
    check_error "manage.py nie istnieje!"
    ERRORS=$((ERRORS + 1))
fi

echo ""
echo "🚀 PLIKI DEPLOYMENT"
echo "=================="

# Sprawdź katalog deployment
if [ -d "deployment" ]; then
    check_ok "Katalog deployment/ istnieje"
    
    # Sprawdź skrypty Ubuntu
    if [ -f "deployment/ubuntu_setup.sh" ]; then
        check_ok "ubuntu_setup.sh istnieje"
    else
        check_error "ubuntu_setup.sh nie istnieje!"
        ERRORS=$((ERRORS + 1))
    fi
    
    if [ -f "deployment/deploy_app.sh" ]; then
        check_ok "deploy_app.sh istnieje"
    else
        check_error "deploy_app.sh nie istnieje!"
        ERRORS=$((ERRORS + 1))
    fi
    
    if [ -f "deployment/README_Ubuntu_Deployment.md" ]; then
        check_ok "Dokumentacja deployment istnieje"
    else
        check_warning "Brak dokumentacji deployment"
        WARNINGS=$((WARNINGS + 1))
    fi
else
    check_error "Katalog deployment/ nie istnieje!"
    ERRORS=$((ERRORS + 1))
fi

echo ""
echo "⚙️  KONFIGURACJA DJANGO"
echo "======================"

# Sprawdź czy Django działa
if python manage.py check > /dev/null 2>&1; then
    check_ok "Django check: OK"
else
    check_error "Django check: FAILED"
    ERRORS=$((ERRORS + 1))
fi

# Sprawdź migracje
PENDING_MIGRATIONS=$(python manage.py showmigrations | grep "\[ \]" | wc -l)
if [ $PENDING_MIGRATIONS -eq 0 ]; then
    check_ok "Wszystkie migracje zastosowane"
else
    check_warning "$PENDING_MIGRATIONS niestosowanych migracji"
    WARNINGS=$((WARNINGS + 1))
fi

# Sprawdź ustawienia settings.py
if grep -q "ALLOWED_HOSTS.*yourdomain" core/settings.py; then
    check_warning "ALLOWED_HOSTS zawiera przykładową domenę - zmień przed deploymentem"
    WARNINGS=$((WARNINGS + 1))
else
    check_ok "ALLOWED_HOSTS skonfigurowane"
fi

if grep -q "SECRET_KEY.*dev-only" core/settings.py; then
    check_warning "SECRET_KEY zawiera wartość dev - zostanie nadpisany przez .env"
    WARNINGS=$((WARNINGS + 1))
else
    check_ok "SECRET_KEY skonfigurowany"
fi

echo ""
echo "🗄️  BAZA DANYCH"
echo "==============="

# Sprawdź konfigurację PostgreSQL
if grep -q "postgresql" core/settings.py; then
    check_ok "PostgreSQL skonfigurowany"
else
    check_error "Brak konfiguracji PostgreSQL!"
    ERRORS=$((ERRORS + 1))
fi

echo ""
echo "📁 PLIKI STATYCZNE"
echo "=================="

# Sprawdź konfigurację static files
if grep -q "whitenoise" core/settings.py; then
    check_ok "WhiteNoise skonfigurowany"
else
    check_warning "Brak WhiteNoise w settings"
    WARNINGS=$((WARNINGS + 1))
fi

# Test collectstatic
if python manage.py collectstatic --dry-run --noinput > /dev/null 2>&1; then
    check_ok "collectstatic: OK"
else
    check_error "collectstatic: FAILED"
    ERRORS=$((ERRORS + 1))
fi

echo ""
echo "🔒 BEZPIECZEŃSTWO"
echo "================"

# Sprawdź ustawienia bezpieczeństwa w settings.py
if grep -q "SECURE_SSL_REDIRECT" core/settings.py; then
    check_ok "SSL redirect skonfigurowany"
else
    check_warning "Brak SSL redirect"
    WARNINGS=$((WARNINGS + 1))
fi

if grep -q "SECURE_HSTS_SECONDS" core/settings.py; then
    check_ok "HSTS skonfigurowany"
else
    check_warning "Brak HSTS"
    WARNINGS=$((WARNINGS + 1))
fi

if grep -q "SESSION_COOKIE_SECURE" core/settings.py; then
    check_ok "Secure cookies skonfigurowane"
else
    check_warning "Brak secure cookies"
    WARNINGS=$((WARNINGS + 1))
fi

echo ""
echo "📊 APLIKACJE"
echo "============"

# Sprawdź kluczowe aplikacje
APPS=("products" "sales" "clients" "dashboard" "core")
for app in "${APPS[@]}"; do
    if [ -d "$app" ]; then
        check_ok "Aplikacja $app istnieje"
    else
        check_error "Aplikacja $app nie istnieje!"
        ERRORS=$((ERRORS + 1))
    fi
done

echo ""
echo "📝 PLIKI DODATKOWE"
echo "=================="

# Sprawdź README
if [ -f "README.md" ]; then
    check_ok "README.md istnieje"
else
    check_warning "Brak README.md"
    WARNINGS=$((WARNINGS + 1))
fi

# Sprawdź .gitignore
if [ -f ".gitignore" ]; then
    check_ok ".gitignore istnieje"
    
    if grep -q ".env" .gitignore; then
        check_ok ".env w .gitignore"
    else
        check_warning ".env nie jest w .gitignore - może wyciec na repo!"
        WARNINGS=$((WARNINGS + 1))
    fi
else
    check_warning "Brak .gitignore"
    WARNINGS=$((WARNINGS + 1))
fi

echo ""
echo "📦 PAKIETY PYTHON"
echo "=================="

# Sprawdź czy wszystkie pakiety są zainstalowane
if pip freeze | grep -q "Django=="; then
    DJANGO_VERSION=$(pip freeze | grep "Django==" | cut -d'=' -f3)
    check_ok "Django $DJANGO_VERSION zainstalowany"
else
    check_error "Django nie jest zainstalowany!"
    ERRORS=$((ERRORS + 1))
fi

echo ""
echo "🎯 PODSUMOWANIE"
echo "==============="

if [ $ERRORS -eq 0 ] && [ $WARNINGS -eq 0 ]; then
    echo -e "${GREEN}🎉 WSZYSTKO OK! Projekt gotowy do deployment na Ubuntu Server!${NC}"
    echo ""
    echo "Następne kroki:"
    echo "1. Skopiuj projekt na serwer Ubuntu"
    echo "2. Uruchom: sudo ./deployment/ubuntu_setup.sh"
    echo "3. Skonfiguruj .env z właściwymi danymi"
    echo "4. Uruchom: sudo ./deployment/deploy_app.sh"
    echo "5. Skonfiguruj SSL: sudo certbot --nginx"
elif [ $ERRORS -eq 0 ]; then
    echo -e "${YELLOW}⚠️  PROJEKT GOTOWY z $WARNINGS ostrzeżeniami${NC}"
    echo "Możesz deployować, ale sprawdź ostrzeżenia powyżej"
else
    echo -e "${RED}❌ PROJEKT NIE GOTOWY! $ERRORS błędów, $WARNINGS ostrzeżeń${NC}"
    echo "Napraw błędy przed deploymentem!"
    exit 1
fi

echo ""
echo "📖 Pełna dokumentacja: deployment/README_Ubuntu_Deployment.md"
