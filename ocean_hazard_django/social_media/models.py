from django.db import models
from django.utils import timezone


class SocialMediaPost(models.Model):
    """Model to store social media posts about ocean hazards"""
    
    PLATFORM_CHOICES = [
        ('twitter', 'Twitter/X'),
        ('facebook', 'Facebook'),
        ('instagram', 'Instagram'),
        ('youtube', 'YouTube'),
    ]
    
    SENTIMENT_CHOICES = [
        ('positive', 'Positive'),
        ('neutral', 'Neutral'),
        ('negative', 'Negative'),
        ('urgent', 'Urgent/Emergency'),
    ]
    
    # Basic Info
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    post_id = models.CharField(max_length=255, unique=True, help_text='Unique ID from platform')
    post_url = models.URLField(help_text='URL to the original post')
    
    # Content
    text_content = models.TextField(help_text='Post text content')
    author_name = models.CharField(max_length=255)
    author_username = models.CharField(max_length=255)
    author_followers = models.IntegerField(default=0)
    
    # Timestamps
    posted_at = models.DateTimeField(help_text='When post was published')
    scraped_at = models.DateTimeField(default=timezone.now, help_text='When we scraped it')
    
    # Engagement
    likes_count = models.IntegerField(default=0)
    shares_count = models.IntegerField(default=0)
    comments_count = models.IntegerField(default=0)
    
    # Analysis
    sentiment = models.CharField(max_length=20, choices=SENTIMENT_CHOICES, blank=True, null=True)
    sentiment_score = models.FloatField(null=True, blank=True, help_text='Score from -1 to 1')
    is_urgent = models.BooleanField(default=False, help_text='Contains urgent keywords')
    is_fake_news = models.BooleanField(default=False, help_text='Detected as fake news')
    fake_news_confidence = models.FloatField(null=True, blank=True)
    
    # Location
    location_mentioned = models.CharField(max_length=255, blank=True, null=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    
    # Hazard Detection
    detected_hazard_type = models.CharField(max_length=50, blank=True, null=True)
    hazard_confidence = models.FloatField(null=True, blank=True)
    
    # Keywords
    extracted_keywords = models.JSONField(default=list, blank=True)
    hashtags = models.JSONField(default=list, blank=True)
    mentions = models.JSONField(default=list, blank=True)
    
    # Language
    language = models.CharField(max_length=10, default='en')
    translated_text = models.TextField(blank=True, null=True)
    
    # Processing
    is_processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'social_media_posts'
        verbose_name = 'Social Media Post'
        verbose_name_plural = 'Social Media Posts'
        ordering = ['-posted_at']
        indexes = [
            models.Index(fields=['-posted_at']),
            models.Index(fields=['platform', '-posted_at']),
            models.Index(fields=['sentiment']),
            models.Index(fields=['is_urgent']),
        ]
    
    def __str__(self):
        return f"{self.platform} - {self.author_username} - {self.posted_at}"


class TrendingHashtag(models.Model):
    """Track trending hashtags related to ocean hazards"""
    
    hashtag = models.CharField(max_length=255, unique=True)
    mention_count = models.IntegerField(default=0)
    last_mentioned = models.DateTimeField(auto_now=True)
    is_hazard_related = models.BooleanField(default=True)
    related_hazard_type = models.CharField(max_length=50, blank=True, null=True)
    
    class Meta:
        db_table = 'trending_hashtags'
        verbose_name = 'Trending Hashtag'
        verbose_name_plural = 'Trending Hashtags'
        ordering = ['-mention_count']
    
    def __str__(self):
        return f"#{self.hashtag} ({self.mention_count})"


class SocialMediaHotspot(models.Model):
    """Hotspots generated from social media activity"""
    
    ALERT_LEVEL_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    # Location
    location_name = models.CharField(max_length=255)
    latitude = models.FloatField()
    longitude = models.FloatField()
    radius_km = models.FloatField(default=10.0)
    
    # Activity
    post_count = models.IntegerField(default=0)
    urgent_post_count = models.IntegerField(default=0)
    alert_level = models.CharField(max_length=20, choices=ALERT_LEVEL_CHOICES, default='low')
    
    # Hazard Info
    detected_hazard = models.CharField(max_length=50, blank=True, null=True)
    risk_score = models.IntegerField(default=0, help_text='0-100 scale')
    
    # Timestamps
    first_detected = models.DateTimeField(default=timezone.now)
    last_updated = models.DateTimeField(auto_now=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    verified_by_reports = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'social_media_hotspots'
        verbose_name = 'Social Media Hotspot'
        verbose_name_plural = 'Social Media Hotspots'
        ordering = ['-risk_score', '-last_updated']
    
    def __str__(self):
        return f"{self.location_name} - {self.alert_level} ({self.post_count} posts)"
