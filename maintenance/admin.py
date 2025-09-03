from django.contrib import admin, messages
from django.urls import path
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.template.response import TemplateResponse
from .jobs import backup_database
from .models import MaintenanceEntry
from django.conf import settings


class MaintenanceAdminSite(admin.AdminSite):
	"""
	Pozostawione dla ewentualnego użycia osobnej strony admina.
	Obecnie nieużywane przez /admin – logika akcji przeniesiona do ModelAdmin.
	"""
	site_header = "Maintenance"


@admin.register(MaintenanceEntry)
class MaintenanceEntryAdmin(admin.ModelAdmin):
	change_list_template = 'admin/maintenance/change_list.html'
	list_display = ()
    
	# Własny URL akcji w ramach ModelAdmin, w przestrzeni nazw 'admin'
	def get_urls(self):
		urls = super().get_urls()
		custom = [
			path('backup-now/', self.admin_site.admin_view(self.backup_now), name='maintenance_maintenanceentry_backup_now'),
		]
		return custom + urls

	# Render własnego widoku bez wywoływania changelista i zapytań do DB
	def changelist_view(self, request, extra_context=None):
		context = {
			'title': 'Backup i retencja',
			'BACKUPS_DIR': getattr(settings, 'BACKUPS_DIR', ''),
			'BACKUPS_RETENTION_DAYS': getattr(settings, 'BACKUPS_RETENTION_DAYS', ''),
			'BACKUPS_COMPRESS': getattr(settings, 'BACKUPS_COMPRESS', ''),
			'HISTORY_RETENTION_DAYS': getattr(settings, 'HISTORY_RETENTION_DAYS', ''),
			# Zachowujemy standardowy kontekst admina
			**self.admin_site.each_context(request),
		}
		if extra_context:
			context.update(extra_context)
		return TemplateResponse(request, self.change_list_template, context)

	def backup_now(self, request):
		path_to_file = backup_database()
		if path_to_file:
			messages.success(request, f"Backup wykonany: {path_to_file}")
		else:
			messages.error(request, "Backup nie powiódł się. Sprawdź konfigurację pg_dump i uprawnienia.")
		return HttpResponseRedirect(reverse('admin:index'))

	def has_add_permission(self, request):
		return False
	def has_change_permission(self, request, obj=None):
		return False
	def has_delete_permission(self, request, obj=None):
		return False

# Register your models here.
