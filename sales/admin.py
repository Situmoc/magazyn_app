from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from .models import Quote, QuoteItem

class QuoteItemInline(admin.TabularInline):
    model = QuoteItem
    extra = 1 # Pokaż jedno dodatkowe, puste pole na pozycję

@admin.register(Quote)
class QuoteAdmin(SimpleHistoryAdmin):
    list_display = ('id', 'client_name', 'created_at')
    inlines = [QuoteItemInline]

admin.site.register(QuoteItem, SimpleHistoryAdmin)
