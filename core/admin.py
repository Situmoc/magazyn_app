from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html
from django import forms
from django.urls import reverse
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.admin.helpers import ActionForm
from .models import EventLog, Invitation

@admin.register(EventLog)
class EventLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action', 'object_type', 'object_id', 'object_repr')
    list_filter = ('action', 'object_type', 'user')
    search_fields = ('object_repr', 'details')


class InvitationActionForm(ActionForm):
    recipient = forms.EmailField(required=False, label="Adres e‑mail odbiorcy")


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    class InvitationAdminForm(forms.ModelForm):
        class Meta:
            model = Invitation
            fields = '__all__'

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # Pole opcjonalne – jeśli puste, zostanie wygenerowane automatycznie w save()
            self.fields['code'].required = False
            self.fields['code'].widget.attrs.setdefault('placeholder', 'pozostaw puste – wygeneruje się samo')

    list_display = (
        'code', 'invite_link', 'created_by', 'created_at', 'expires_at', 'is_active', 'uses', 'max_uses', 'used_by', 'used_at'
    )
    list_filter = ('is_active',)
    search_fields = ('code', 'note')
    readonly_fields = ('uses', 'used_at')

    actions = ["deactivate_selected", "extend_7_days", "send_invite_email"]
    action_form = InvitationActionForm
    form = InvitationAdminForm

    def invite_link(self, obj: Invitation):
        base = getattr(settings, 'SITE_URL', '') or ''
        path = reverse('register') + f"?token={obj.code}"
        url = f"{base.rstrip('/')}{path}"
        return format_html('<a href="{}" target="_blank">{}</a>', url, url)
    invite_link.short_description = "Link"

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

    @admin.action(description="Wyślij link na e‑mail…")
    def send_invite_email(self, request, queryset):
        recipient = request.POST.get('recipient')
        if not recipient:
            self.message_user(request, "Podaj adres e‑mail w polu nad listą akcji.", level=messages.WARNING)
            return
        sent = 0
        errors = 0
        for inv in queryset:
            base = getattr(settings, 'SITE_URL', '') or ''
            path = reverse('register') + f"?token={inv.code}"
            url = f"{base.rstrip('/')}{path}"
            subject = "Zaproszenie do założenia konta"
            body = (
                "Dzień dobry,\n\n"
                "Otrzymujesz zaproszenie do założenia konta. Skorzystaj z poniższego linku:\n"
                f"{url}\n\n"
                "Jeśli nie oczekiwałeś/aś tej wiadomości, zignoruj ją."
            )
            try:
                send_mail(subject, body, getattr(settings, 'DEFAULT_FROM_EMAIL', None), [recipient], fail_silently=False)
                sent += 1
            except Exception:
                errors += 1
        if sent:
            self.message_user(request, f"Wysłano {sent} wiadomości na {recipient}.", level=messages.SUCCESS)
        if errors:
            self.message_user(request, f"Nie udało się wysłać {errors} wiadomości. Sprawdź konfigurację e‑mail.", level=messages.ERROR)

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        now = timezone.now()
        initial.setdefault('expires_at', now + timezone.timedelta(days=7))
        initial.setdefault('max_uses', 1)
        initial.setdefault('code', Invitation.generate_code())
        return initial

    def get_readonly_fields(self, request, obj=None):
        ro = list(super().get_readonly_fields(request, obj))
        if obj:  # przy edycji nie zmieniamy kodu
            ro.append('code')
        return ro
