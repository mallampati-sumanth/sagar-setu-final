from django.contrib import admin
from .models import DashboardMetric, AlertSummary, WaterQualityTrend, UserActivityLog
from ocean_hazard_platform.admin import admin_site


@admin.register(DashboardMetric)
class DashboardMetricAdmin(admin.ModelAdmin):
    """Admin interface for DashboardMetric model"""
    
    list_display = ('metric_type', 'value', 'unit', 'date', 'location', 'created_at')
    list_filter = ('metric_type', 'date', 'location')
    search_fields = ('metric_type', 'location')
    ordering = ('-date', 'metric_type')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Metric Information', {
            'fields': ('metric_type', 'value', 'unit')
        }),
        ('Context', {
            'fields': ('date', 'location')
        }),
        ('Metadata', {
            'fields': ('created_at',)
        }),
    )


@admin.register(AlertSummary)
class AlertSummaryAdmin(admin.ModelAdmin):
    """Admin interface for AlertSummary model"""
    
    list_display = ('region', 'alert_level', 'hazard_count', 'critical_incidents', 
                   'date', 'last_updated')
    list_filter = ('alert_level', 'date', 'region')
    search_fields = ('region',)
    ordering = ('-date', 'region')
    readonly_fields = ('last_updated',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('region', 'alert_level', 'date')
        }),
        ('Hazard Counts', {
            'fields': ('hazard_count', 'critical_incidents')
        }),
        ('Specific Hazards', {
            'fields': ('oil_spills', 'plastic_debris', 'chemical_pollution', 'marine_distress')
        }),
        ('Metadata', {
            'fields': ('last_updated',)
        }),
    )


@admin.register(WaterQualityTrend)
class WaterQualityTrendAdmin(admin.ModelAdmin):
    """Admin interface for WaterQualityTrend model"""
    
    list_display = ('location', 'date', 'quality_status', 'quality_index', 
                   'avg_temperature', 'avg_ph', 'sample_count')
    list_filter = ('quality_status', 'date', 'location')
    search_fields = ('location',)
    ordering = ('-date', 'location')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('location', 'date', 'sample_count')
        }),
        ('Water Quality Parameters', {
            'fields': ('avg_temperature', 'avg_ph', 'avg_dissolved_oxygen', 
                      'avg_turbidity', 'avg_salinity')
        }),
        ('Quality Assessment', {
            'fields': ('quality_index', 'quality_status')
        }),
        ('Metadata', {
            'fields': ('created_at',)
        }),
    )


@admin.register(UserActivityLog)
class UserActivityLogAdmin(admin.ModelAdmin):
    """Admin interface for UserActivityLog model"""
    
    list_display = ('user', 'activity_type', 'description', 'timestamp', 'ip_address')
    list_filter = ('activity_type', 'timestamp', 'user__user_type')
    search_fields = ('user__username', 'user__email', 'description', 'ip_address')
    ordering = ('-timestamp',)
    readonly_fields = ('timestamp',)
    
    fieldsets = (
        ('Activity Information', {
            'fields': ('user', 'activity_type', 'description')
        }),
        ('Related Objects', {
            'fields': ('related_report_id', 'related_sensor_id')
        }),
        ('Technical Details', {
            'fields': ('ip_address', 'user_agent')
        }),
        ('Metadata', {
            'fields': ('timestamp',)
        }),
    )
    
    def has_add_permission(self, request):
        # Activity logs should be created automatically, not manually
        return False


# Register with custom admin site
admin_site.register(DashboardMetric, DashboardMetricAdmin)
admin_site.register(AlertSummary, AlertSummaryAdmin)
admin_site.register(WaterQualityTrend, WaterQualityTrendAdmin)
admin_site.register(UserActivityLog, UserActivityLogAdmin)
