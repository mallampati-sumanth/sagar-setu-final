from django.db import models
from django.utils import timezone
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

# Import community validation models
from .models_community_validation import CommunityValidation, CommunityVote


class Report(models.Model):
    """Hazard reports submitted by users or detected by sensors"""
    
    REPORT_TYPES = [
        # Natural Ocean Hazards
        ('tsunami', 'Tsunami'),
        ('cyclone', 'Cyclone'),
        ('storm_surge', 'Storm Surge'),
        ('flood', 'Coastal Flooding'),
        ('high_waves', 'High Waves/Rough Seas'),
        ('rip_current', 'Rip Current'),
        ('coastal_erosion', 'Coastal Erosion'),
        ('sea_level_rise', 'Sea Level Rise'),
        
        # Marine Pollution
        ('oil_spill', 'Oil Spill'),
        ('plastic_debris', 'Plastic Debris/Marine Debris'),
        ('chemical_pollution', 'Chemical Pollution'),
        ('sewage_discharge', 'Sewage Discharge'),
        ('water_contamination', 'Water Contamination'),
        ('toxic_waste', 'Toxic Waste Dumping'),
        
        # Marine Life Issues
        ('marine_life_distress', 'Marine Life Distress'),
        ('dead_marine_life', 'Dead Marine Life/Fish Kill'),
        ('algae_bloom', 'Algae Bloom/Red Tide'),
        ('jellyfish_outbreak', 'Jellyfish Outbreak'),
        ('coral_bleaching', 'Coral Bleaching'),
        
        # Human Activities
        ('illegal_fishing', 'Illegal Fishing'),
        ('ship_accident', 'Ship Accident/Maritime Incident'),
        ('beach_closure', 'Beach Closure'),
        ('underwater_explosion', 'Underwater Explosion'),
        
        # Other
        ('other', 'Other Ocean Hazard'),
    ]
    
    SEVERITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('under_review', 'Under Review'),
        ('verified', 'Verified'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
        ('duplicate', 'Duplicate'),
    ]
    
    REPORTER_TYPES = [
        ('citizen', 'Citizen Reporter'),
        ('sensor', 'Environmental Sensor'),
        ('official', 'Government Official'),
        ('researcher', 'Marine Researcher'),
    ]
    
    id = models.CharField(
        max_length=20,
        primary_key=True,
        help_text='Unique report identifier (e.g., RPT-001)'
    )
    
    report_type = models.CharField(
        max_length=30,
        choices=REPORT_TYPES,
        help_text='Type of environmental hazard reported'
    )
    
    title = models.CharField(
        max_length=255,
        help_text='Brief title of the report'
    )
    
    description = models.TextField(
        help_text='Detailed description of the hazard'
    )
    
    location = models.CharField(
        max_length=255,
        help_text='Location where hazard was observed'
    )
    
    latitude = models.FloatField(
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
        help_text='Latitude coordinate'
    )
    
    longitude = models.FloatField(
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
        help_text='Longitude coordinate'
    )
    
    severity = models.CharField(
        max_length=20,
        choices=SEVERITY_LEVELS,
        default='medium',
        help_text='Severity level of the hazard'
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text='Current status of the report'
    )
    
    # Reporter Information
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='submitted_reports',
        help_text='User who submitted the report'
    )
    
    reporter_name = models.CharField(
        max_length=255,
        blank=True,
        help_text='Name of the person reporting (for anonymous reports)'
    )
    
    reporter_email = models.EmailField(
        blank=True,
        help_text='Contact email of the reporter'
    )
    
    reporter_type = models.CharField(
        max_length=20,
        choices=REPORTER_TYPES,
        default='citizen',
        help_text='Type of reporter'
    )
    
    # Timestamps
    date_reported = models.DateTimeField(
        default=timezone.now,
        help_text='When the report was submitted'
    )
    
    date_verified = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When the report was verified'
    )
    
    date_resolved = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When the issue was resolved'
    )
    
    # Verification
    verified = models.BooleanField(
        default=False,
        help_text='Whether the report has been verified'
    )
    
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_reports',
        help_text='Admin/official who verified the report'
    )
    
    # Additional Information
    estimated_area = models.FloatField(
        null=True,
        blank=True,
        help_text='Estimated affected area in square kilometers'
    )
    
    estimated_impact = models.TextField(
        blank=True,
        help_text='Estimated environmental impact'
    )
    
    actions_taken = models.TextField(
        blank=True,
        help_text='Actions taken to address the issue'
    )
    
    priority_score = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Priority score for handling (0-100)'
    )
    
    # Telegram Integration
    telegram_submission_id = models.UUIDField(
        null=True,
        blank=True,
        unique=True,
        help_text='UUID of the source Telegram submission'
    )
    
    # Voice Recording
    voice_recording = models.FileField(
        upload_to='voice_reports/',
        null=True,
        blank=True,
        help_text='Voice recording submitted with the report'
    )
    
    voice_recording_url = models.URLField(
        max_length=500,
        null=True,
        blank=True,
        help_text='URL to Twilio voice recording'
    )
    
    class Meta:
        db_table = 'reports_report'
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'
        ordering = ['-date_reported']
        indexes = [
            models.Index(fields=['report_type', '-date_reported']),
            models.Index(fields=['status', '-date_reported']),
            models.Index(fields=['severity', '-date_reported']),
        ]
    
    def __str__(self):
        return f"{self.id} - {self.get_report_type_display()}"
    
    @property
    def coordinates(self):
        """Return coordinates as a dictionary"""
        return {'lat': self.latitude, 'lng': self.longitude}
    
    def mark_verified(self, verified_by_user):
        """Mark report as verified"""
        self.verified = True
        self.status = 'verified'
        self.verified_by = verified_by_user
        self.date_verified = timezone.now()
        self.save()
    
    def mark_resolved(self):
        """Mark report as resolved"""
        self.status = 'resolved'
        self.date_resolved = timezone.now()
        self.save()


