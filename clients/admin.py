# clients/admin.py
from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from .models import Client

admin.site.register(Client, SimpleHistoryAdmin)