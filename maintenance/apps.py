# maintenance/apps.py
from django.apps import AppConfig

class MaintenanceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'maintenance'

    def ready(self):
        # Uruchamiamy scheduler tylko raz i tylko jeśli włączony w ustawieniach
        import os
        from django.conf import settings
        # Start harmonogramu tylko raz przy autoreloaderze (RUN_MAIN == 'true')
        # i tylko jeśli włączony w ustawieniach
        if getattr(settings, 'START_SCHEDULER', True):
            if os.environ.get('RUN_MAIN') == 'true':
                from . import scheduler
                try:
                    scheduler.start()
                except Exception as e:
                    # Nie blokuj startu aplikacji w dev przy problemach z schedulerem
                    print(f"Nie udało się uruchomić harmonogramu: {e}")