class ReportImage(models.Model):
    """Images attached to reports"""
    
    report = models.ForeignKey(
        Report,
        on_delete=models.CASCADE,
        related_name='images',
        help_text='Report this image belongs to'
    )
    
    image = models.ImageField(
        upload_to='report_images/',
        help_text='Image file'
    )
    
    caption = models.CharField(
        max_length=255,
        blank=True,
        help_text='Optional caption for the image'
    )
    
    uploaded_at = models.DateTimeField(
        default=timezone.now,
        help_text='When the image was uploaded'
    )
    
    # Geotagging information extracted from image EXIF data
    gps_latitude = models.FloatField(
        null=True,
        blank=True,
        help_text='GPS latitude from image EXIF data'
    )
    
    gps_longitude = models.FloatField(
        null=True,
        blank=True,
        help_text='GPS longitude from image EXIF data'
    )
    
    gps_timestamp = models.DateTimeField(
        null=True,
        blank=True,
        help_text='GPS timestamp from image EXIF data'
    )
    
    camera_make = models.CharField(
        max_length=100,
        blank=True,
        help_text='Camera make from EXIF data'
    )
    
    camera_model = models.CharField(
        max_length=100,
        blank=True,
        help_text='Camera model from EXIF data'
    )
    
    # ML Image Classification Fields
    is_ai_generated = models.BooleanField(
        default=False,
        help_text='Whether image is AI-generated (detected by ML)'
    )
    
    ai_confidence = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Confidence score for AI detection (0-100%)'
    )
    
    detected_hazard_type = models.CharField(
        max_length=30,
        blank=True,
        null=True,
        help_text='Hazard type detected by ML classification'
    )
    
    hazard_confidence = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Confidence score for hazard detection (0-100%)'
    )
    
    ml_severity = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text='Severity detected by ML (low/medium/high/critical)'
    )
    
    ml_description = models.TextField(
        blank=True,
        help_text='ML-generated description of the image'
    )
    
    ml_analysis = models.TextField(
        blank=True,
        help_text='Detailed ML analysis'
    )
    
    classification_completed = models.BooleanField(
        default=False,
        help_text='Whether ML classification has been performed'
    )
    
    classified_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When ML classification was performed'
    )
    
    class Meta:
        db_table = 'reports_image'
        verbose_name = 'Report Image'
        verbose_name_plural = 'Report Images'
        ordering = ['uploaded_at']
    
    def __str__(self):
        return f"Image for {self.report.id}"
    
    def classify_image(self):
        """Classify image using FREE multi-provider vision APIs with automatic fallback"""
        from django.utils import timezone
        
        try:
            # Use multi-provider free classifier (auto-fallback between HF, Together, Groq)
            from .free_vision_classifier import FreeVisionClassifier
            classifier = FreeVisionClassifier()
            text_hint = " ".join(filter(None, [self.caption, getattr(self.report, 'title', None)]))
            result = classifier.analyze_image(self.image.path, text_hint=text_hint)
            
            # Update model fields
            self.is_ai_generated = result['is_ai_generated']
            self.ai_confidence = result['ai_confidence']
            self.detected_hazard_type = result['hazard_type']
            self.hazard_confidence = result['hazard_confidence']
            self.ml_severity = result['severity']
            self.ml_description = result['description']
            self.ml_analysis = result['analysis']
            self.classification_completed = True
            self.classified_at = timezone.now()
            self.save()
            
            return result
        except Exception as e:
            print(f"Classification error: {e}")
            return None


