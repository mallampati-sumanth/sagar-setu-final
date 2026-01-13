"""
Location-based Hazard Data Integration API
Combines reports, social media posts, and news for a specific location
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.db.models import Q
from math import radians, cos, sin, asin, sqrt
from datetime import timedelta
from django.utils import timezone

from reports.models import Report
from social_media.models import SocialMediaPost, SocialMediaHotspot
from social_media.news_api import news_client
from social_media.scrapers import multi_scraper  # Import real scraper


def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    Returns distance in kilometers
    """
    # Convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    
    # Haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    km = 6371 * c
    return km


@api_view(['GET'])
@permission_classes([AllowAny])
def location_hazard_data(request):
    """
    Get comprehensive hazard data for a specific location
    
    Query params:
    - lat: Latitude
    - lon/lng: Longitude  
    - location: Location name (e.g., "Mumbai")
    - radius: Search radius in km (default: 50)
    - days: Days to look back (default: 7)
    """
    # Get parameters
    lat = request.query_params.get('lat')
    lon = request.query_params.get('lon') or request.query_params.get('lng')
    location_name = request.query_params.get('location', '')
    radius_km = float(request.query_params.get('radius', 50))
    days_back = int(request.query_params.get('days', 7))
    
    # Date filter
    since_date = timezone.now() - timedelta(days=days_back)
    
    response_data = {
        'location': {
            'name': location_name,
            'latitude': lat,
            'longitude': lon,
            'radius_km': radius_km
        },
        'reports': [],
        'social_media_posts': [],
        'news_articles': [],
        'hotspots': [],
        'summary': {
            'total_reports': 0,
            'verified_reports': 0,
            'social_media_posts': 0,
            'urgent_posts': 0,
            'news_articles': 0,
            'risk_level': 'low'
        }
    }
    
    # If we have coordinates, find nearby reports and posts
    if lat and lon:
        try:
            lat = float(lat)
            lon = float(lon)
            
            # Approximate bounding box (1 degree ~ 111km)
            lat_range = radius_km / 111.0
            lon_range = radius_km / (111.0 * cos(radians(lat)))
            
            # Find nearby reports
            nearby_reports = Report.objects.filter(
                latitude__gte=lat - lat_range,
                latitude__lte=lat + lat_range,
                longitude__gte=lon - lon_range,
                longitude__lte=lon + lon_range,
                date_reported__gte=since_date
            ).order_by('-date_reported')
            
            # Filter by actual distance and serialize
            for report in nearby_reports:
                if report.latitude and report.longitude:
                    distance = haversine_distance(lat, lon, report.latitude, report.longitude)
                    if distance <= radius_km:
                        response_data['reports'].append({
                            'id': report.id,
                            'title': report.title,
                            'location': report.location,
                            'report_type': report.report_type,
                            'severity': report.severity,
                            'latitude': report.latitude,
                            'longitude': report.longitude,
                            'date_reported': report.date_reported.isoformat(),
                            'verified': report.verified,
                            'description': report.description[:200] if report.description else '',
                            'distance_km': round(distance, 2),
                            'source': 'Citizen Report' if report.reported_by else 'Anonymous'
                        })
            
            # Find nearby social media posts
            nearby_posts = SocialMediaPost.objects.filter(
                latitude__gte=lat - lat_range,
                latitude__lte=lat + lat_range,
                longitude__gte=lon - lon_range,
                longitude__lte=lon + lon_range,
                scraped_at__gte=since_date
            ).order_by('-scraped_at')
            
            for post in nearby_posts[:20]:  # Limit to 20 posts
                if post.latitude and post.longitude:
                    distance = haversine_distance(lat, lon, post.latitude, post.longitude)
                    if distance <= radius_km:
                        response_data['social_media_posts'].append({
                            'id': post.id,
                            'platform': post.platform,
                            'text': post.text_content[:300],
                            'author': post.author_username,
                            'author_name': post.author_name,
                            'followers': post.author_followers,
                            'posted_at': post.posted_at.isoformat(),
                            'likes': post.likes_count,
                            'shares': post.shares_count,
                            'sentiment': post.sentiment,
                            'sentiment_score': post.sentiment_score,
                            'is_urgent': post.is_urgent,
                            'is_fake_news': post.is_fake_news,
                            'hazard_type': post.detected_hazard_type,
                            'location': post.location_mentioned,
                            'distance_km': round(distance, 2),
                            'url': post.post_url,
                            'hashtags': post.hashtags
                        })
            
            # Find nearby hotspots
            nearby_hotspots = SocialMediaHotspot.objects.filter(
                latitude__gte=lat - lat_range,
                latitude__lte=lat + lat_range,
                longitude__gte=lon - lon_range,
                longitude__lte=lon + lon_range,
                is_active=True
            )
            
            for hotspot in nearby_hotspots:
                distance = haversine_distance(lat, lon, hotspot.latitude, hotspot.longitude)
                if distance <= radius_km:
                    response_data['hotspots'].append({
                        'id': hotspot.id,
                        'location_name': hotspot.location_name,
                        'latitude': hotspot.latitude,
                        'longitude': hotspot.longitude,
                        'post_count': hotspot.post_count,
                        'urgent_posts': hotspot.urgent_post_count,
                        'alert_level': hotspot.alert_level,
                        'risk_score': hotspot.risk_score,
                        'hazard_type': hotspot.detected_hazard,
                        'distance_km': round(distance, 2),
                        'last_updated': hotspot.last_updated.isoformat()
                    })
        
        except (ValueError, TypeError) as e:
            return Response({'error': f'Invalid coordinates: {e}'}, status=400)
    
    # If we have location name, search by name
    elif location_name:
        # Search reports by location name
        location_reports = Report.objects.filter(
            Q(location__icontains=location_name) |
            Q(description__icontains=location_name),
            date_reported__gte=since_date
        ).order_by('-date_reported')[:20]
        
        for report in location_reports:
            response_data['reports'].append({
                'id': report.id,
                'title': report.title,
                'location': report.location,
                'report_type': report.report_type,
                'severity': report.severity,
                'latitude': report.latitude,
                'longitude': report.longitude,
                'date_reported': report.date_reported.isoformat(),
                'verified': report.is_admin_verified,
                'description': report.description[:200] if report.description else '',
                'source': 'Citizen Report' if report.reported_by else 'Anonymous'
            })
        
        # Search social media by location
        location_posts = SocialMediaPost.objects.filter(
            Q(location_mentioned__icontains=location_name) |
            Q(text_content__icontains=location_name),
            scraped_at__gte=since_date
        ).order_by('-scraped_at')[:20]
        
        for post in location_posts:
            response_data['social_media_posts'].append({
                'id': post.id,
                'platform': post.platform,
                'text': post.text_content[:300],
                'author': post.author_username,
                'author_name': post.author_name,
                'followers': post.author_followers,
                'posted_at': post.posted_at.isoformat(),
                'likes': post.likes_count,
                'shares': post.shares_count,
                'sentiment': post.sentiment,
                'sentiment_score': post.sentiment_score,
                'is_urgent': post.is_urgent,
                'is_fake_news': post.is_fake_news,
                'hazard_type': post.detected_hazard_type,
                'location': post.location_mentioned,
                'url': post.post_url,
                'hashtags': post.hashtags
            })
    
    # Fetch news articles and social media for the location
    if location_name:
        # Determine hazard type and description from reports
        hazard_types = set()
        descriptions = []
        for report in response_data['reports'][:5]:
            if report.get('report_type'):
                hazard_types.add(report['report_type'])
            if report.get('description'):
                descriptions.append(report['description'])
        
        hazard_type = list(hazard_types)[0] if hazard_types else 'flood'
        combined_description = ' '.join(descriptions[:3])  # Combine top 3 descriptions
        
        # Fetch REAL-TIME news articles (with location, hazard type, and description)
        news_articles = news_client.fetch_location_news(
            location_name, 
            hazard_type, 
            combined_description,
            days_back
        )
        response_data['news_articles'] = news_articles
        
        # SCRAPE REAL-TIME SOCIAL MEDIA (YouTube, Reddit, Twitter)
        # Pass description for better context matching
        scraped_data = multi_scraper.scrape_all(
            location_name, 
            hazard_type, 
            combined_description,
            max_per_platform=5
        )
        response_data['scraped_social_media'] = {
            'youtube_videos': scraped_data['youtube'],
            'reddit_posts': scraped_data['reddit'],
            'twitter_posts': scraped_data['twitter'],
            'total_scraped': scraped_data['total_posts'],
            'platforms': scraped_data['platforms_scraped']
        }
    
    # Calculate summary statistics
    response_data['summary']['total_reports'] = len(response_data['reports'])
    response_data['summary']['verified_reports'] = sum(1 for r in response_data['reports'] if r.get('verified'))
    response_data['summary']['social_media_posts'] = len(response_data['social_media_posts'])
    response_data['summary']['urgent_posts'] = sum(1 for p in response_data['social_media_posts'] if p.get('is_urgent'))
    response_data['summary']['news_articles'] = len(response_data['news_articles'])
    
    # Determine risk level
    urgent_count = response_data['summary']['urgent_posts']
    verified_reports = response_data['summary']['verified_reports']
    hotspot_risks = [h['risk_score'] for h in response_data['hotspots']]
    max_hotspot_risk = max(hotspot_risks) if hotspot_risks else 0
    
    if verified_reports >= 3 or urgent_count >= 5 or max_hotspot_risk >= 80:
        risk_level = 'critical'
    elif verified_reports >= 2 or urgent_count >= 3 or max_hotspot_risk >= 60:
        risk_level = 'high'
    elif verified_reports >= 1 or urgent_count >= 2 or max_hotspot_risk >= 40:
        risk_level = 'medium'
    else:
        risk_level = 'low'
    
    response_data['summary']['risk_level'] = risk_level
    
    return Response(response_data)


