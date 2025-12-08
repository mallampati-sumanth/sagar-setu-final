from django.db import models
from django.contrib.auth import get_user_model
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import uuid

User = get_user_model()


class TelegramUser(models.Model):
    """Model to store registered Telegram users"""
    REGISTRATION_STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('suspended', 'Suspended'),
    ]
    
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('hi', 'Hindi'),
        ('te', 'Telugu'),
        ('ta', 'Tamil'),
        ('bn', 'Bengali'),
        ('mr', 'Marathi'),
    ]
    
    telegram_id = models.BigIntegerField(unique=True, help_text="Telegram user ID")
    telegram_username = models.CharField(max_length=100, blank=True, null=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True, null=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    preferred_language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default='en', help_text="User's preferred language")
    
    # Registration details
    registration_status = models.CharField(max_length=20, choices=REGISTRATION_STATUS_CHOICES, default='pending')
    registration_date = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_telegram_users')
    approval_date = models.DateTimeField(null=True, blank=True)
    
    # Location and organization details
    organization = models.CharField(max_length=200, blank=True, null=True, help_text="User's organization/department")
    designation = models.CharField(max_length=100, blank=True, null=True)
    location = models.CharField(max_length=200, blank=True, null=True, help_text="User's primary location")
    
    # Activity tracking
    is_active = models.BooleanField(default=True)
    last_activity = models.DateTimeField(null=True, blank=True)
    total_images_submitted = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'chatbot_telegram_users'
        verbose_name = 'Telegram User'
        verbose_name_plural = 'Telegram Users'
        ordering = ['-registration_date']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name or ''} (@{self.telegram_username or self.telegram_id})"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name or ''}".strip()
    
    def approve_registration(self, admin_user):
        """Approve user registration"""
        self.registration_status = 'approved'
        self.approved_by = admin_user
        self.approval_date = timezone.now()
        self.save()
    
    def reject_registration(self):
        """Reject user registration"""
        self.registration_status = 'rejected'
        self.save()


class ImageSubmission(models.Model):
    """Model to store image submissions from Telegram users"""
    PROCESSING_STATUS_CHOICES = [
        ('received', 'Received'),
        ('processing', 'Processing'),
        ('processed', 'Processed'),
        ('error', 'Error'),
        ('flagged', 'Flagged for Review'),
    ]
    
    HAZARD_TYPE_CHOICES = [
        ('cyclone', 'Cyclone'),
        ('tsunami', 'Tsunami'),
        ('flood', 'Coastal Flooding'),
        ('erosion', 'Coastal Erosion'),
        ('pollution', 'Ocean Pollution'),
        ('oil_spill', 'Oil Spill'),
        ('algae_bloom', 'Algae Bloom'),
        ('other', 'Other'),
    ]
    
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    # Basic information
    submission_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    telegram_user = models.ForeignKey(TelegramUser, on_delete=models.CASCADE, related_name='image_submissions')
    submission_time = models.DateTimeField(auto_now_add=True)
    
    # Image and prompt data
    image = models.ImageField(upload_to='telegram_images/%Y/%m/%d/', help_text="Image submitted by user")
    user_prompt = models.TextField(help_text="User's description/prompt about the image")
    telegram_message_id = models.BigIntegerField(help_text="Telegram message ID for reference")
    
    # Geolocation data
    latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    location_accuracy = models.FloatField(null=True, blank=True, help_text="GPS accuracy in meters")
    address = models.TextField(blank=True, null=True, help_text="Reverse geocoded address")
    
    # EXIF and metadata
    exif_data = models.JSONField(blank=True, null=True, help_text="EXIF data from image")
    image_metadata = models.JSONField(blank=True, null=True, help_text="Additional image metadata")
    
    # Processing and classification
    processing_status = models.CharField(max_length=20, choices=PROCESSING_STATUS_CHOICES, default='received')
    hazard_type = models.CharField(max_length=20, choices=HAZARD_TYPE_CHOICES, blank=True, null=True)
    severity_level = models.CharField(max_length=20, choices=SEVERITY_CHOICES, blank=True, null=True)
    ai_analysis = models.TextField(blank=True, null=True, help_text="AI-generated analysis of the image")
    
    # Admin review
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_submissions')
    review_date = models.DateTimeField(null=True, blank=True)
    admin_notes = models.TextField(blank=True, null=True, help_text="Admin notes and observations")
    is_valid = models.BooleanField(default=True, help_text="Whether the submission is valid")
    
    # Action tracking
    alert_generated = models.BooleanField(default=False, help_text="Whether an alert was generated from this submission")
    follow_up_required = models.BooleanField(default=False, help_text="Whether follow-up action is required")
    
    class Meta:
        db_table = 'chatbot_image_submissions'
        verbose_name = 'Image Submission'
        verbose_name_plural = 'Image Submissions'
        ordering = ['-submission_time']
        indexes = [
            models.Index(fields=['submission_time']),
            models.Index(fields=['latitude', 'longitude']),
            models.Index(fields=['hazard_type']),
            models.Index(fields=['processing_status']),
        ]
    
    def __str__(self):
        return f"Submission {self.submission_id} by {self.telegram_user.get_full_name()}"
    
    def get_location_display(self):
        """Get formatted location display"""
        if self.latitude and self.longitude:
            return f"{self.latitude:.6f}, {self.longitude:.6f}"
        return "No location data"
    
    def mark_processed(self, admin_user=None):
        """Mark submission as processed"""
        self.processing_status = 'processed'
        if admin_user:
            self.reviewed_by = admin_user
            self.review_date = timezone.now()
        self.save()
    
    def generate_alert(self):
        """Generate alert from this submission if applicable"""
        if self.severity_level in ['high', 'critical'] and not self.alert_generated:
            # Logic to generate alert
            self.alert_generated = True
            self.save()
            return True
        return False


