from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0005_merge_20250903_1715'),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_order ADD COLUMN IF NOT EXISTS client_name varchar(255);"
            ),
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
