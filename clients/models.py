# clients/models.py
from django.db import models
from simple_history.models import HistoricalRecords

class Client(models.Model):
    name = models.CharField(max_length=255, verbose_name="Nazwa firmy")
    nip = models.CharField(max_length=20, unique=True, verbose_name="NIP")
    address = models.TextField(verbose_name="Adres")
    email = models.EmailField(verbose_name="E-mail kontaktowy")
    phone = models.CharField(max_length=50, verbose_name="Telefon")
    contact_person = models.CharField(max_length=255, blank=True, verbose_name="Osoba kontaktowa")
    history = HistoricalRecords()  # <-- Rejestracja historii

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Klient"
        verbose_name_plural = "Klienci"