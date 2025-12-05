from django.urls import path
from . import views

app_name = 'chatbot'

urlpatterns = [
    # Analytics Dashboard
    path('analytics/', views.chatbot_analytics_dashboard, name='analytics_dashboard'),
    
    # API Endpoints for Analytics
    path('api/submissions-map/', views.submissions_map_data, name='submissions_map_data'),
    path('api/submissions-timeline/', views.submissions_timeline_data, name='submissions_timeline_data'),
    path('api/user-activity/', views.user_activity_data, name='user_activity_data'),
    
    # Detail Views
    path('submission/<uuid:submission_id>/', views.submission_detail, name='submission_detail'),
    
    # Bot Management
    path('bot-status/', views.bot_status, name='bot_status'),
]