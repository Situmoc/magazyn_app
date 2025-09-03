# clients/models.py
from django.db import models
from django.core.validators import validate_email
from core.validators import validate_nip_pl, normalize_nip
from simple_history.models import HistoricalRecords


class Client(models.Model):
    # Identyfikacja firmy
    name = models.CharField(max_length=255, verbose_name="Pełna nazwa firmy")
    nip = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        verbose_name="NIP (PL)",
        validators=[validate_nip_pl],
    )
    vat_eu = models.BooleanField(default=False, verbose_name="Płatnik VAT UE")
    regon = models.CharField(max_length=14, blank=True, null=True, verbose_name="REGON")

    # Adres fakturowy (rozbity)
    street = models.CharField(max_length=255, blank=True, null=True, verbose_name="Ulica / Aleja")
    building_no = models.CharField(max_length=20, blank=True, null=True, verbose_name="Nr budynku")
    apartment_no = models.CharField(max_length=20, blank=True, null=True, verbose_name="Nr lokalu")
    postal_code = models.CharField(max_length=12, blank=True, null=True, verbose_name="Kod pocztowy")
    city = models.CharField(max_length=100, blank=True, null=True, verbose_name="Miasto")
    country = models.CharField(max_length=100, default="Polska", verbose_name="Kraj")

    # Kontakt
    email = models.EmailField(verbose_name="E-mail kontaktowy")
    phone = models.CharField(max_length=50, verbose_name="Telefon")

    # Historia zmian
    history = HistoricalRecords()

    def __str__(self):
        return f"{self.name} (NIP: {self.nip})"

    def clean(self):
        # Normalizacja podstawowa NIP / email / phone / postal_code
        if self.nip:
            # Zachowujemy zapis bez prefiksu PL, 10 cyfr
            self.nip = normalize_nip(self.nip)
        if self.postal_code:
            self.postal_code = self.postal_code.strip()
        if self.email:
            self.email = self.email.strip().lower()
        if self.phone:
            self.phone = self.phone.strip()

    class Meta:
        verbose_name = "Klient"
        verbose_name_plural = "Klienci"
        indexes = [
            models.Index(fields=["name"], name="client_name_idx"),
            models.Index(fields=["nip"], name="client_nip_idx"),
            models.Index(fields=["email"], name="client_email_idx"),
        ]