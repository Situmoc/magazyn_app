from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0011_add_client_fk_to_historicalquote'),
    ]

    operations = [
        migrations.AddField(
            model_name='quote',
            name='valid_until',
            field=models.DateField(null=True, blank=True, verbose_name='Ważne do'),
        ),
        migrations.RunSQL(
            sql=(
                "ALTER TABLE sales_historicalquote ADD COLUMN IF NOT EXISTS valid_until date;"
            ),
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
