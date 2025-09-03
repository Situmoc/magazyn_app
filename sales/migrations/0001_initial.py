"""
Initial migration for sales app matching current models (without clients app dependency).
"""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('products', '0002_variant_stock'),
    ]

    operations = [
        migrations.CreateModel(
            name='Quote',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('client_name', models.CharField(blank=True, max_length=255, null=True, verbose_name='Klient - nazwa')),
                ('client_nip', models.CharField(blank=True, max_length=20, null=True, verbose_name='Klient - NIP')),
                ('client_address', models.TextField(blank=True, null=True, verbose_name='Klient - adres')),
                ('client_email', models.EmailField(blank=True, max_length=254, null=True, verbose_name='Klient - e-mail')),
                ('client_phone', models.CharField(blank=True, max_length=50, null=True, verbose_name='Klient - telefon')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Data utworzenia')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Data modyfikacji')),
                ('global_discount', models.DecimalField(decimal_places=2, default=0.0, max_digits=5, verbose_name='Rabat globalny (%)')),
                ('transport_cost', models.DecimalField(decimal_places=2, default=0.0, max_digits=10, verbose_name='Koszt transportu')),
            ],
            options={
                'verbose_name': 'Wycena',
                'verbose_name_plural': 'Wyceny',
            },
        ),
        migrations.CreateModel(
            name='Order',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('client_name', models.CharField(blank=True, max_length=255, null=True, verbose_name='Klient - nazwa')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Data utworzenia')),
                ('status', models.CharField(choices=[('draft', 'Szkic'), ('confirmed', 'Potwierdzone'), ('in_production', 'W Produkcji'), ('ready', 'Gotowe do wysyłki'), ('sent', 'Wysłane'), ('invoiced', 'Zafakturowane')], default='draft', max_length=20, verbose_name='Status')),
                ('order_date', models.DateField(verbose_name='Data zamówienia')),
                ('realization_date', models.DateField(blank=True, null=True, verbose_name='Termin realizacji')),
                ('notes', models.TextField(blank=True, verbose_name='Notatki')),
                ('quote', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='sales.quote', verbose_name='Powiązana wycena')),
            ],
            options={
                'verbose_name': 'Zamówienie',
                'verbose_name_plural': 'Zamówienia',
            },
        ),
        migrations.CreateModel(
            name='QuoteItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quantity', models.PositiveIntegerField(default=1, verbose_name='Ilość')),
                ('unit_price_net', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Cena netto/szt.')),
                ('vat_rate', models.DecimalField(decimal_places=2, default=23.0, max_digits=5, verbose_name='Stawka VAT (%)')),
                ('discount', models.DecimalField(decimal_places=2, default=0.0, max_digits=5, verbose_name='Rabat (%)')),
                ('quote', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='sales.quote', verbose_name='Wycena')),
                ('variant', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='products.variant', verbose_name='Wariant produktu')),
            ],
            options={
                'verbose_name': 'Pozycja wyceny',
                'verbose_name_plural': 'Pozycje wyceny',
            },
        ),
        migrations.CreateModel(
            name='OrderItem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quantity', models.PositiveIntegerField(default=1, verbose_name='Ilość')),
                ('unit_price_net', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Cena netto/szt.')),
                ('vat_rate', models.DecimalField(decimal_places=2, default=23.0, max_digits=5, verbose_name='Stawka VAT (%)')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='sales.order', verbose_name='Zamówienie')),
                ('variant', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='products.variant', verbose_name='Wariant produktu')),
            ],
            options={
                'verbose_name': 'Pozycja zamówienia',
                'verbose_name_plural': 'Pozycje zamówienia',
            },
        ),
    ]
