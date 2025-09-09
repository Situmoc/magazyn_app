# sales/urls.py
from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    # API dla kreatora wyceny
    path('api/variants/search/', views.variant_search, name='variant_search'),
    path('api/variant/<str:pk>/pricing/', views.variant_pricing, name='variant_pricing'),
]