# maintenance/jobs.py
import os
import subprocess
from datetime import datetime, timedelta
import gzip
from django.conf import settings
from django.apps import apps

# Ścieżka do folderu z backupami z Twojej specyfikacji
# Katalog backupów z ustawień (konfigurowalny przez .env), domyślnie ./Backups w katalogu projektu
BACKUP_DIR = getattr(settings, 'BACKUPS_DIR', None) or (
    str(getattr(settings, 'BASE_DIR', '.')) + os.sep + 'Backups'
)
RETENTION_DAYS = getattr(settings, 'BACKUPS_RETENTION_DAYS', 30)
COMPRESS = getattr(settings, 'BACKUPS_COMPRESS', True)
HISTORY_RETENTION_DAYS = getattr(settings, 'HISTORY_RETENTION_DAYS', 365)
PG_DUMP_PATH = getattr(settings, 'PG_DUMP_PATH', 'pg_dump')

def backup_database():
    """
    Tworzy zrzut bazy danych PostgreSQL przy użyciu narzędzia pg_dump.
    """
    # Upewnij się, że folder na backupy istnieje
    os.makedirs(BACKUP_DIR, exist_ok=True)

    # Pobierz dane do połączenia z bazy z ustawień Django
    db_settings = settings.DATABASES['default']
    db_name = db_settings['NAME']
    db_user = db_settings['USER']
    db_password = db_settings['PASSWORD']
    db_host = db_settings['HOST']
    db_port = db_settings['PORT']

    # Stwórz nazwę pliku z datą i godziną
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_file = os.path.join(BACKUP_DIR, f"backup_{db_name}_{timestamp}.sql")

    # Zbuduj komendę pg_dump
    # WAŻNE: Narzędzie pg_dump musi być dostępne w systemowej ścieżce PATH.
    # Zazwyczaj jest, jeśli zainstalowałeś PostgreSQL ze standardowymi opcjami.
    command = [
        PG_DUMP_PATH,
        f"--dbname=postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}",
        "-f", backup_file,
        "--format=p", # Zwykły format SQL
        "--no-owner",
        "--no-privileges"
    ]
    
    try:
        print(f"Rozpoczynam backup bazy danych do pliku: {backup_file}")
        # Uruchom komendę w systemie
        subprocess.run(command, check=True, capture_output=True, text=True)
        # Kompresja opcjonalna
        if COMPRESS and os.path.exists(backup_file):
            gz_path = backup_file + '.gz'
            with open(backup_file, 'rb') as fin, gzip.open(gz_path, 'wb', compresslevel=6) as fout:
                fout.writelines(fin)
            os.remove(backup_file)
            backup_file = gz_path
        print(f"Backup bazy danych zakończony sukcesem: {backup_file}")
        return backup_file
    except subprocess.CalledProcessError as e:
        print(f"Błąd podczas tworzenia backupu: {e.stderr}")
        return None
    except FileNotFoundError:
        print("Błąd: Nie znaleziono komendy 'pg_dump'. Upewnij się, że PostgreSQL jest poprawnie zainstalowany i jego folder 'bin' jest w systemowej zmiennej PATH.")
        return None


def clean_audit_logs():
    """
    Usuwa wpisy historii klientów starsze niż HISTORY_RETENTION_DAYS.
    """
    print("Rozpoczynam czyszczenie starych logów audytu (klienci)...")
    cutoff = datetime.now() - timedelta(days=HISTORY_RETENTION_DAYS)
    try:
        client_model = apps.get_model('clients', 'Client')
        if hasattr(client_model, 'history'):
            historical_model = client_model.history.model
            deleted_count, _ = historical_model.objects.filter(history_date__lt=cutoff).delete()
            if deleted_count > 0:
                print(f"Usunięto {deleted_count} starych rekordów historii dla Klientów.")
    except Exception as e:
        print(f"Błąd podczas czyszczenia historii Klientów: {e}")
    print("Czyszczenie logów audytu zakończone.")

def clean_old_backups():
    """
    Usuwa pliki backupu starsze niż 30 dni.
    """
    print("Rozpoczynam czyszczenie starych backupów...")
    thirty_days_ago = datetime.now() - timedelta(days=RETENTION_DAYS)
    os.makedirs(BACKUP_DIR, exist_ok=True)
    try:
        for filename in os.listdir(BACKUP_DIR):
            filepath = os.path.join(BACKUP_DIR, filename)
            if os.path.isfile(filepath):
                file_mod_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                if file_mod_time < thirty_days_ago:
                    os.remove(filepath)
                    print(f"Usunięto stary backup: {filename}")
    except Exception as e:
        print(f"Błąd podczas czyszczenia starych backupów: {e}")
    print("Czyszczenie starych backupów zakończone.")