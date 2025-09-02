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
]