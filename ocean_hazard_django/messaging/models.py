from django.db import models
from django.contrib.auth import get_user_model
from django.conf import settings
from django.utils import timezone
from django.core.validators import RegexValidator

class SMSReport(models.Model):
    """SMS reports from basic phone users"""
    
    STATUS_CHOICES = [
        ('received', 'Received'),
        ('processing', 'Processing'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    HAZARD_TYPE_CHOICES = [
        ('pollution', 'Water Pollution'),
        ('oil_spill', 'Oil Spill'),
        ('debris', 'Marine Debris'),
        ('dead_marine_life', 'Dead Marine Life'),
        ('coastal_erosion', 'Coastal Erosion'),
        ('high_waves', 'High Waves'),
        ('toxic_algae', 'Toxic Algae Bloom'),
        ('other', 'Other'),
    ]
    
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in format: '+999999999'. Up to 15 digits allowed."
    )
    
    # Basic Information
    phone_number = models.CharField(validators=[phone_regex], max_length=17)
    sender_name = models.CharField(max_length=100, blank=True)
    message_text = models.TextField(help_text="Original SMS message received")
    received_at = models.DateTimeField(default=timezone.now)
    
    # Parsed Information
    hazard_type = models.CharField(max_length=20, choices=HAZARD_TYPE_CHOICES, blank=True, null=True)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='medium')
    location = models.CharField(max_length=255, blank=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    description = models.TextField(blank=True)
    
    # Admin Processing
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='received')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    admin_notes = models.TextField(blank=True)
    
    # Auto-generated Report ID
    report_id = models.CharField(max_length=50, unique=True, blank=True)
    
    class Meta:
        db_table = 'messaging_sms_report'
        verbose_name = 'SMS Report'
        verbose_name_plural = 'SMS Reports'
        ordering = ['-received_at']
    
    def save(self, *args, **kwargs):
        if not self.report_id:
            # Generate unique report ID
            import uuid
            self.report_id = f"SMS-{str(uuid.uuid4())[:8].upper()}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"SMS Report {self.report_id} from {self.phone_number}"


class VoiceCallReport(models.Model):
    """Voice call reports with audio recordings"""
    
    STATUS_CHOICES = [
        ('received', 'Received'),
        ('transcribed', 'Transcribed'),
        ('processing', 'Processing'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    HAZARD_TYPE_CHOICES = [
        ('pollution', 'Water Pollution'),
        ('oil_spill', 'Oil Spill'),
        ('debris', 'Marine Debris'),
        ('dead_marine_life', 'Dead Marine Life'),
        ('coastal_erosion', 'Coastal Erosion'),
        ('high_waves', 'High Waves'),
        ('toxic_algae', 'Toxic Algae Bloom'),
        ('other', 'Other'),
    ]
    
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in format: '+999999999'. Up to 15 digits allowed."
    )
    
    # Basic Information
    phone_number = models.CharField(validators=[phone_regex], max_length=17)
    caller_name = models.CharField(max_length=100, blank=True)
    call_duration = models.DurationField(help_text="Duration of the call")
    received_at = models.DateTimeField(default=timezone.now)
    
    # Twilio Integration Fields
    call_sid = models.CharField(max_length=100, blank=True, null=True, help_text='Twilio Call SID for tracking')
    recording_url = models.URLField(blank=True, null=True, help_text='Twilio recording URL')
    local_audio_file = models.CharField(max_length=255, blank=True, null=True, help_text='Local path to downloaded audio file')
    
    # Audio Recording
    audio_file = models.FileField(
        upload_to='voice_reports/%Y/%m/%d/',
        help_text='Audio recording of the voice report',
        blank=True,
        null=True
    )
    audio_transcription = models.TextField(
        blank=True,
        help_text='Text transcription of the audio (auto-generated or manual)'
    )
    transcription_confidence = models.FloatField(
        blank=True, null=True,
        help_text='Confidence score of auto-transcription (0.0-1.0)'
    )
    
    # Parsed Information from Call
    hazard_type = models.CharField(max_length=20, choices=HAZARD_TYPE_CHOICES, blank=True, null=True)
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='medium')
    location = models.CharField(max_length=255, blank=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    description = models.TextField(blank=True)
    
    # Language Detection
    detected_language = models.CharField(max_length=10, blank=True)
    
    # Admin Processing
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='received')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    admin_notes = models.TextField(blank=True)
    
    # Auto-generated Report ID
    report_id = models.CharField(max_length=50, unique=True, blank=True)
    
    class Meta:
        db_table = 'messaging_voice_report'
        verbose_name = 'Voice Call Report'
        verbose_name_plural = 'Voice Call Reports'
        ordering = ['-received_at']
    
    def save(self, *args, **kwargs):
        if not self.report_id:
            # Generate unique report ID
            import uuid
            self.report_id = f"VOICE-{str(uuid.uuid4())[:8].upper()}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Voice Report {self.report_id} from {self.phone_number}"


