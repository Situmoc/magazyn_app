# sales/quotes_urls.py
from django.urls import path
from . import views

app_name = 'quotes'

urlpatterns = [
    path('', views.quote_list, name='quote_list'),
    path('new/', views.quote_create, name='quote_create'),
    path('<int:pk>/', views.quote_detail, name='quote_detail'),
    path('<int:pk>/pdf/', views.generate_quote_pdf, name='generate_quote_pdf'),
]