@api_view(['GET'])
@permission_classes([AllowAny])
def location_hotspot_details(request, location_id):
    """Get detailed information about a specific location/hotspot"""
    try:
        # Try to find as hotspot
        hotspot = SocialMediaHotspot.objects.get(id=location_id)
        
        # Get all posts in this hotspot
        lat_range = hotspot.radius_km / 111.0
        lon_range = hotspot.radius_km / (111.0 * cos(radians(hotspot.latitude)))
        
        posts = SocialMediaPost.objects.filter(
            latitude__gte=hotspot.latitude - lat_range,
            latitude__lte=hotspot.latitude + lat_range,
            longitude__gte=hotspot.longitude - lon_range,
            longitude__lte=hotspot.longitude + lon_range
        ).order_by('-scraped_at')[:50]
        
        # Get nearby reports
        reports = Report.objects.filter(
            latitude__gte=hotspot.latitude - lat_range,
            latitude__lte=hotspot.latitude + lat_range,
            longitude__gte=hotspot.longitude - lon_range,
            longitude__lte=hotspot.longitude + lon_range
        ).order_by('-date_reported')[:20]
        
        # Get news
        news_articles = news_client.fetch_location_news(hotspot.location_name, hotspot.detected_hazard)
        
        return Response({
            'hotspot': {
                'id': hotspot.id,
                'name': hotspot.location_name,
                'latitude': hotspot.latitude,
                'longitude': hotspot.longitude,
                'alert_level': hotspot.alert_level,
                'risk_score': hotspot.risk_score,
                'post_count': hotspot.post_count,
                'urgent_count': hotspot.urgent_post_count,
                'hazard_type': hotspot.detected_hazard,
                'verified_by_reports': hotspot.verified_by_reports,
                'last_updated': hotspot.last_updated.isoformat()
            },
            'social_media_posts': [{
                'platform': p.platform,
                'text': p.text_content,
                'author': p.author_username,
                'posted_at': p.posted_at.isoformat(),
                'sentiment': p.sentiment,
                'is_urgent': p.is_urgent,
                'url': p.post_url
            } for p in posts],
            'reports': [{
                'title': r.title,
                'location': r.location,
                'type': r.report_type,
                'severity': r.severity,
                'verified': r.is_admin_verified,
                'date': r.date_reported.isoformat()
            } for r in reports],
            'news_articles': news_articles
        })
    
    except SocialMediaHotspot.DoesNotExist:
        return Response({'error': 'Hotspot not found'}, status=404)
