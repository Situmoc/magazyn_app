from django.db import models
from django.contrib.auth import get_user_model

class EventLog(models.Model):
    ACTION_CHOICES = [
        ('create', 'Utworzenie'),
        ('delete', 'Usunięcie'),
        ('update', 'Edycja'),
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
