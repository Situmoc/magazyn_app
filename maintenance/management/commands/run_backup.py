# maintenance/management/commands/run_backup.py
from django.core.management.base import BaseCommand
from maintenance.jobs import backup_database

class Command(BaseCommand):
    help = 'Ręcznie uruchamia zadanie backupu bazy danych'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Rozpoczynam ręczny backup...'))
        backup_database()
        self.stdout.write(self.style.SUCCESS('Backup zakończony.'))