"""
URL configuration for ocean_hazard_platform project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from .admin import admin_site

# Import ViewSets (we'll create these)
# from users.views import UserViewSet
# from sensors.views import SensorViewSet, SensorReadingViewSet
# from reports.views import ReportViewSet, ReportImageViewSet, ReportCommentViewSet
# from analytics.views import DashboardMetricViewSet, AlertSummaryViewSet, WaterQualityTrendViewSet, AnalyticsViewSet

# API Router
router = DefaultRouter()
# router.register(r'users', UserViewSet)
# router.register(r'sensors', SensorViewSet)
# router.register(r'sensor-readings', SensorReadingViewSet)
# router.register(r'reports', ReportViewSet)
# router.register(r'report-images', ReportImageViewSet)
# router.register(r'report-comments', ReportCommentViewSet)
# router.register(r'dashboard-metrics', DashboardMetricViewSet)
# router.register(r'alert-summaries', AlertSummaryViewSet)
# router.register(r'water-quality-trends', WaterQualityTrendViewSet)
# router.register(r'analytics', AnalyticsViewSet, basename='analytics')

urlpatterns = [
    path('admin/', admin_site.urls),
    path('api/', include(router.urls)),
    path('api/auth/', include('rest_framework.urls')),
    path('accounts/', include('allauth.urls')),  # Google OAuth
    path('chatbot/', include('chatbot.urls')),
    path('gamification/', include('gamification.urls')),
    path('messaging/', include('messaging.urls')),
    path('', include('main.urls')),
]

# Static and media files
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
