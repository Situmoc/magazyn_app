# sales/admin.py
from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from .models import Quote, QuoteItem, Order, OrderItem

class QuoteItemInline(admin.TabularInline):
    model = QuoteItem
    extra = 1 # Pokaż jedno dodatkowe, puste pole na pozycję

@admin.register(Quote)
class QuoteAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'client_name', 'created_at')
    inlines = [QuoteItemInline]

admin.site.register(QuoteItem, SimpleHistoryAdmin)

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0

@admin.register(Order)
class OrderAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'client_name', 'status', 'created_at', 'order_date')
    list_filter = ('status',) # Dodajemy filtr po statusie
    inlines = [OrderItemInline]

admin.site.register(OrderItem, SimpleHistoryAdmin)
