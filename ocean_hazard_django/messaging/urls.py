from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    # Test endpoint
    path('test/', views.test_endpoint, name='test_endpoint'),
    
    # SMS webhook endpoints
    path('sms/webhook/', views.sms_webhook, name='sms_webhook'),
    path('sms/send/', views.send_sms, name='send_sms'),
    
    # Voice webhook endpoints  
    path('voice/webhook/', views.voice_webhook, name='voice_webhook'),
    path('voice/recording/', views.voice_recording_webhook, name='voice_recording_webhook'),
    
    # Admin endpoints for status updates
    path('admin/update-status/', views.update_report_status, name='update_report_status'),
    path('admin/bulk-update-status/', views.bulk_update_status, name='bulk_update_status'),
    
    # Demo/Test endpoints
    path('demo/send-sms/', views.demo_send_sms, name='demo_send_sms'),
    path('demo/simulate-call/', views.demo_simulate_call, name='demo_simulate_call'),
    
    # API endpoints for mobile apps
    path('api/reports/sms/', views.api_sms_reports, name='api_sms_reports'),
    path('api/reports/voice/', views.api_voice_reports, name='api_voice_reports'),
    path('api/templates/', views.api_message_templates, name='api_message_templates'),
]