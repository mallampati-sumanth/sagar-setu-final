from django.contrib import admin
from django.shortcuts import redirect
from django.urls import path
from .models import DashboardMetric, AlertSummary, WaterQualityTrend, UserActivityLog
from ocean_hazard_platform.admin import admin_site


class SocialMediaAnalyticsProxy(admin.ModelAdmin):
    """Proxy admin to redirect to Social Media Analytics"""
    
    def has_module_permission(self, request):
        return True
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
    
    def changelist_view(self, request, extra_context=None):
        return redirect('https://jolanda-oversufficient-diffusibly.ngrok-free.dev/social-media/')


class AnalyticsProxyModel(DashboardMetric):
    class Meta:
        proxy = True
        verbose_name = 'Social Media Analytics'
        verbose_name_plural = 'Social Media Analytics'


# Register only the proxy model for Social Media Analytics redirect
admin.register(AnalyticsProxyModel, SocialMediaAnalyticsProxy)
admin_site.register(AnalyticsProxyModel, SocialMediaAnalyticsProxy)
