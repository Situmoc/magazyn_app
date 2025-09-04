from django.db import migrations


class Migration(migrations.Migration):

    # Zostawiamy zależność, ale nie wykonujemy żadnych operacji,
    # bo te kolumny zostały już dodane w 0010/0011/0012 (RunSQL/IF NOT EXISTS).
    dependencies = [
        ('clients', '0004_alter_client_nip_alter_historicalclient_nip'),
        ('sales', '0012_add_valid_until_to_quote'),
    ]

    operations = []
