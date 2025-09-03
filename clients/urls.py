# clients/urls.py
from django.urls import path
from . import views

app_name = 'clients'

urlpatterns = [
	path('', views.client_list, name='list'),
	path('new/', views.client_create, name='create'),
	path('<int:pk>/edit/', views.client_update, name='update'),
	path('<int:pk>/delete/', views.client_delete, name='delete'),
	path('autocomplete/', views.client_autocomplete, name='autocomplete'),
	path('export.csv', views.client_export_csv, name='export_csv'),
]