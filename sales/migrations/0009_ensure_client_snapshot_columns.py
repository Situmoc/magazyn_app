from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0008_quote_extensions'),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_quote ADD COLUMN IF NOT EXISTS client_name varchar(255);"
                "ALTER TABLE sales_quote ADD COLUMN IF NOT EXISTS client_nip varchar(20);"
                "ALTER TABLE sales_quote ADD COLUMN IF NOT EXISTS client_address text;"
                "ALTER TABLE sales_quote ADD COLUMN IF NOT EXISTS client_email varchar(254);"
                "ALTER TABLE sales_quote ADD COLUMN IF NOT EXISTS client_phone varchar(50);"
            ),
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
