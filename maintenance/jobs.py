# maintenance/jobs.py
import os
import subprocess
from datetime import datetime, timedelta
from django.conf import settings
from django.apps import apps

# Ścieżka do folderu z backupami z Twojej specyfikacji
# Katalog backupów z ustawień (konfigurowalny przez .env), domyślnie ./Backups w katalogu projektu
BACKUP_DIR = getattr(settings, 'BACKUPS_DIR', None) or (
    str(getattr(settings, 'BASE_DIR', '.')) + os.sep + 'Backups'
)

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
        "pg_dump",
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
        print("Backup bazy danych zakończony sukcesem.")
    except subprocess.CalledProcessError as e:
        print(f"Błąd podczas tworzenia backupu: {e.stderr}")
    except FileNotFoundError:
        print("Błąd: Nie znaleziono komendy 'pg_dump'. Upewnij się, że PostgreSQL jest poprawnie zainstalowany i jego folder 'bin' jest w systemowej zmiennej PATH.")


def clean_audit_logs():
    """
    Usuwa wpisy historii starsze niż 12 miesięcy.
    """
    print("Rozpoczynam czyszczenie starych logów audytu...")
    twelve_months_ago = datetime.now() - timedelta(days=365)
    
    # Dynamicznie znajdujemy wszystkie modele historyczne
    for model in apps.get_models():
        if hasattr(model, 'history'):
            historical_model = model.history.model
            # Usuwamy rekordy starsze niż 12 miesięcy
            deleted_count, _ = historical_model.objects.filter(history_date__lt=twelve_months_ago).delete()
            if deleted_count > 0:
                print(f"Usunięto {deleted_count} starych rekordów dla modelu {model.__name__}.")
    print("Czyszczenie logów audytu zakończone.")

def clean_old_backups():
    """
    Usuwa pliki backupu starsze niż 30 dni.
    """
    print("Rozpoczynam czyszczenie starych backupów...")
    thirty_days_ago = datetime.now() - timedelta(days=30)
    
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