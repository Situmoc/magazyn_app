"""Globalne dane firmy dostępne w szablonach.

Udostępnia: company_name, company_address, company_nip, company_contact

Wartości pobierane są z ustawień (mogą być ustawione przez .env),
z sensownymi domyślnymi fallbackami.
"""

from django.conf import settings


def company_details(request):
    # Wartości rozbite + fallbacki do starych zbiorczych pól
    street = getattr(settings, "COMPANY_STREET", "")
    postal = getattr(settings, "COMPANY_POSTAL_CODE", "")
    city = getattr(settings, "COMPANY_CITY", "")
    phone = getattr(settings, "COMPANY_PHONE", "")
    email = getattr(settings, "COMPANY_EMAIL", "")
    address_full = getattr(settings, "COMPANY_ADDRESS", "Adres ulicy 1, 00-000 Miasto")
    contact_full = getattr(settings, "COMPANY_CONTACT", "tel. 000 000 000, email@firma.pl")

    return {
        "company_name": getattr(settings, "COMPANY_NAME", "Twoja Firma Sp. z o.o."),
        "company_address": address_full,
        "company_nip": getattr(settings, "COMPANY_NIP", "0000000000"),
        "company_contact": contact_full,
        # Nowe rozbite pola
        "company_street": street,
        "company_postal_code": postal,
        "company_city": city,
        "company_phone": phone,
        "company_email": email,
    }
