# products/forms.py
from django import forms
from .models import Variant, Product

class VariantForm(forms.ModelForm):
    class Meta:
        model = Variant
        # Wybieramy pola, które chcemy edytować.
        # Na razie pomijamy 'product' i 'variant_id', bo są kluczami.
        fields = [
            'name', 'sku', 'gtin_ean', 'stock',
            'total_cost_net', 'storage_cost',
            'sale_price_net', 'sale_price_gross',
            'percent_wholesale', 'percent_dropship'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Dodajemy klasy Bootstrapa do wszystkich pól formularza
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['product_id', 'name', 'manufacturer_code']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'