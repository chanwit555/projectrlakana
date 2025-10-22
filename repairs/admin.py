from django.contrib import admin
from .models import RepairRequest, RepairImage


class RepairImageInline(admin.TabularInline):
	model = RepairImage
	extra = 0


@admin.register(RepairRequest)
class RepairRequestAdmin(admin.ModelAdmin):
	list_display = ('id', 'tenant', 'room', 'status', 'created_at')
	list_filter = ('status', 'created_at')
	search_fields = ('tenant__username', 'room__number', 'description')
	inlines = [RepairImageInline]


@admin.register(RepairImage)
class RepairImageAdmin(admin.ModelAdmin):
	list_display = ('id', 'repair_request', 'created_at')

# Register your models here.
