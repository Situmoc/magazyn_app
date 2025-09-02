# maintenance/scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
from django_apscheduler.jobstores import DjangoJobStore
from .jobs import backup_database, clean_audit_logs, clean_old_backups

def start():
    scheduler = BackgroundScheduler()
    scheduler.add_jobstore(DjangoJobStore(), "default")
    
    # Uruchom backup codziennie o 01:00 w nocy
    scheduler.add_job(
        backup_database,
        trigger='cron',
        hour='1',
        minute='0',
        id='backup_database_job',  # Unikalne ID zadania
        replace_existing=True,
    )

    # Uruchom czyszczenie audytu raz w miesiącu, pierwszego dnia o 02:00
    scheduler.add_job(
        clean_audit_logs,
        trigger='cron',
        day='1',
        hour='2',
        minute='0',
        id='clean_audit_logs_job',
        replace_existing=True,
    )

    # Uruchom czyszczenie starych backupów codziennie o 03:00
    scheduler.add_job(
        clean_old_backups,
        trigger='cron',
        hour='3',
        minute='0',
        id='clean_old_backups_job',
        replace_existing=True,
    )
    
    scheduler.start()
    print("Harmonogram zadań został uruchomiony.")