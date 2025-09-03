from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0006_add_client_name_order_if_missing'),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE IF EXISTS sales_quote DROP CONSTRAINT IF EXISTS sales_quote_client_id_a5570875_fk_clients_client_id;"
                "ALTER TABLE IF EXISTS sales_quote DROP COLUMN IF EXISTS client_id;"
            ),
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
