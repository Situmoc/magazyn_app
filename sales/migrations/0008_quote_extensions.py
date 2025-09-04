from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0007_drop_legacy_client_fk_on_quote'),
    ]

    operations = [
        migrations.AddField(
            model_name='quote',
            name='client',
            field=models.ForeignKey(blank=True, null=True, on_delete=models.SET_NULL, related_name='quotes', to='clients.client', verbose_name='Klient'),
        ),
        migrations.AddField(
            model_name='quote',
            name='quote_date',
            field=models.DateField(auto_now_add=True, verbose_name='Data wyceny'),
        ),
        migrations.AddField(
            model_name='quote',
            name='quote_number',
            field=models.CharField(blank=True, db_index=True, max_length=64, null=True, verbose_name='Numer wyceny'),
        ),
        migrations.AddField(
            model_name='quote',
            name='quote_seq',
            field=models.PositiveIntegerField(default=0, verbose_name='Kolejny numer dla klienta'),
        ),
        migrations.AddField(
            model_name='quote',
            name='status',
            field=models.CharField(choices=[('sent', 'Wysłana'), ('accepted', 'Zaakceptowana'), ('rejected', 'Odrzucona'), ('expired', 'Przeterminowana')], default='sent', max_length=16, verbose_name='Status wyceny'),
        ),
        migrations.AddField(
            model_name='quote',
            name='price_list',
            field=models.CharField(choices=[('netto', 'Netto'), ('wholesale', 'Wholesale'), ('dropship', 'Dropship')], default='netto', max_length=16, verbose_name='Cennik'),
        ),
        migrations.AddIndex(
            model_name='quote',
            index=models.Index(fields=['quote_number'], name='quote_number_idx'),
        ),
        migrations.AddIndex(
            model_name='quote',
            index=models.Index(fields=['client'], name='quote_client_idx'),
        ),
    ]
