from django.db import models


class MaintenanceEntry(models.Model):
	"""
	Wirtualny model do prezentacji narzędzi utrzymaniowych w panelu admina.
	Nie ma tabeli w DB (managed=False).
	"""

	class Meta:
		managed = False
		verbose_name = "Backup i retencja"
		verbose_name_plural = "Backup i retencja"
