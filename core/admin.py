from django.contrib import admin
from django.utils import timezone
from .models import EventLog, Invitation

@admin.register(EventLog)
class EventLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action', 'object_type', 'object_id', 'object_repr')
    list_filter = ('action', 'object_type', 'user')
    search_fields = ('object_repr', 'details')


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    list_display = (
        'code', 'created_by', 'created_at', 'expires_at', 'is_active', 'uses', 'max_uses', 'used_by', 'used_at'
    )
    list_filter = ('is_active',)
    search_fields = ('code', 'note')
    readonly_fields = ('uses', 'used_at')

    actions = ["deactivate_selected", "extend_7_days"]

    @admin.action(description="Dezaktywuj wybrane")
    def deactivate_selected(self, request, queryset):
        queryset.update(is_active=False)

    @admin.action(description="Przedłuż ważność o 7 dni")
    def extend_7_days(self, request, queryset):
        now = timezone.now()
        for inv in queryset:
            base = inv.expires_at or now
            inv.expires_at = base + timezone.timedelta(days=7)
            inv.save(update_fields=["expires_at"]) 
