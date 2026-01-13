from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    SocialMediaPostViewSet, 
    TrendingHashtagViewSet, 
    SocialMediaHotspotViewSet,
    social_media_analytics
)
from .location_api import location_hazard_data, location_hotspot_details

# Create router
router = DefaultRouter()
router.register(r'posts', SocialMediaPostViewSet, basename='socialmedia-post')
router.register(r'hashtags', TrendingHashtagViewSet, basename='hashtag')
router.register(r'hotspots', SocialMediaHotspotViewSet, basename='hotspot')

urlpatterns = [
    path('', include(router.urls)),
    path('analytics/', social_media_analytics, name='social-media-analytics'),
    path('location-data/', location_hazard_data, name='location-hazard-data'),
    path('hotspot/<int:location_id>/', location_hotspot_details, name='hotspot-details'),
]