class ChatbotInteraction(models.Model):
    """Model to track chatbot interactions and conversations"""
    INTERACTION_TYPE_CHOICES = [
        ('registration', 'User Registration'),
        ('image_submission', 'Image Submission'),
        ('query', 'General Query'),
        ('help', 'Help Request'),
        ('error', 'Error/Issue'),
    ]
    
    telegram_user = models.ForeignKey(TelegramUser, on_delete=models.CASCADE, related_name='interactions')
    interaction_type = models.CharField(max_length=20, choices=INTERACTION_TYPE_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    # Message data
    user_message = models.TextField(help_text="User's message to bot")
    bot_response = models.TextField(help_text="Bot's response to user")
    telegram_message_id = models.BigIntegerField(null=True, blank=True)
    
    # Context data
    context_data = models.JSONField(blank=True, null=True, help_text="Additional context data")
    session_id = models.CharField(max_length=100, blank=True, null=True, help_text="Conversation session ID")
    
    class Meta:
        db_table = 'chatbot_interactions'
        verbose_name = 'Chatbot Interaction'
        verbose_name_plural = 'Chatbot Interactions'
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.interaction_type} - {self.telegram_user.get_full_name()} at {self.timestamp}"


class BotConfiguration(models.Model):
    """Model to store bot configuration and settings"""
    bot_token = models.CharField(max_length=200, help_text="Telegram Bot Token")
    bot_username = models.CharField(max_length=100, help_text="Bot username")
    
    # Feature flags
    registration_open = models.BooleanField(default=True, help_text="Whether new user registration is open")
    auto_approval = models.BooleanField(default=False, help_text="Auto-approve new registrations")
    require_location = models.BooleanField(default=True, help_text="Require location data with images")
    
    # Limits and quotas
    daily_submission_limit = models.IntegerField(default=10, help_text="Daily submission limit per user")
    max_image_size_mb = models.IntegerField(default=10, help_text="Maximum image size in MB")
    
    # Notification settings
    admin_notification_chat_id = models.BigIntegerField(null=True, blank=True, help_text="Admin chat ID for notifications")
    enable_alerts = models.BooleanField(default=True, help_text="Enable alert notifications")
    
    # Messages and responses
    welcome_message = models.TextField(default="Welcome to Ocean Hazard Monitoring Bot! Please register to start submitting reports.")
    help_message = models.TextField(default="Send geotagged images with descriptions of coastal hazards you observe.")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'chatbot_configuration'
        verbose_name = 'Bot Configuration'
        verbose_name_plural = 'Bot Configurations'
    
    def __str__(self):
        return f"Bot Config - {self.bot_username}"
    
    def save(self, *args, **kwargs):
        # Ensure only one active configuration exists
        if self.is_active:
            BotConfiguration.objects.filter(is_active=True).update(is_active=False)
        super().save(*args, **kwargs)


