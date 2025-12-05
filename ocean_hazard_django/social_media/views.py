from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.db.models import Count, Q, Avg
from datetime import timedelta
from .models import SocialMediaPost, TrendingHashtag, SocialMediaHotspot
from .serializers import (
    SocialMediaPostSerializer, SocialMediaPostCreateSerializer,
    TrendingHashtagSerializer, SocialMediaHotspotSerializer
)


class SocialMediaPostViewSet(viewsets.ModelViewSet):
    """ViewSet for Social Media Posts"""
    queryset = SocialMediaPost.objects.all().order_by('-scraped_at')
    serializer_class = SocialMediaPostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['platform', 'sentiment', 'is_fake_news', 'is_urgent', 'detected_hazard_type']
    search_fields = ['text_content', 'author_username', 'location_mentioned']
    ordering_fields = ['scraped_at', 'posted_at', 'likes_count', 'sentiment_score']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return SocialMediaPostCreateSerializer
        return SocialMediaPostSerializer
    
    @action(detail=False, methods=['get'])
    def urgent(self, request):
        """Get urgent posts requiring attention"""
        urgent_posts = self.queryset.filter(is_urgent=True)
        serializer = self.get_serializer(urgent_posts, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def fake_news(self, request):
        """Get potential fake news posts"""
        fake_posts = self.queryset.filter(is_fake_news=True)
        serializer = self.get_serializer(fake_posts, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_hazard(self, request):
        """Get posts grouped by hazard type"""
        hazard_type = request.query_params.get('type', None)
        if hazard_type:
            posts = self.queryset.filter(detected_hazard_type=hazard_type)
        else:
            posts = self.queryset.exclude(detected_hazard_type__isnull=True)
        serializer = self.get_serializer(posts, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def sentiment_analysis(self, request):
        """Get sentiment distribution"""
        sentiment_data = self.queryset.values('sentiment').annotate(
            count=Count('id')
        )
        return Response({
            'sentiment_distribution': list(sentiment_data),
            'total_posts': self.queryset.count(),
            'positive': self.queryset.filter(sentiment='positive').count(),
            'negative': self.queryset.filter(sentiment='negative').count(),
            'neutral': self.queryset.filter(sentiment='neutral').count(),
        })


class TrendingHashtagViewSet(viewsets.ModelViewSet):
    """ViewSet for Trending Hashtags"""
    queryset = TrendingHashtag.objects.all().order_by('-mention_count')
    serializer_class = TrendingHashtagSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['hashtag']
    ordering_fields = ['mention_count', 'last_mentioned']
    
    @action(detail=False, methods=['get'])
    def top_trending(self, request):
        """Get top 10 trending hashtags"""
        limit = int(request.query_params.get('limit', 10))
        top_hashtags = self.queryset[:limit]
        serializer = self.get_serializer(top_hashtags, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def posts(self, request, pk=None):
        """Get all posts for a specific hashtag"""
        hashtag = self.get_object()
        posts = SocialMediaPost.objects.filter(
            hashtags__contains=[hashtag.hashtag]
        ).order_by('-scraped_at')
        serializer = SocialMediaPostSerializer(posts, many=True)
        return Response(serializer.data)


class SocialMediaHotspotViewSet(viewsets.ModelViewSet):
    """ViewSet for Social Media Hotspots"""
    queryset = SocialMediaHotspot.objects.all().order_by('-urgent_post_count')
    serializer_class = SocialMediaHotspotSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['is_active']
    ordering_fields = ['post_count', 'urgent_post_count', 'risk_score', 'last_updated']
    
    @action(detail=False, methods=['get'])
    def active_hotspots(self, request):
        """Get all active hotspots"""
        active = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(active, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def critical_hotspots(self, request):
        """Get hotspots with negative sentiment"""
        critical = self.queryset.filter(
            is_active=True,
            risk_score__gte=70
        )
        serializer = self.get_serializer(critical, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def posts(self, request, pk=None):
        """Get all posts in a hotspot"""
        hotspot = self.get_object()
        # Find posts within radius (simplified - using bounding box)
        lat_range = 0.1  # ~11km
        lon_range = 0.1
        posts = SocialMediaPost.objects.filter(
            latitude__gte=hotspot.latitude - lat_range,
            latitude__lte=hotspot.latitude + lat_range,
            longitude__gte=hotspot.longitude - lon_range,
            longitude__lte=hotspot.longitude + lon_range
        ).order_by('-scraped_at')
        serializer = SocialMediaPostSerializer(posts, many=True)
        return Response(serializer.data)


from rest_framework.decorators import api_view


@api_view(['GET'])
def social_media_analytics(request):
    """Comprehensive social media analytics"""
    from django.db.models import Avg, Count
    
    # Time periods
    last_24h = timezone.now() - timedelta(hours=24)
    last_7d = timezone.now() - timedelta(days=7)
    
    # Basic stats
    total_posts = SocialMediaPost.objects.count()
    posts_24h = SocialMediaPost.objects.filter(scraped_at__gte=last_24h).count()
    posts_7d = SocialMediaPost.objects.filter(scraped_at__gte=last_7d).count()
    
    # Sentiment analysis
    avg_sentiment = SocialMediaPost.objects.aggregate(
        avg=Avg('sentiment_score')
    )['avg'] or 0
    
    # Urgent and fake news
    urgent_count = SocialMediaPost.objects.filter(is_urgent=True).count()
    fake_news_count = SocialMediaPost.objects.filter(is_fake_news=True).count()
    
    # Platform distribution
    platform_stats = SocialMediaPost.objects.values('platform').annotate(
        count=Count('id')
    )
    
    # Hazard types
    hazard_stats = SocialMediaPost.objects.exclude(
        detected_hazard_type__isnull=True
    ).values('detected_hazard_type').annotate(count=Count('id'))
    
    # Top hashtags
    top_hashtags = TrendingHashtag.objects.order_by('-mention_count')[:10]
    
    # Active hotspots
    active_hotspots = SocialMediaHotspot.objects.filter(is_active=True).count()
    
    return Response({
        'summary': {
            'total_posts': total_posts,
            'posts_last_24h': posts_24h,
            'posts_last_7d': posts_7d,
            'avg_sentiment_score': round(avg_sentiment, 2),
            'urgent_posts': urgent_count,
            'fake_news_posts': fake_news_count,
            'active_hotspots': active_hotspots
        },
        'platform_distribution': list(platform_stats),
        'hazard_distribution': list(hazard_stats),
        'top_hashtags': TrendingHashtagSerializer(top_hashtags, many=True).data,
        'sentiment_breakdown': {
            'positive': SocialMediaPost.objects.filter(sentiment='positive').count(),
            'negative': SocialMediaPost.objects.filter(sentiment='negative').count(),
            'neutral': SocialMediaPost.objects.filter(sentiment='neutral').count(),
        }
    })

