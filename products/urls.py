# products/urls.py
from django.urls import path
from . import views

app_name = 'products'  # Dobra praktyka: przestrzeń nazw dla URLi

urlpatterns = [
    path('', views.variant_list_view, name='variant_list'),
    path('product/<int:pk>/row/', views.product_row_view, name='product_row'),
    path('product/<int:product_id>/variants/', views.product_variants_view, name='product_variants'),
    path('variant/<str:pk>/details/', views.variant_detail_view, name='variant_detail'),
    path('product/new/', views.product_create_view, name='product_create'),
    path('product/<int:pk>/update/', views.product_update_view, name='product_update'),
    path('product/<int:product_id>/variant/new/', views.variant_create_view, name='variant_create'),
    path('variant/<str:pk>/update/', views.variant_update_view, name='variant_update'),
    path('variant/<str:pk>/delete/', views.variant_delete_view, name='variant_delete'),
    path('inventory/', views.inventory_management_view, name='inventory_management'),
    path('import/', views.import_csv_view, name='import_csv'),
    # Inventory expand/collapse
    path('inventory/product/<int:product_id>/variants/', views.inventory_product_variants_view, name='inventory_product_variants'),
    path('inventory/product/<int:pk>/row/', views.inventory_product_row_view, name='inventory_product_row'),
    path('inventory/variant/<int:pk>/stock/', views.inventory_variant_stock_update_view, name='inventory_variant_stock_update'),
    path('inventory/product/<int:pk>/stock/', views.inventory_product_stock_update_view, name='inventory_product_stock_update'),
    # Low stock status (sidebar)
    path('inventory/low-stock-status/', views.low_stock_status_view, name='low_stock_status'),
]