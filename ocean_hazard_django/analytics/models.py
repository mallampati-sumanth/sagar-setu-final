from django.db import models
from django.utils import timezone
from django.conf import settings


class DashboardMetric(models.Model):
    """Store dashboard metrics and KPIs"""
    
    METRIC_TYPES = [
        ('total_reports', 'Total Reports'),
        ('active_sensors', 'Active Sensors'),
        ('critical_alerts', 'Critical Alerts'),
        ('resolved_issues', 'Resolved Issues'),
        ('user_registrations', 'User Registrations'),
        ('sensor_readings', 'Sensor Readings'),
        ('water_quality_avg', 'Average Water Quality'),
        ('pollution_incidents', 'Pollution Incidents'),
    ]
    
    metric_type = models.CharField(
        max_length=50,
        choices=METRIC_TYPES,
        help_text='Type of metric being tracked'
    )
    
    value = models.FloatField(
        help_text='Numeric value of the metric'
    )
    
    unit = models.CharField(
        max_length=20,
        blank=True,
        help_text='Unit of measurement (e.g., count, %, mg/L)'
    )
    
    date = models.DateField(
        default=timezone.now,
        help_text='Date for which this metric applies'
    )
    
    location = models.CharField(
        max_length=255,
        blank=True,
        help_text='Geographic location (optional)'
    )
    
    created_at = models.DateTimeField(
        default=timezone.now,
        help_text='When this metric was recorded'
    )
    
    class Meta:
        db_table = 'analytics_metric'
        verbose_name = 'Dashboard Metric'
        verbose_name_plural = 'Dashboard Metrics'
        ordering = ['-date', 'metric_type']
        unique_together = ['metric_type', 'date', 'location']
        indexes = [
            models.Index(fields=['metric_type', '-date']),
            models.Index(fields=['-date']),
        ]
    
    def __str__(self):
        return f"{self.get_metric_type_display()}: {self.value} ({self.date})"


class AlertSummary(models.Model):
    """Summary of alerts and hazards by region and time"""
    
    ALERT_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    region = models.CharField(
        max_length=255,
        help_text='Geographic region (e.g., Mumbai Coast, Chennai Marina)'
    )
    
    alert_level = models.CharField(
        max_length=20,
        choices=ALERT_LEVELS,
        help_text='Overall alert level for the region'
    )
    
    hazard_count = models.PositiveIntegerField(
        default=0,
        help_text='Number of active hazards in this region'
    )
    
    critical_incidents = models.PositiveIntegerField(
        default=0,
        help_text='Number of critical incidents'
    )
    
    date = models.DateField(
        default=timezone.now,
        help_text='Date for this summary'
    )
    
    last_updated = models.DateTimeField(
        auto_now=True,
        help_text='Last time this summary was updated'
    )
    
    # Specific hazard type counts
    oil_spills = models.PositiveIntegerField(default=0)
    plastic_debris = models.PositiveIntegerField(default=0)
    chemical_pollution = models.PositiveIntegerField(default=0)
    marine_distress = models.PositiveIntegerField(default=0)
    
    class Meta:
        db_table = 'analytics_alert_summary'
        verbose_name = 'Alert Summary'
        verbose_name_plural = 'Alert Summaries'
        ordering = ['-date', 'region']
        unique_together = ['region', 'date']
    
    def __str__(self):
        return f"{self.region} - {self.get_alert_level_display()} ({self.date})"


class WaterQualityTrend(models.Model):
    """Track water quality trends over time"""
    
    location = models.CharField(
        max_length=255,
        help_text='Monitoring location'
    )
    
    date = models.DateField(
        help_text='Date of the measurement'
    )
    
    # Average water quality parameters for the day
    avg_temperature = models.FloatField(
        null=True,
        blank=True,
        help_text='Average temperature in Celsius'
    )
    
    avg_ph = models.FloatField(
        null=True,
        blank=True,
        help_text='Average pH level'
    )
    
    avg_dissolved_oxygen = models.FloatField(
        null=True,
        blank=True,
        help_text='Average dissolved oxygen in mg/L'
    )
    
    avg_turbidity = models.FloatField(
        null=True,
        blank=True,
        help_text='Average turbidity in NTU'
    )
    
    avg_salinity = models.FloatField(
        null=True,
        blank=True,
        help_text='Average salinity in ppt'
    )
    
    # Quality indicators
    quality_index = models.FloatField(
        null=True,
        blank=True,
        help_text='Overall water quality index (0-100)'
    )
    
    quality_status = models.CharField(
        max_length=20,
        choices=[
            ('excellent', 'Excellent'),
            ('good', 'Good'),
            ('fair', 'Fair'),
            ('poor', 'Poor'),
            ('very_poor', 'Very Poor'),
        ],
        default='good',
        help_text='Overall quality status'
    )
    
    sample_count = models.PositiveIntegerField(
        default=1,
        help_text='Number of samples used for this average'
    )
    
    created_at = models.DateTimeField(
        default=timezone.now,
        help_text='When this trend data was calculated'
    )
    
    class Meta:
        db_table = 'analytics_water_quality_trend'
        verbose_name = 'Water Quality Trend'
        verbose_name_plural = 'Water Quality Trends'
        ordering = ['-date', 'location']
        unique_together = ['location', 'date']
        indexes = [
            models.Index(fields=['location', '-date']),
            models.Index(fields=['-date']),
        ]
    
    def __str__(self):
        return f"{self.location} - {self.quality_status} ({self.date})"


class UserActivityLog(models.Model):
    """Track user activities for analytics"""
    
    ACTIVITY_TYPES = [
        ('login', 'User Login'),
        ('report_submit', 'Report Submitted'),
        ('report_verify', 'Report Verified'),
        ('sensor_view', 'Sensor Data Viewed'),
        ('dashboard_view', 'Dashboard Viewed'),
        ('profile_update', 'Profile Updated'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='activity_logs',
        help_text='User who performed the activity'
    )
    
    activity_type = models.CharField(
        max_length=30,
        choices=ACTIVITY_TYPES,
        help_text='Type of activity performed'
    )
    
    description = models.CharField(
        max_length=255,
        blank=True,
        help_text='Additional description of the activity'
    )
    
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text='IP address from which activity was performed'
    )
    
    user_agent = models.TextField(
        blank=True,
        help_text='User agent string'
    )
    
    timestamp = models.DateTimeField(
        default=timezone.now,
        help_text='When the activity occurred'
    )
    
    # Optional related objects
    related_report_id = models.CharField(
        max_length=20,
        blank=True,
        help_text='Related report ID (if applicable)'
    )
    
    related_sensor_id = models.CharField(
        max_length=20,
        blank=True,
        help_text='Related sensor ID (if applicable)'
    )
    
    class Meta:
        db_table = 'analytics_user_activity'
        verbose_name = 'User Activity Log'
        verbose_name_plural = 'User Activity Logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['activity_type', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.get_activity_type_display()} ({self.timestamp.strftime('%Y-%m-%d %H:%M')})"
