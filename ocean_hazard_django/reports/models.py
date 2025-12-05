from django.db import models
from django.utils import timezone
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class Report(models.Model):
    """Hazard reports submitted by users or detected by sensors"""
    
    REPORT_TYPES = [
        ('oil_spill', 'Oil Spill'),
        ('plastic_debris', 'Plastic Debris'),
        ('chemical_pollution', 'Chemical Pollution'),
        ('marine_life_distress', 'Marine Life Distress'),
        ('illegal_fishing', 'Illegal Fishing'),
        ('coastal_erosion', 'Coastal Erosion'),
        ('algae_bloom', 'Algae Bloom'),
        ('water_contamination', 'Water Contamination'),
        ('other', 'Other'),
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
    
    class Meta:
        db_table = 'reports_image'
        verbose_name = 'Report Image'
        verbose_name_plural = 'Report Images'
        ordering = ['uploaded_at']
    
    def __str__(self):
        return f"Image for {self.report.id}"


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
