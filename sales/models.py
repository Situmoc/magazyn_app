# sales/models.py
from django.db import models
from django.db.models import Max
from products.models import Variant
from decimal import Decimal
from simple_history.models import HistoricalRecords
from clients.models import Client

class Quote(models.Model):
    # Klient przeniesiony z oddzielnej aplikacji do pól tekstowych
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, related_name='quotes', verbose_name="Klient")
    client_name = models.CharField(max_length=255, blank=True, null=True, verbose_name="Klient - nazwa")
    client_nip = models.CharField(max_length=20, blank=True, null=True, verbose_name="Klient - NIP")
    client_address = models.TextField(blank=True, null=True, verbose_name="Klient - adres")
    client_email = models.EmailField(blank=True, null=True, verbose_name="Klient - e-mail")
    client_phone = models.CharField(max_length=50, blank=True, null=True, verbose_name="Klient - telefon")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Data utworzenia")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Data modyfikacji")
    global_discount = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, verbose_name="Rabat globalny (%)")
    transport_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Koszt transportu")
    # Dodatkowe atrybuty wyceny
    STATUS_CHOICES = [
        ('sent', 'Wysłana'),
        ('accepted', 'Zaakceptowana'),
        ('rejected', 'Odrzucona'),
        ('expired', 'Przeterminowana'),
    ]
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='sent', verbose_name="Status wyceny")
    PRICE_LIST_CHOICES = [
        ('netto', 'Netto'),
        ('wholesale', 'Wholesale'),
        ('dropship', 'Dropship'),
    ]
    price_list = models.CharField(max_length=16, choices=PRICE_LIST_CHOICES, default='netto', verbose_name="Cennik")
    quote_date = models.DateField(auto_now_add=True, verbose_name="Data wyceny")
    valid_until = models.DateField(null=True, blank=True, verbose_name="Ważne do")
    quote_seq = models.PositiveIntegerField(default=0, verbose_name="Kolejny numer dla klienta")
    quote_number = models.CharField(max_length=64, blank=True, null=True, db_index=True, verbose_name="Numer wyceny")
    history = HistoricalRecords()  # <-- Rejestracja historii

    def __str__(self):
        return f"Wycena #{self.pk} dla {self.client_name or '—'}"

    class Meta:
        verbose_name = "Wycena"
        verbose_name_plural = "Wyceny"
        indexes = [
            models.Index(fields=["quote_number"], name="quote_number_idx"),
            models.Index(fields=["client"], name="quote_client_idx"),
        ]

    def save(self, *args, **kwargs):
        # Przy tworzeniu ustaw numerację per klient i numer wyceny
        is_create = self.pk is None
        # Zapewnij datę
        if not self.quote_date:
            from datetime import date
            self.quote_date = date.today()
        # Domyślna ważność: 14 dni od daty wyceny (jeśli nie ustawiono)
        if not self.valid_until:
            from datetime import date, timedelta
            base_date = self.quote_date or date.today()
            try:
                self.valid_until = base_date + timedelta(days=14)
            except Exception:
                pass
        if is_create and self.client_id:
            last_seq = Quote.objects.filter(client_id=self.client_id).aggregate(Max('quote_seq')).get('quote_seq__max') or 0
            self.quote_seq = last_seq + 1
            self.quote_number = f"{self.client_id}/{self.quote_seq}/{self.quote_date.strftime('%d-%m-%Y')}"
        super().save(*args, **kwargs)

class QuoteItem(models.Model):
    quote = models.ForeignKey(Quote, related_name='items', on_delete=models.CASCADE, verbose_name="Wycena")
    variant = models.ForeignKey(Variant, on_delete=models.PROTECT, verbose_name="Wariant produktu")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Ilość")
    # "Zamrażamy" cenę w momencie tworzenia wyceny
    unit_price_net = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Cena netto/szt.")
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=23.00, verbose_name="Stawka VAT (%)")
    # Rabat per pozycja
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, verbose_name="Rabat (%)")
    history = HistoricalRecords()  # <-- Rejestracja historii

    def __str__(self):
        return f"{self.variant.name} ({self.quantity} szt.)"
    
    def clean(self):
        # Blokujemy dodanie pozycji, jeśli stan wariantu to 0
        from django.core.exceptions import ValidationError
        if self.variant and (self.variant.stock is not None) and self.variant.stock <= 0:
            raise ValidationError({
                'variant': "Brak stanu magazynowego dla wybranego wariantu."
            })
    
    @property
    def line_total_net(self):
        """Oblicza wartość netto dla tej pozycji (ilość * cena)."""
        return self.quantity * self.unit_price_net

    class Meta:
        verbose_name = "Pozycja wyceny"
        verbose_name_plural = "Pozycje wyceny"

class Order(models.Model):
    # Definicja możliwych statusów zamówienia
    STATUS_CHOICES = [
        ('draft', 'Szkic'),
        ('confirmed', 'Potwierdzone'),
        ('in_production', 'W Produkcji'),
        ('ready', 'Gotowe do wysyłki'),
        ('sent', 'Wysłane'),
        ('invoiced', 'Zafakturowane'),
    ]

    # Klient przeniesiony do pól tekstowych w zamówieniu
    client_name = models.CharField(max_length=255, blank=True, null=True, verbose_name="Klient - nazwa")
    # Możemy powiązać zamówienie z wyceną, z której powstało
    quote = models.OneToOneField(Quote, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Powiązana wycena")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Data utworzenia")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', verbose_name="Status")
    
    # Dodatkowe pola ze specyfikacji
    order_date = models.DateField(verbose_name="Data zamówienia")
    realization_date = models.DateField(null=True, blank=True, verbose_name="Termin realizacji")
    notes = models.TextField(blank=True, verbose_name="Notatki")
    history = HistoricalRecords()  # <-- Rejestracja historii

    def __str__(self):
        return f"Zamówienie #{self.pk} dla {self.client_name or '—'}"

    class Meta:
        verbose_name = "Zamówienie"
        verbose_name_plural = "Zamówienia"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE, verbose_name="Zamówienie")
    variant = models.ForeignKey(Variant, on_delete=models.PROTECT, verbose_name="Wariant produktu")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Ilość")
    unit_price_net = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Cena netto/szt.")
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=23.00, verbose_name="Stawka VAT (%)")
    history = HistoricalRecords()  # <-- Rejestracja historii

    def __str__(self):
        return f"{self.variant.name} ({self.quantity} szt.)"

    class Meta:
        verbose_name = "Pozycja zamówienia"
        verbose_name_plural = "Pozycje zamówienia"