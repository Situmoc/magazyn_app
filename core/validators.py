# core/validators.py
from django.core.exceptions import ValidationError
import re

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