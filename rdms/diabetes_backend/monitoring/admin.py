from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, PatientProfile, CGMReading, InsulinLog, Alert, DoctorNote, DeviceKey


class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'name', 'role', 'is_active', 'created_at')
    list_filter = ('role', 'is_active')
    search_fields = ('email', 'name')
    ordering = ('-created_at',)
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('name', 'role')}),
        ('Permissions', {'fields': ('is_active', 'is_admin')}),
    )
    add_fieldsets = (
        (None, {'classes': ('wide',), 'fields': ('email', 'name', 'password1', 'password2', 'role')}),
    )
    filter_horizontal = ()


@admin.register(PatientProfile)
class PatientProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'age', 'weight', 'diabetes_type')
    search_fields = ('user__name', 'user__email')


@admin.register(CGMReading)
class CGMReadingAdmin(admin.ModelAdmin):
    list_display = ('patient', 'glucose_value', 'trend', 'source', 'timestamp')
    list_filter = ('source', 'trend')
    search_fields = ('patient__name',)
    ordering = ('-timestamp',)


@admin.register(InsulinLog)
class InsulinLogAdmin(admin.ModelAdmin):
    list_display = ('patient', 'dose_units', 'source', 'device_id', 'timestamp')
    list_filter = ('source',)
    search_fields = ('patient__name', 'device_id')


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('patient', 'alert_type', 'resolved', 'timestamp')
    list_filter = ('alert_type', 'resolved')
    search_fields = ('patient__name',)
    actions = ['mark_resolved']

    def mark_resolved(self, request, queryset):
        queryset.update(resolved=True)
    mark_resolved.short_description = 'Mark selected alerts as resolved'


@admin.register(DoctorNote)
class DoctorNoteAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'patient', 'timestamp')
    search_fields = ('doctor__name', 'patient__name')


@admin.register(DeviceKey)
class DeviceKeyAdmin(admin.ModelAdmin):
    list_display = ('device_id', 'patient', 'is_active', 'last_seen', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('device_id', 'patient__name')
    readonly_fields = ('api_key', 'created_at', 'last_seen')


admin.site.register(User, UserAdmin)
