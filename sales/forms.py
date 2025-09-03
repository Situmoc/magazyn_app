# sales/forms.py
from django import forms
from django.forms import inlineformset_factory
from .models import Quote, QuoteItem

class QuoteForm(forms.ModelForm):
    class Meta:
        model = Quote
        fields = ['client_name', 'client_nip', 'client_address', 'client_email', 'client_phone', 'global_discount', 'transport_cost']
        widgets = {
            'client_name': forms.TextInput(attrs={'class': 'form-control'}),
            'client_nip': forms.TextInput(attrs={'class': 'form-control'}),
            'client_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'client_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'client_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'global_discount': forms.NumberInput(attrs={'class': 'form-control'}),
            'transport_cost': forms.NumberInput(attrs={'class': 'form-control'}),
        }

# Tworzymy "fabrykę" formsetów dla modelu QuoteItem
# Będzie ona generować formularze dla pozycji powiązanych z jedną Wyceną
QuoteItemFormSet = inlineformset_factory(
    Quote,          # Model nadrzędny
    QuoteItem,      # Model podrzędny
    fields=('variant', 'quantity', 'unit_price_net', 'vat_rate', 'discount'), # Pola do edycji
    extra=1,        # Ile pustych formularzy pokazać na start
    can_delete=True # Czy można usuwać pozycje
)