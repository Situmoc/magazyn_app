# core/validators.py
from django.core.exceptions import ValidationError
import re


# NIP (PL) helpers
NIP_WEIGHTS = [6, 5, 7, 2, 3, 4, 5, 6, 7]


def normalize_nip(value: str) -> str:
    """Zwraca NIP bez spacji, myślników i prefiksu 'PL' (jeśli był)."""
    if not value:
        return ""
    v = value.strip().upper().replace(" ", "").replace("-", "")
    if v.startswith("PL"):
        v = v[2:]
    return v


def validate_nip_pl(value: str):
    """Waliduje polski NIP z checksumą. Akceptuje opcjonalny prefiks 'PL'."""
    v = normalize_nip(value)
    if not v.isdigit() or len(v) != 10:
        raise ValidationError("NIP musi zawierać 10 cyfr (opcjonalny prefiks PL jest dozwolony).")
    digits = list(map(int, v))
    checksum = sum(w * d for w, d in zip(NIP_WEIGHTS, digits[:9])) % 11
    if checksum == 10:
        # 10 jest traktowane jako niewłaściwy wynik (NIP niepoprawny)
        raise ValidationError("Nieprawidłowy NIP (błędna suma kontrolna).")
    if checksum != digits[9]:
        raise ValidationError("Nieprawidłowy NIP (błędna suma kontrolna).")
    return True

class SymbolValidator:
    def validate(self, password, user=None):
        if not re.findall(r'[\W_]', password): # \W to dowolny znak niebędący literą, cyfrą ani podkreśleniem. _ dodajemy osobno.
            raise ValidationError(
                "Hasło musi zawierać co najmniej jeden znak specjalny.",
                code='password_no_symbol',
            )

    def get_help_text(self):
        return "Twoje hasło musi zawierać co najmniej jeden znak specjalny."
    
class UppercaseLowerValidator:
    """
    Sprawdza, czy hasło zawiera zarówno małe, jak i duże litery.
    """
    def validate(self, password, user=None):
        if not re.findall('[a-z]', password):
            raise ValidationError(
                "Hasło musi zawierać co najmniej jedną małą literę.",
                code='password_no_lower',
            )
        if not re.findall('[A-Z]', password):
            raise ValidationError(
                "Hasło musi zawierać co najmniej jedną dużą literę.",
                code='password_no_upper',
            )

    def get_help_text(self):
        return "Twoje hasło musi zawierać zarówno małe, jak i duże litery."