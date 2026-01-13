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
from django.views.generic import TemplateView

# Import hardware device views
from reports.views import hardware_device_alert, keypad_device_alert, remote_device_alert, voice_webhook, voice_transcription_callback, anonymous_report
from reports.views_community_validation import nearby_reports_for_validation, submit_community_vote, validation_detail, api_nearby_validations, api_submit_vote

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
    
    # Hardware Device API Endpoints (ESP8266/ESP32)
    path('api/hardware/esp8266/', hardware_device_alert, name='hardware_device_alert'),
    path('api/hardware/keypad/', keypad_device_alert, name='keypad_device_alert'),
    path('api/hardware/remote/', remote_device_alert, name='remote_device_alert'),
    
    # Twilio Voice Webhook
    path('reports/voice/', voice_webhook, name='voice_webhook'),
    path('reports/voice/transcription/', voice_transcription_callback, name='voice_transcription'),
    
    # Anonymous Report API
    path('api/anonymous-report/', anonymous_report, name='anonymous_report'),
    
    # Community Validation
    path('reports/validate/nearby/', nearby_reports_for_validation, name='nearby_validations'),
    path('reports/validate/<int:validation_id>/', validation_detail, name='validation_detail'),
    path('reports/validate/<int:validation_id>/vote/', submit_community_vote, name='submit_vote'),
    
    # Community Validation API
    path('api/validations/nearby/', api_nearby_validations, name='api_nearby_validations'),
    path('api/validations/vote/', api_submit_vote, name='api_submit_vote'),
    
    # Test Pages
    path('test/youtube-scraping/', TemplateView.as_view(template_name='test_youtube_scraping.html'), name='test_youtube'),
    
    # Other app URLs
    path('accounts/', include('allauth.urls')),  # Google OAuth
    path('chatbot/', include('chatbot.urls')),
    path('gamification/', include('gamification.urls')),
    path('messaging/', include('messaging.urls')),
    path('api/social-media/', include('social_media.urls')),  # Social Media & Location API
    path('', include('main.urls')),
]

# Static and media files
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
