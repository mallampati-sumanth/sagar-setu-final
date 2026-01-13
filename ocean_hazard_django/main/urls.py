from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/', views.profile_view, name='profile'),
    path('redeem/', views.redeem_points_view, name='redeem_points'),
    path('reports/', views.reports_view, name='reports'),
    path('sensors/', views.sensors_view, name='sensors'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('set_language/', views.set_language, name='set_language'),
    path('sms_monitor/', views.sms_monitor, name='sms_monitor'),
    path('offline/', views.offline_demo, name='offline_demo'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    # Temporarily disabled - module cache issue
    # path('api/reports/map-data/', views.map_data_api, name='map_data_api'),
]