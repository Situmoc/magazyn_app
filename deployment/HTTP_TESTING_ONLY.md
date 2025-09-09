# ================================================================
# TYLKO DO TESTÓW - Konfiguracja HTTP (bez SSL)
# NIE UŻYWAJ W PRODUKCJI!
# ================================================================

# W pliku .env ustaw:
DEBUG=True  # Tylko do testów!
SECURE_SSL_REDIRECT=False
SECURE_HSTS_SECONDS=0

# Zakomentuj/usuń z .env:
# SECURE_PROXY_SSL_HEADER=HTTP_X_FORWARDED_PROTO,https

# UWAGI BEZPIECZEŃSTWA:
# 1. Używaj tylko w środowisku dev/test
# 2. NIE udostępniaj publicznie bez SSL
# 3. Zmień hasła po przejściu na HTTPS
# 4. Nie wprowadzaj prawdziwych danych klientów

# Kroki przejścia na HTTPS:
# 1. Skonfiguruj SSL w Plesk (Let's Encrypt)
# 2. Zmień w .env: SECURE_SSL_REDIRECT=True
# 3. Restart aplikacji: sudo systemctl restart magazyn_app
# 4. Test: https://yourdomain.com
