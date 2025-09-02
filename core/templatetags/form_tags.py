# Dodaj filtr do dynamicznego dodawania klas CSS do pól formularza
from django import template
register = template.Library()

@register.filter(name='add_class')
def add_class(field, css):
    return field.as_widget(attrs={**field.field.widget.attrs, 'class': css})
# core/templatetags/form_tags.py

from django import template

register = template.Library()

@register.filter(name='add_class')
def add_class(value, arg):
    """
    Dodaje klasę CSS do pola formularza.
    Użycie: {{ form.field|add_class:"twoja-klasa-css" }}
    """
    return value.as_widget(attrs={'class': arg})