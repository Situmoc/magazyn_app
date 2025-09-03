# sales/urls.py
from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    path('quotes/', views.quote_list, name='quote_list'),
    path('quotes/<int:pk>/', views.quote_detail, name='quote_detail'),
    path('quotes/<int:pk>/convert/', views.convert_quote_to_order, name='convert_quote_to_order'),
    path('quotes/<int:pk>/pdf/', views.generate_quote_pdf, name='generate_quote_pdf'),
    path('client/<int:client_id>/quotes/new/', views.quote_create_for_client_view, name='quote_create_for_client'),
    path('client/<int:client_id>/quotes/', views.client_quotes_view, name='client_quotes'),
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    # API dla kreatora wyceny
    path('api/variants/search/', views.variant_search, name='variant_search'),
    path('api/variant/<str:pk>/pricing/', views.variant_pricing, name='variant_pricing'),
]