from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0009_ensure_client_snapshot_columns'),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_historicalquote ADD COLUMN IF NOT EXISTS status varchar(16);"
                "ALTER TABLE sales_historicalquote ADD COLUMN IF NOT EXISTS price_list varchar(16);"
                "ALTER TABLE sales_historicalquote ADD COLUMN IF NOT EXISTS quote_date date;"
                "ALTER TABLE sales_historicalquote ADD COLUMN IF NOT EXISTS quote_seq integer DEFAULT 0;"
                "ALTER TABLE sales_historicalquote ADD COLUMN IF NOT EXISTS quote_number varchar(64);"
            ),
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
