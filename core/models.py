from django.db import models
from django.contrib.auth import get_user_model
import secrets
from django.utils import timezone

class EventLog(models.Model):
    ACTION_CHOICES = [
        ('create', 'Utworzenie'),
        ('delete', 'Usunięcie'),
        ('update', 'Edycja'),
        ('stock_change', 'Zmiana stanu magazynowego'),
        ('other', 'Inne'),
    ]
    timestamp = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(get_user_model(), null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=16, choices=ACTION_CHOICES)
    object_type = models.CharField(max_length=64)
    object_id = models.CharField(max_length=64)
    object_repr = models.CharField(max_length=255)
    details = models.TextField(blank=True)

    def __str__(self):
        return f"[{self.timestamp}] {self.user} {self.action} {self.object_type}({self.object_id})"

    class Meta:
        verbose_name = "Log zdarzenia"
        verbose_name_plural = "Logi zdarzeń"
        ordering = ['-timestamp']


class Invitation(models.Model):
    """Zaproszenie do rejestracji użytkownika na podstawie tokenu."""
    code = models.CharField(max_length=64, unique=True, db_index=True, blank=True, help_text="Pozostaw puste, aby wygenerować automatycznie")
    created_by = models.ForeignKey(
        get_user_model(), null=True, blank=True, on_delete=models.SET_NULL, related_name="invitations_created"
    )
    used_by = models.ForeignKey(
        get_user_model(), null=True, blank=True, on_delete=models.SET_NULL, related_name="invitations_used"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    max_uses = models.PositiveIntegerField(default=1)
    uses = models.PositiveIntegerField(default=0)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = "Zaproszenie"
        verbose_name_plural = "Zaproszenia"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        status = "aktywne" if self.can_use() else "nieaktywne"
        return f"{self.code} ({status})"

    @staticmethod
    def generate_code() -> str:
        # 22-24 znaków URL-safe, łatwe do przeklejenia
        return secrets.token_urlsafe(18)

    def is_expired(self) -> bool:
        return bool(self.expires_at and timezone.now() > self.expires_at)

    def can_use(self) -> bool:
        if not self.is_active:
            return False
        if self.is_expired():
            return False
        if self.uses >= self.max_uses:
            return False
        return True

    def mark_used(self, user=None):
        self.uses = (self.uses or 0) + 1
        self.used_at = timezone.now()
        if user and not self.used_by:
            self.used_by = user
        # Dezaktywuj, jeśli osiągnięto limit użyć
        if self.uses >= self.max_uses:
            self.is_active = False
        self.save(update_fields=["uses", "used_at", "used_by", "is_active"]) 

    def save(self, *args, **kwargs):
        # Auto-kod, jeśli brak
        if not self.code:
            # gwarancja unikalności — ewentualna kolizja powtórnie zadziała przy IntegrityError, ale token_urlsafe praktycznie eliminuje kolizje
            self.code = self.generate_code()
        super().save(*args, **kwargs)
