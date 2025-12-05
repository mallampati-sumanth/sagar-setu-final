from django.contrib import admin
from .models import SocialMediaPost, TrendingHashtag, SocialMediaHotspot


@admin.register(SocialMediaPost)
class SocialMediaPostAdmin(admin.ModelAdmin):
    """Admin for Social Media Posts"""
    list_display = [
        'id', 'platform', 'author_username', 'posted_at',
        'sentiment', 'is_urgent', 'is_fake_news', 'detected_hazard_type'
    ]
    list_filter = [
        'platform', 'sentiment', 'is_urgent', 'is_fake_news',
        'detected_hazard_type', 'language', 'posted_at'
    ]
    search_fields = ['text_content', 'author_name', 'author_username', 'location_mentioned']
    readonly_fields = [
        'post_id', 'scraped_at', 'processed_at', 'sentiment', 'sentiment_score',
        'is_urgent', 'detected_hazard_type', 'hazard_confidence',
        'extracted_keywords', 'hashtags', 'mentions'
    ]
    ordering = ['-posted_at']
    date_hierarchy = 'posted_at'


@admin.register(TrendingHashtag)
class TrendingHashtagAdmin(admin.ModelAdmin):
    """Admin for Trending Hashtags"""
    list_display = ['hashtag', 'mention_count', 'is_hazard_related', 'related_hazard_type', 'last_mentioned']
    list_filter = ['is_hazard_related', 'related_hazard_type']
    search_fields = ['hashtag']
    ordering = ['-mention_count']


@admin.register(SocialMediaHotspot)
class SocialMediaHotspotAdmin(admin.ModelAdmin):
    """Admin for Social Media Hotspots"""
    list_display = [
        'location_name', 'alert_level', 'risk_score',
        'post_count', 'urgent_post_count', 'detected_hazard',
        'is_active', 'verified_by_reports'
    ]
    list_filter = ['alert_level', 'detected_hazard', 'is_active', 'verified_by_reports']
    search_fields = ['location_name']
    ordering = ['-risk_score', '-last_updated']
    readonly_fields = ['first_detected', 'last_updated']
