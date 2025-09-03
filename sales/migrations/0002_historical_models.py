"""
Add django-simple-history tables for sales models without clients dependencies.
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
import simple_history.models


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0001_initial'),
        ('products', '0002_variant_stock'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                "DROP TABLE IF EXISTS sales_historicalquoteitem CASCADE;"
                "DROP TABLE IF EXISTS sales_historicalorderitem CASCADE;"
                "DROP TABLE IF EXISTS sales_historicalorder CASCADE;"
                "DROP TABLE IF EXISTS sales_historicalquote CASCADE;"
            ),
            reverse_sql=migrations.RunSQL.noop,
        ),
        migrations.CreateModel(
            name='HistoricalQuote',
            fields=[
                ('id', models.BigIntegerField(auto_created=True, blank=True, db_index=True, verbose_name='ID')),
                ('client_name', models.CharField(blank=True, max_length=255, null=True, verbose_name='Klient - nazwa')),
                ('client_nip', models.CharField(blank=True, max_length=20, null=True, verbose_name='Klient - NIP')),
                ('client_address', models.TextField(blank=True, null=True, verbose_name='Klient - adres')),
                ('client_email', models.EmailField(blank=True, max_length=254, null=True, verbose_name='Klient - e-mail')),
                ('client_phone', models.CharField(blank=True, max_length=50, null=True, verbose_name='Klient - telefon')),
                ('created_at', models.DateTimeField(blank=True, editable=False, verbose_name='Data utworzenia')),
                ('updated_at', models.DateTimeField(blank=True, editable=False, verbose_name='Data modyfikacji')),
                ('global_discount', models.DecimalField(decimal_places=2, default=0.0, max_digits=5, verbose_name='Rabat globalny (%)')),
                ('transport_cost', models.DecimalField(decimal_places=2, default=0.0, max_digits=10, verbose_name='Koszt transportu')),
                ('history_id', models.AutoField(primary_key=True, serialize=False)),
                ('history_date', models.DateTimeField(db_index=True)),
                ('history_change_reason', models.CharField(max_length=100, null=True)),
                ('history_type', models.CharField(choices=[('+', 'Created'), ('~', 'Changed'), ('-', 'Deleted')], max_length=1)),
                ('history_user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'historical Wycena',
                'verbose_name_plural': 'historical Wyceny',
                'ordering': ('-history_date', '-history_id'),
                'get_latest_by': ('history_date', 'history_id'),
            },
            bases=(simple_history.models.HistoricalChanges, models.Model),
        ),
        migrations.CreateModel(
            name='HistoricalQuoteItem',
            fields=[
                ('id', models.BigIntegerField(auto_created=True, blank=True, db_index=True, verbose_name='ID')),
                ('quantity', models.PositiveIntegerField(default=1, verbose_name='Ilość')),
                ('unit_price_net', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Cena netto/szt.')),
                ('vat_rate', models.DecimalField(decimal_places=2, default=23.0, max_digits=5, verbose_name='Stawka VAT (%)')),
                ('discount', models.DecimalField(decimal_places=2, default=0.0, max_digits=5, verbose_name='Rabat (%)')),
                ('history_id', models.AutoField(primary_key=True, serialize=False)),
                ('history_date', models.DateTimeField(db_index=True)),
                ('history_change_reason', models.CharField(max_length=100, null=True)),
                ('history_type', models.CharField(choices=[('+', 'Created'), ('~', 'Changed'), ('-', 'Deleted')], max_length=1)),
                ('history_user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('quote', models.ForeignKey(blank=True, db_constraint=False, null=True, on_delete=django.db.models.deletion.DO_NOTHING, related_name='+', to='sales.quote', verbose_name='Wycena')),
                ('variant', models.ForeignKey(blank=True, db_constraint=False, null=True, on_delete=django.db.models.deletion.DO_NOTHING, related_name='+', to='products.variant', verbose_name='Wariant produktu')),
            ],
            options={
                'verbose_name': 'historical Pozycja wyceny',
                'verbose_name_plural': 'historical Pozycje wyceny',
                'ordering': ('-history_date', '-history_id'),
                'get_latest_by': ('history_date', 'history_id'),
            },
            bases=(simple_history.models.HistoricalChanges, models.Model),
        ),
        migrations.CreateModel(
            name='HistoricalOrder',
            fields=[
                ('id', models.BigIntegerField(auto_created=True, blank=True, db_index=True, verbose_name='ID')),
                ('client_name', models.CharField(blank=True, max_length=255, null=True, verbose_name='Klient - nazwa')),
                ('created_at', models.DateTimeField(blank=True, editable=False, verbose_name='Data utworzenia')),
                ('status', models.CharField(choices=[('draft', 'Szkic'), ('confirmed', 'Potwierdzone'), ('in_production', 'W Produkcji'), ('ready', 'Gotowe do wysyłki'), ('sent', 'Wysłane'), ('invoiced', 'Zafakturowane')], default='draft', max_length=20, verbose_name='Status')),
                ('order_date', models.DateField(verbose_name='Data zamówienia')),
                ('realization_date', models.DateField(blank=True, null=True, verbose_name='Termin realizacji')),
                ('notes', models.TextField(blank=True, verbose_name='Notatki')),
                ('history_id', models.AutoField(primary_key=True, serialize=False)),
                ('history_date', models.DateTimeField(db_index=True)),
                ('history_change_reason', models.CharField(max_length=100, null=True)),
                ('history_type', models.CharField(choices=[('+', 'Created'), ('~', 'Changed'), ('-', 'Deleted')], max_length=1)),
                ('history_user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('quote', models.ForeignKey(blank=True, db_constraint=False, null=True, on_delete=django.db.models.deletion.DO_NOTHING, related_name='+', to='sales.quote', verbose_name='Powiązana wycena')),
            ],
            options={
                'verbose_name': 'historical Zamówienie',
                'verbose_name_plural': 'historical Zamówienia',
                'ordering': ('-history_date', '-history_id'),
                'get_latest_by': ('history_date', 'history_id'),
            },
            bases=(simple_history.models.HistoricalChanges, models.Model),
        ),
        migrations.CreateModel(
            name='HistoricalOrderItem',
            fields=[
                ('id', models.BigIntegerField(auto_created=True, blank=True, db_index=True, verbose_name='ID')),
                ('quantity', models.PositiveIntegerField(default=1, verbose_name='Ilość')),
                ('unit_price_net', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Cena netto/szt.')),
                ('vat_rate', models.DecimalField(decimal_places=2, default=23.0, max_digits=5, verbose_name='Stawka VAT (%)')),
                ('history_id', models.AutoField(primary_key=True, serialize=False)),
                ('history_date', models.DateTimeField(db_index=True)),
                ('history_change_reason', models.CharField(max_length=100, null=True)),
                ('history_type', models.CharField(choices=[('+', 'Created'), ('~', 'Changed'), ('-', 'Deleted')], max_length=1)),
                ('history_user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to=settings.AUTH_USER_MODEL)),
                ('order', models.ForeignKey(blank=True, db_constraint=False, null=True, on_delete=django.db.models.deletion.DO_NOTHING, related_name='+', to='sales.order', verbose_name='Zamówienie')),
                ('variant', models.ForeignKey(blank=True, db_constraint=False, null=True, on_delete=django.db.models.deletion.DO_NOTHING, related_name='+', to='products.variant', verbose_name='Wariant produktu')),
            ],
            options={
                'verbose_name': 'historical Pozycja zamówienia',
                'verbose_name_plural': 'historical Pozycje zamówienia',
                'ordering': ('-history_date', '-history_id'),
                'get_latest_by': ('history_date', 'history_id'),
            },
            bases=(simple_history.models.HistoricalChanges, models.Model),
        ),
    ]
