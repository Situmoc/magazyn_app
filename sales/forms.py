from django import forms
from django.forms import inlineformset_factory
from decimal import Decimal, InvalidOperation
from .models import Quote, QuoteItem
from clients.models import Client


class QuoteForm(forms.ModelForm):
    client = forms.ModelChoiceField(
        queryset=Client.objects.all().order_by('name'),
        required=False,
        label='Klient (istniejący)',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Quote
        fields = [
            'client', 'client_name', 'client_nip', 'client_address', 'client_email', 'client_phone',
            'price_list', 'global_discount', 'transport_cost', 'valid_until'
        ]
        widgets = {
            'client_name': forms.TextInput(attrs={'class': 'form-control'}),
            'client_nip': forms.TextInput(attrs={'class': 'form-control'}),
            'client_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'client_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'client_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'price_list': forms.Select(attrs={'class': 'form-select'}),
            'global_discount': forms.NumberInput(attrs={'class': 'form-control'}),
            'transport_cost': forms.NumberInput(attrs={'class': 'form-control'}),
            'valid_until': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Pola liczbowe niech będą opcjonalne w formularzu, z domyślnymi wartościami
        self.fields['global_discount'].required = False
        self.fields['transport_cost'].required = False
        self.fields['valid_until'].required = False
        self.fields['global_discount'].initial = self.fields['global_discount'].initial or 0
        self.fields['transport_cost'].initial = self.fields['transport_cost'].initial or 0
        # Domyślny cennik
        self.fields['price_list'].initial = self.fields['price_list'].initial or 'netto'
        # Domyślna ważność: 14 dni od daty wyceny (dla nowej instancji lub gdy brak)
        try:
            from datetime import date, timedelta
            if not self.instance or not getattr(self.instance, 'pk', None):
                base_date = date.today()
            else:
                base_date = getattr(self.instance, 'quote_date', None) or date.today()
            if not self.instance or not getattr(self.instance, 'valid_until', None):
                self.fields['valid_until'].initial = base_date + timedelta(days=14)
        except Exception:
            pass

    def clean(self):
        cleaned = super().clean()
        # Normalizacja liczb z przecinkiem – użytkownicy PL często wpisują 0,0
        for name in ('global_discount', 'transport_cost'):
            raw = self.data.get(name)
            if raw is None or raw == '':
                # Jeśli pole puste w POST, ustaw domyślnie 0 zamiast pozostawiać None
                cleaned[name] = Decimal('0')
                continue
            try:
                val = Decimal(str(raw).replace(' ', '').replace(',', '.'))
                cleaned[name] = val
            except (InvalidOperation, ValueError):
                # Zgłoś błąd przy danym polu
                self.add_error(name, 'Wprowadź liczbę (użyj kropki jako separatora dziesiętnego).')
        return cleaned


class QuoteItemForm(forms.ModelForm):
    class Meta:
        model = QuoteItem
        fields = ('variant', 'quantity', 'unit_price_net', 'vat_rate', 'discount')

    def clean(self):
        cleaned = super().clean()
        variant = cleaned.get('variant')
        # Jeśli wariant nie wybrany, pozwól formularzowi być pustym (extra form) – formset to zignoruje
        if not variant:
            # Wyczyść pola numeryczne, aby Django uznało formularz za pusty
            for k in ('quantity', 'unit_price_net', 'vat_rate', 'discount'):
                cleaned[k] = None
            return cleaned
        # Dla wybranych wariantów – zapewnij domyślne wartości, jeżeli brak
        if cleaned.get('quantity') in (None, ''):
            cleaned['quantity'] = 1
        if cleaned.get('vat_rate') in (None, ''):
            cleaned['vat_rate'] = 23.00
        if cleaned.get('discount') in (None, ''):
            cleaned['discount'] = 0.00
        # Jeżeli cena jednostkowa pusta – ustaw z wariantu wg wybranego cennika (POST: price_list)
        upn = cleaned.get('unit_price_net')
        if upn in (None, ''):
            price_list = (self.data.get('price_list') or 'netto').lower()
            # Bezpieczne odczyty cen z wariantu
            if price_list == 'wholesale':
                default_price = getattr(variant, 'wholesale_sale_net', None)
            elif price_list == 'dropship':
                default_price = getattr(variant, 'dropship_sale_net', None)
            else:
                default_price = getattr(variant, 'sale_price_net', None)
            if default_price is None:
                # Ostateczny fallback
                default_price = getattr(variant, 'total_cost_net', 0) or 0
            cleaned['unit_price_net'] = default_price
        return cleaned


# Tworzymy "fabrykę" formsetów dla modelu QuoteItem
# Będzie ona generować formularze dla pozycji powiązanych z jedną Wyceną
QuoteItemFormSet = inlineformset_factory(
    Quote,          # Model nadrzędny
    QuoteItem,      # Model podrzędny
    form=QuoteItemForm,
    fields=('variant', 'quantity', 'unit_price_net', 'vat_rate', 'discount'),  # Pola do edycji
    extra=1,        # Ile pustych formularzy pokazać na start
    can_delete=True # Czy można usuwać pozycje
)