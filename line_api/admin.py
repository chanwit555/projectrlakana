from django.contrib import admin
from .models import LineUser


@admin.register(LineUser)
class LineUserAdmin(admin.ModelAdmin):
    list_display = ('line_id', 'display_name', 'subscribed', 'created_at')
    search_fields = ('line_id', 'display_name')