class OfflineQueue(models.Model):
    """Queue for storing submissions when server is unreachable"""
    QUEUE_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('synced', 'Synced'),
        ('failed', 'Failed'),
    ]
    
    SOURCE_CHOICES = [
        ('telegram', 'Telegram Bot'),
        ('sms', 'SMS'),
        ('pwa', 'PWA Offline'),
        ('ussd', 'USSD'),
    ]
    
    queue_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, primary_key=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES)
    status = models.CharField(max_length=20, choices=QUEUE_STATUS_CHOICES, default='pending')
    
    # Submission data (stored as JSON)
    submission_data = models.JSONField(help_text="Complete submission data in JSON format")
    
    # User information
    user_identifier = models.CharField(max_length=200, help_text="Phone number, Telegram ID, or user ID")
    user_name = models.CharField(max_length=200, blank=True, null=True)
    
    # Retry tracking
    retry_count = models.IntegerField(default=0)
    last_retry = models.DateTimeField(null=True, blank=True)
    next_retry = models.DateTimeField(null=True, blank=True)
    max_retries = models.IntegerField(default=10)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    synced_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, null=True)
    
    class Meta:
        db_table = 'chatbot_offline_queue'
        verbose_name = 'Offline Queue Item'
        verbose_name_plural = 'Offline Queue Items'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'next_retry']),
            models.Index(fields=['source', 'status']),
        ]
    
    def __str__(self):
        return f"{self.source} - {self.queue_id} ({self.status})"
    
    def mark_synced(self):
        """Mark item as successfully synced"""
        self.status = 'synced'
        self.synced_at = timezone.now()
        self.save()
    
    def mark_failed(self, error_msg):
        """Mark item as failed"""
        self.retry_count += 1
        if self.retry_count >= self.max_retries:
            self.status = 'failed'
        else:
            # Exponential backoff: 5min, 10min, 20min, 40min, etc.
            backoff_minutes = 5 * (2 ** min(self.retry_count - 1, 4))
            self.next_retry = timezone.now() + timedelta(minutes=backoff_minutes)
        self.error_message = error_msg
        self.last_retry = timezone.now()
        self.save()


class SMSReport(models.Model):
    """Model to store hazard reports received via SMS"""
    HAZARD_TYPE_CHOICES = [
        ('cyclone', 'Cyclone'),
        ('tsunami', 'Tsunami'),
        ('flood', 'Coastal Flooding'),
        ('erosion', 'Coastal Erosion'),
        ('pollution', 'Ocean Pollution'),
        ('oil_spill', 'Oil Spill'),
        ('algae_bloom', 'Algae Bloom'),
        ('other', 'Other'),
    ]
    
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    STATUS_CHOICES = [
        ('received', 'Received'),
        ('parsed', 'Parsed'),
        ('processed', 'Processed'),
        ('error', 'Error'),
    ]
    
    # SMS information
    sms_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, primary_key=True)
    phone_number = models.CharField(max_length=20, help_text="Sender's phone number")
    raw_message = models.TextField(help_text="Original SMS text")
    received_at = models.DateTimeField(auto_now_add=True)
    
    # Parsed data
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='received')
    hazard_type = models.CharField(max_length=20, choices=HAZARD_TYPE_CHOICES, blank=True, null=True)
    location_text = models.CharField(max_length=500, blank=True, null=True, help_text="Location mentioned in SMS")
    description = models.TextField(blank=True, null=True)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='medium')
    
    # Geolocation (if parsed from location text)
    latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    
    # Processing
    parsed_data = models.JSONField(blank=True, null=True, help_text="Parsed SMS data")
    error_message = models.TextField(blank=True, null=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    # Link to Report (if converted)
    report = models.ForeignKey('reports.Report', on_delete=models.SET_NULL, null=True, blank=True, related_name='sms_reports')
    
    class Meta:
        db_table = 'chatbot_sms_reports'
        verbose_name = 'SMS Report'
        verbose_name_plural = 'SMS Reports'
        ordering = ['-received_at']
        indexes = [
            models.Index(fields=['phone_number', 'received_at']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"SMS from {self.phone_number} - {self.hazard_type or 'Unknown'}"