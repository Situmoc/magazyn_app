from django import forms
from .models import Client
from core.validators import validate_nip_pl, normalize_nip


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = [
            'name', 'nip', 'vat_eu', 'regon',
            'street', 'building_no', 'apartment_no', 'postal_code', 'city', 'country',
            'email', 'phone',
        ]
        widgets = {
            'name': forms.TextInput(),
            'nip': forms.TextInput(),
            'regon': forms.TextInput(),
            'street': forms.TextInput(),
            'building_no': forms.TextInput(),
            'apartment_no': forms.TextInput(),
            'postal_code': forms.TextInput(),
            'city': forms.TextInput(),
            'country': forms.TextInput(),
            'email': forms.EmailInput(),
            'phone': forms.TextInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Klasy Bootstrap i placeholdery
        for name, field in self.fields.items():
            w = field.widget
            if isinstance(w, (forms.TextInput, forms.EmailInput, forms.NumberInput)):
                css = w.attrs.get('class', '')
                w.attrs['class'] = (css + ' form-control').strip()
            elif isinstance(w, forms.CheckboxInput):
                css = w.attrs.get('class', '')
                w.attrs['class'] = (css + ' form-check-input').strip()

        placeholders = {
            'name': 'Nazwa firmy',
            'nip': 'np. 1234567890',
            'regon': 'opcjonalnie',
            'street': 'np. Mickiewicza',
            'building_no': 'np. 10A',
            'apartment_no': 'np. 7 (opcjonalnie)',
            'postal_code': 'np. 00-001',
            'city': 'np. Warszawa',
            'country': 'np. Polska',
            'email': 'np. biuro@firma.pl',
            'phone': 'np. +48123456789',
        }
        for k, v in placeholders.items():
            if k in self.fields:
                self.fields[k].widget.attrs.setdefault('placeholder', v)

        # Atrybut required dla kluczowych pól
        for f in ['name', 'nip', 'email', 'phone']:
            if f in self.fields:
                self.fields[f].widget.attrs['required'] = 'required'

    def clean_nip(self):
        nip = normalize_nip(self.cleaned_data.get('nip', ''))
        if not nip:
            raise forms.ValidationError('NIP jest wymagany.')
        try:
            validate_nip_pl(nip)
        except forms.ValidationError as e:
            raise
        except Exception:
            raise forms.ValidationError('NIP jest nieprawidłowy.')
        return nip

    def clean(self):
        cleaned = super().clean()
        # Minimalny zestaw wymaganych pól; adres może być niekompletny na etapie wstępnego dodawania.
        required = ['name', 'nip', 'email', 'phone']
        for f in required:
            if not cleaned.get(f):
                self.add_error(f, 'To pole jest wymagane.')
        return cleaned
