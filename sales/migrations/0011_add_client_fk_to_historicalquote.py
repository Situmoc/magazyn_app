from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0010_update_historical_quote_fields'),
        ('clients', '0001_initial'),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                # Dodaj brakującą kolumnę client_id do tabeli historii wycen
                "ALTER TABLE sales_historicalquote ADD COLUMN IF NOT EXISTS client_id integer;"
                # Opcjonalny indeks dla zapytań po kliencie
                "CREATE INDEX IF NOT EXISTS sales_historicalquote_client_id_idx ON sales_historicalquote (client_id);"
            ),
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
