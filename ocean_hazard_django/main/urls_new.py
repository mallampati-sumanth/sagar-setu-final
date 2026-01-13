from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('sensors/', views.sensors_view, name='sensors'),
    path('reports/', views.reports_view, name='reports'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('profile/', views.profile_view, name='profile'),
    path('api/data/', views.api_data, name='api_data'),
    path('api/map-reports-check/', views.map_reports_check, name='map_reports_check'),
    path('api/all-reports/', views.all_reports_api, name='approved_reports_api'),
    path('set-language/', views.set_language, name='set_language'),
]