class MessageTemplate(models.Model):
    """Templates for SMS response messages"""
    
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('hi', 'Hindi'),
        ('te', 'Telugu'),
        ('ta', 'Tamil'),
        ('bn', 'Bengali'),
        ('mr', 'Marathi'),
    ]
    
    MESSAGE_TYPE_CHOICES = [
        ('welcome', 'Welcome Message'),
        ('format_guide', 'Format Guide'),
        ('confirmation', 'Report Confirmation'),
        ('approval', 'Report Approved'),
        ('rejection', 'Report Rejected'),
        ('error', 'Error Message'),
    ]
    
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPE_CHOICES)
    language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES)
    template_text = models.TextField(help_text="Use {variables} for dynamic content")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'messaging_template'
        verbose_name = 'Message Template'
        verbose_name_plural = 'Message Templates'
        unique_together = ['message_type', 'language']
        ordering = ['message_type', 'language']
    
    def __str__(self):
        return f"{self.get_message_type_display()} - {self.get_language_display()}"


class SMSConfiguration(models.Model):
    """Configuration for SMS service integration"""
    
    SERVICE_PROVIDER_CHOICES = [
        ('msg91', 'MSG91 (Indian - Recommended)'),
        ('twilio', 'Twilio (International)'),
        ('textlocal', 'TextLocal (Indian)'),
        ('gupshup', 'Gupshup'),
        ('other', 'Other'),
    ]
    
    provider = models.CharField(max_length=20, choices=SERVICE_PROVIDER_CHOICES, default='msg91')
    api_key = models.CharField(max_length=255, help_text="MSG91 Auth Key / Twilio Account SID / API Key")
    sender_id = models.CharField(max_length=20, help_text="Sender ID (6 chars for MSG91) or From Number")
    webhook_url = models.URLField(blank=True, help_text="ngrok URL (update when ngrok restarts): https://xxxxx.ngrok-free.app/messaging/sms/webhook/")
    
    # Phone number for receiving reports
    report_phone_number = models.CharField(
        max_length=17,
        help_text="Your Indian number from MSG91 (10-digit: 9876543210) or international format"
    )
    
    # Auto-reply settings
    auto_reply_enabled = models.BooleanField(default=True)
    daily_sms_limit = models.IntegerField(default=1000, help_text="Daily SMS sending limit")
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'messaging_sms_config'
        verbose_name = 'SMS Configuration'
        verbose_name_plural = 'SMS Configurations'
    
    def __str__(self):
        return f"SMS Config - {self.get_provider_display()}"


class iVoiceConfiguration(models.Model):
    """Configuration for voice call service integration"""
    
    SERVICE_PROVIDER_CHOICES = [
        ('twilio', 'Twilio Voice'),
        ('exotel', 'Exotel'),
        ('knowlarity', 'Knowlarity'),
        ('other', 'Other'),
    ]
    
    provider = models.CharField(max_length=20, choices=SERVICE_PROVIDER_CHOICES, default='twilio')
    api_key = models.CharField(max_length=255, help_text="Voice Service API Key")
    
    # Phone number for receiving voice reports
    report_phone_number = models.CharField(
        max_length=17,
        help_text="Phone number where users can call to report hazards"
    )
    
    # Recording settings
    max_recording_duration = models.IntegerField(default=300, help_text="Max recording duration in seconds")
    auto_transcription_enabled = models.BooleanField(default=True)
    
    # Supported languages for transcription
    supported_languages = models.JSONField(
        default=list,
        help_text="List of language codes supported for transcription"
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'messaging_voice_config'
        verbose_name = 'Voice Configuration'
        verbose_name_plural = 'Voice Configurations'
    
    def __str__(self):
        return f"Voice Config - {self.get_provider_display()}"