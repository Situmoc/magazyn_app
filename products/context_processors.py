# products/context_processors.py
from django.conf import settings
from .models import Variant

def low_stock_alert(request):
    """
    Udostępnia listę produktów z niskim stanem magazynowym
    oraz ich liczbę do wszystkich szablonów.
    """
    low_stock_variants = Variant.objects.filter(
        stock__lt=settings.LOW_STOCK_THRESHOLD
    )
    return {
        'low_stock_count': low_stock_variants.count(),
        'low_stock_variants': low_stock_variants
    }