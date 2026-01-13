from django.contrib import admin
from .models import Sensor, SensorReading
from ocean_hazard_platform.admin import admin_site


@admin.register(Sensor)
class SensorAdmin(admin.ModelAdmin):
    """Admin interface for Sensor model"""
    
    list_display = ('id', 'name', 'sensor_type', 'location', 'status', 
                   'battery_level', 'last_reading', 'is_active')
    list_filter = ('sensor_type', 'status', 'is_active', 'installation_date')
    search_fields = ('id', 'name', 'location')
    ordering = ('name',)
    readonly_fields = ('installation_date', 'last_reading')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'name', 'sensor_type', 'location')
        }),
        ('Location', {
            'fields': ('latitude', 'longitude')
        }),
        ('Status', {
            'fields': ('status', 'is_active', 'battery_level', 'signal_strength')
        }),
        ('Timestamps', {
            'fields': ('installation_date', 'last_reading', 'last_maintenance')
        }),
    )
    
    actions = ['activate_sensors', 'deactivate_sensors', 'mark_maintenance_required']
    
    def activate_sensors(self, request, queryset):
        count = queryset.update(status='active', is_active=True)
        self.message_user(request, f'{count} sensors activated.')
    activate_sensors.short_description = 'Activate selected sensors'
    
    def deactivate_sensors(self, request, queryset):
        count = queryset.update(status='inactive', is_active=False)
        self.message_user(request, f'{count} sensors deactivated.')
    deactivate_sensors.short_description = 'Deactivate selected sensors'
    
    def mark_maintenance_required(self, request, queryset):
        count = queryset.update(status='maintenance_required')
        self.message_user(request, f'{count} sensors marked for maintenance.')
    mark_maintenance_required.short_description = 'Mark selected sensors for maintenance'


@admin.register(SensorReading)
class SensorReadingAdmin(admin.ModelAdmin):
    """Admin interface for SensorReading model"""
    
    list_display = ('sensor', 'timestamp', 'temperature', 'ph', 'dissolved_oxygen', 
                   'turbidity', 'salinity')
    list_filter = ('sensor', 'timestamp', 'sensor__sensor_type')
    search_fields = ('sensor__name', 'sensor__id')
    ordering = ('-timestamp',)
    readonly_fields = ('timestamp',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('sensor', 'timestamp')
        }),
        ('Water Quality Parameters', {
            'fields': ('temperature', 'ph', 'dissolved_oxygen', 'turbidity', 'salinity')
        }),
        ('Pollution Parameters', {
            'fields': ('oil_concentration', 'plastic_debris_count', 'chemical_pollutants')
        }),
        ('Marine Life Parameters', {
            'fields': ('marine_life_count', 'species_detected')
        }),
        ('Weather Parameters', {
            'fields': ('wind_speed', 'wind_direction', 'wave_height', 'atmospheric_pressure')
        }),
    )
    
    def has_add_permission(self, request):
        # Typically sensor readings are added automatically, not manually
        return request.user.is_superuser


# Register with custom admin site
admin_site.register(Sensor, SensorAdmin)
admin_site.register(SensorReading, SensorReadingAdmin)