class ReportComment(models.Model):
    """Comments and updates on reports"""
    
    report = models.ForeignKey(
        Report,
        on_delete=models.CASCADE,
        related_name='comments',
        help_text='Report this comment belongs to'
    )
    
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        help_text='User who wrote the comment'
    )
    
    content = models.TextField(
        help_text='Comment content'
    )
    
    created_at = models.DateTimeField(
        default=timezone.now,
        help_text='When the comment was created'
    )
    
    is_internal = models.BooleanField(
        default=False,
        help_text='Whether this is an internal comment (not visible to public)'
    )
    
    class Meta:
        db_table = 'reports_comment'
        verbose_name = 'Report Comment'
        verbose_name_plural = 'Report Comments'
        ordering = ['created_at']
    
    def __str__(self):
        return f"Comment on {self.report.id} by {self.author.username}"


class HardwareDeviceReport(models.Model):
    """Reports submitted from IoT hardware devices by people WITHOUT mobile phones"""
    
    HAZARD_TYPES = [
        ('cyclone', 'Cyclone'),
        ('tsunami', 'Tsunami'),
        ('storm', 'Storm Surge'),
        ('flood', 'Coastal Flooding'),
        ('pollution', 'Oil Spill/Pollution'),
        ('accident', 'Ship Accident'),
        ('erosion', 'Coastal Erosion'),
        ('jellyfish', 'Jellyfish Outbreak'),
        ('debris', 'Marine Debris'),
        ('emergency', 'General Emergency'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('false_alarm', 'False Alarm'),
    ]
    
    # Device Information
    device_id = models.CharField(
        max_length=50,
        help_text='Unique device identifier (e.g., IR_REMOTE_001, ESP8266_KEYPAD_002)'
    )
    
    device_type = models.CharField(
        max_length=50,
        default='ESP8266',
        help_text='Type of hardware device (ESP8266, ESP32, Arduino, etc.)'
    )
    
    # Alert Information
    hazard_type = models.CharField(
        max_length=20,
        choices=HAZARD_TYPES,
        help_text='Type of hazard reported via button press'
    )
    
    hazard_code = models.CharField(
        max_length=2,
        blank=True,
        help_text='Button code pressed (1-9)'
    )
    
    # Location
    latitude = models.FloatField(
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
        help_text='Device GPS latitude'
    )
    
    longitude = models.FloatField(
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
        help_text='Device GPS longitude'
    )
    
    location_name = models.CharField(
        max_length=255,
        blank=True,
        help_text='Human-readable location (e.g., Visakhapatnam Beach)'
    )
    
    # Timestamps
    alert_time = models.DateTimeField(
        default=timezone.now,
        help_text='When the alert was sent from device'
    )
    
    received_time = models.DateTimeField(
        auto_now_add=True,
        help_text='When the server received the alert'
    )
    
    # Verification
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text='Current status of the hardware report'
    )
    
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_hardware_reports',
        help_text='Admin who verified this report'
    )
    
    verified_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When the report was verified'
    )
    
    admin_notes = models.TextField(
        blank=True,
        help_text='Internal notes from admin review'
    )
    
    # Device Reliability Tracking
    device_reliability_score = models.IntegerField(
        default=100,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Reliability score of this device (0-100)'
    )
    
    # LED Confirmation (if device sent confirmation)
    led_pattern_confirmed = models.BooleanField(
        default=False,
        help_text='Whether device confirmed LED pattern was shown'
    )
    
    buzzer_confirmed = models.BooleanField(
        default=False,
        help_text='Whether device confirmed buzzer was activated'
    )
    
    class Meta:
        db_table = 'reports_hardware_device'
        verbose_name = 'Hardware Device Report'
        verbose_name_plural = 'Hardware Device Reports (No Mobile Phone)'
        ordering = ['-alert_time']
    
    def __str__(self):
        return f"{self.device_id} - {self.get_hazard_type_display()} at {self.alert_time.strftime('%H:%M:%S')}"
    
    def approve(self, admin_user):
        """Approve this hardware report"""
        self.status = 'verified'
        self.verified_by = admin_user
        self.verified_at = timezone.now()
        self.save()
        
        # Optionally create a regular Report for public display
        Report.objects.create(
            report_type='other',
            title=f"🚨 Hardware Alert: {self.get_hazard_type_display()}",
            description=f"Emergency alert from IoT device {self.device_id}. Location: {self.location_name or 'Unknown'}",
            location=self.location_name or f"GPS: {self.latitude}, {self.longitude}",
            latitude=self.latitude,
            longitude=self.longitude,
            severity='critical',
            status='verified',
            verified=True,
            reporter_type='sensor',
            verified_by=admin_user,
            date_verified=timezone.now()
        )
    
    def reject(self, admin_user, reason=''):
        """Reject this hardware report"""
        self.status = 'rejected'
        self.verified_by = admin_user
        self.verified_at = timezone.now()
        if reason:
            self.admin_notes = reason
        self.save()
        
        # Reduce device reliability score
        self.device_reliability_score = max(0, self.device_reliability_score - 10)
        self.save()

