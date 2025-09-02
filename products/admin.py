# products/admin.py
from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from .models import Product, Variant

admin.site.register(Product, SimpleHistoryAdmin)
admin.site.register(Variant, SimpleHistoryAdmin)