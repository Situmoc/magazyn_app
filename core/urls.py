"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponseRedirect
from django.urls import reverse
from .auth_views import register_with_invite

def root_redirect(request):
    if not request.user.is_authenticated:
        from django.contrib.auth.views import redirect_to_login
        return redirect_to_login(request.get_full_path())
    return HttpResponseRedirect(reverse('dashboard:main'))

urlpatterns = [
    path('', root_redirect, name='root'),
    path('clients/', include('clients.urls', namespace='clients')),
    path('sales/', include('sales.urls', namespace='sales')),
    path('quotes/', include('sales.quotes_urls', namespace='quotes')),
    # Alias dla zamówień: czytelny /orders/ obok dotychczasowego /sales/orders/
    path('orders/', include('sales.orders_urls', namespace='orders')),
    path('admin/', admin.site.urls),
    path('products/', include('products.urls', namespace='products')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('accounts/register/', register_with_invite, name='register'),
    path('dashboard/', include('dashboard.urls', namespace='dashboard')),
]
