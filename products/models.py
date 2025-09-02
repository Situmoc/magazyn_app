# products/models.py
from django.db import models
from simple_history.models import HistoricalRecords # <-- Import

# Model reprezentujący ogólny produkt, który może mieć wiele wariantów.
# Np. Produkt "Krzesło biurowe", które ma warianty "Czarny", "Czerwony".
class Product(models.Model):
    product_id = models.CharField(max_length=100, unique=True, verbose_name="ID Produktu (z CSV)")
    name = models.CharField(max_length=255, verbose_name="Nazwa produktu")
    manufacturer_code = models.CharField(max_length=100, blank=True, null=True, verbose_name="Kod producenta")
    history = HistoricalRecords()  # <-- Rejestracja historii

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Produkt"
        verbose_name_plural = "Produkty"


# Model reprezentujący konkretny wariant produktu. To jest główny obiekt,
# którym będziemy handlować i którego stan magazynowy będziemy śledzić.
class Variant(models.Model):
    # Klucz główny z pliku CSV - unikalny identyfikator wariantu
    variant_id = models.CharField(max_length=100, primary_key=True, verbose_name="ID Wariantu (PK)")
    
    # Połączenie z produktem nadrzędnym. Jeden produkt może mieć wiele wariantów.
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants", verbose_name="Produkt")
    
    # Podstawowe identyfikatory
    name = models.CharField(max_length=255, verbose_name="Nazwa wariantu produktu")
    sku = models.CharField(max_length=100, unique=True, verbose_name="SKU")
    gtin_ean = models.CharField(max_length=50, blank=True, null=True, verbose_name="GTIN/EAN")

    # Pola stanów magazynowych
    stock = models.PositiveIntegerField(default=0, verbose_name="Stan magazynowy")
    
    # Pola kosztowe - używamy DecimalField dla precyzji finansowej
    total_cost_net = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Całkowity koszt netto")
    storage_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Koszt magazynowania")
    
    # Pola cen sprzedaży
    sale_price_net = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Sprzedaż netto PLN")
    sale_price_gross = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Sprzedaż brutto PLN")
    
    # Pola procentowe dla cenników
    percent_wholesale = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, verbose_name="% Wholesale")
    percent_dropship = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, verbose_name="% Dropship")

    # Ceny wynikowe dla kanałów sprzedaży
    wholesale_sale_net = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Sprzedaż Wholesale Netto")
    dropship_sale_net = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Sprzedaż Dropship Netto")
    wholesale_sale_gross = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Sprzedaż Wholesale Brutto")
    dropship_sale_gross = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Sprzedaż Dropship Brutto")
    profit_net = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="Zysk Netto")

    history = HistoricalRecords()  # <-- Rejestracja historii

    def __str__(self):
        return f"{self.product.name} - {self.name} ({self.sku})"

    class Meta:
        verbose_name = "Wariant"
        verbose_name_plural = "Warianty"