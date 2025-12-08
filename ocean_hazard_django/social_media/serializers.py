from rest_framework import serializers
from .models import SocialMediaPost, TrendingHashtag, SocialMediaHotspot


class SocialMediaPostSerializer(serializers.ModelSerializer):
    """Serializer for Social Media Posts"""
    
    platform_display = serializers.CharField(source='get_platform_display', read_only=True)
    sentiment_display = serializers.CharField(source='get_sentiment_display', read_only=True)
    engagement_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = SocialMediaPost
        fields = [
            'id', 'platform', 'platform_display', 'post_id', 'post_url',
            'text_content', 'author_name', 'author_username', 'author_followers',
            'posted_at', 'scraped_at', 'likes_count', 'shares_count', 'comments_count',
            'sentiment', 'sentiment_display', 'sentiment_score', 'is_urgent',
            'is_fake_news', 'fake_news_confidence', 'location_mentioned',
            'latitude', 'longitude', 'detected_hazard_type', 'hazard_confidence',
            'extracted_keywords', 'hashtags', 'mentions', 'language',
            'engagement_rate'
        ]
        read_only_fields = [
            'scraped_at', 'sentiment', 'sentiment_score', 'is_urgent',
            'detected_hazard_type', 'hazard_confidence', 'extracted_keywords',
            'is_fake_news', 'fake_news_confidence'
        ]
    
    def get_engagement_rate(self, obj):
        """Calculate engagement rate"""
        if obj.author_followers > 0:
            total_engagement = obj.likes_count + obj.shares_count + obj.comments_count
            return round((total_engagement / obj.author_followers) * 100, 2)
        return 0.0


class SocialMediaPostCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating Social Media Posts"""
    
    class Meta:
        model = SocialMediaPost
        fields = [
            'platform', 'post_id', 'post_url', 'text_content',
            'author_name', 'author_username', 'author_followers',
            'posted_at', 'likes_count', 'shares_count', 'comments_count',
            'location_mentioned', 'latitude', 'longitude', 'language'
        ]


class TrendingHashtagSerializer(serializers.ModelSerializer):
    """Serializer for Trending Hashtags"""
    
    class Meta:
        model = TrendingHashtag
        fields = [
            'id', 'hashtag', 'mention_count', 'last_mentioned',
            'is_hazard_related', 'related_hazard_type'
        ]
        read_only_fields = ['last_mentioned']


class SocialMediaHotspotSerializer(serializers.ModelSerializer):
    """Serializer for Social Media Hotspots"""
    
    alert_level_display = serializers.CharField(source='get_alert_level_display', read_only=True)
    urgency_ratio = serializers.SerializerMethodField()
    
    class Meta:
        model = SocialMediaHotspot
        fields = [
            'id', 'location_name', 'latitude', 'longitude', 'radius_km',
            'post_count', 'urgent_post_count', 'alert_level', 'alert_level_display',
            'detected_hazard', 'risk_score', 'first_detected', 'last_updated',
            'is_active', 'verified_by_reports', 'urgency_ratio'
        ]
        read_only_fields = ['first_detected', 'last_updated']
    
    def get_urgency_ratio(self, obj):
        """Calculate percentage of urgent posts"""
        if obj.post_count > 0:
            return round((obj.urgent_post_count / obj.post_count) * 100, 2)
        return 0.0


class SocialMediaAnalyticsSerializer(serializers.Serializer):
    """Comprehensive social media analytics"""
    
    total_posts = serializers.IntegerField()
    urgent_posts = serializers.IntegerField()
    fake_news_posts = serializers.IntegerField()
    sentiment_breakdown = serializers.DictField()
    top_hashtags = serializers.ListField()
    platform_breakdown = serializers.DictField()
    hazard_breakdown = serializers.DictField()
    hourly_trend = serializers.ListField()
    top_influencers = serializers.ListField()
    active_hotspots = serializers.IntegerField()
