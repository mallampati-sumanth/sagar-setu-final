from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class Sensor(models.Model):
    """IoT Sensor model for monitoring ocean conditions"""
    
    SENSOR_TYPES = [
        ('water_quality', 'Water Quality'),
        ('pollution_detection', 'Pollution Detection'),
        ('marine_life_monitor', 'Marine Life Monitor'),
        ('weather_station', 'Weather Station'),
        ('oil_spill_detector', 'Oil Spill Detector'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('maintenance_required', 'Maintenance Required'),
        ('offline', 'Offline'),
    ]
    
    id = models.CharField(
        max_length=20,
        primary_key=True,
        help_text='Unique sensor identifier (e.g., SENSOR-001)'
    )
    
    name = models.CharField(
        max_length=255,
        help_text='Human-readable sensor name'
    )
    
    sensor_type = models.CharField(
        max_length=30,
        choices=SENSOR_TYPES,
        help_text='Type of sensor and its monitoring purpose'
    )
    
    location = models.CharField(
        max_length=255,
        help_text='Physical location description'
    )
    
    latitude = models.FloatField(
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
        help_text='Latitude coordinate'
    )
    
    longitude = models.FloatField(
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
        help_text='Longitude coordinate'
    )
    
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='active',
        help_text='Current operational status'
    )
    
    last_reading = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Timestamp of last sensor reading'
    )
    
    battery_level = models.PositiveIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        default=100,
        help_text='Battery level percentage'
    )
    
    signal_strength = models.IntegerField(
        default=0,
        help_text='Signal strength in dBm'
    )
    
    installation_date = models.DateTimeField(
        default=timezone.now,
        help_text='Date when sensor was installed'
    )
    
    last_maintenance = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Date of last maintenance'
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text='Whether sensor is currently active'
    )
    
    class Meta:
        db_table = 'sensors_sensor'
        verbose_name = 'Sensor'
        verbose_name_plural = 'Sensors'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.id})"
    
    @property
    def coordinates(self):
        """Return coordinates as a dictionary"""
        return {'lat': self.latitude, 'lng': self.longitude}


class SensorReading(models.Model):
    """Individual sensor readings/measurements"""
    
    sensor = models.ForeignKey(
        Sensor,
        on_delete=models.CASCADE,
        related_name='readings',
        help_text='Sensor that took this reading'
    )
    
    timestamp = models.DateTimeField(
        default=timezone.now,
        help_text='When the reading was taken'
    )
    
    # Water Quality Parameters
    temperature = models.FloatField(
        null=True,
        blank=True,
        help_text='Water temperature in Celsius'
    )
    
    ph = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(14)],
        help_text='pH level of water'
    )
    
    dissolved_oxygen = models.FloatField(
        null=True,
        blank=True,
        help_text='Dissolved oxygen in mg/L'
    )
    
    turbidity = models.FloatField(
        null=True,
        blank=True,
        help_text='Water turbidity in NTU'
    )
    
    salinity = models.FloatField(
        null=True,
        blank=True,
        help_text='Water salinity in ppt'
    )
    
    # Pollution Parameters
    oil_concentration = models.FloatField(
        null=True,
        blank=True,
        help_text='Oil concentration in ppm'
    )
    
    plastic_debris_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='Count of plastic debris detected'
    )
    
    chemical_pollutants = models.JSONField(
        default=dict,
        blank=True,
        help_text='Various chemical pollutant measurements'
    )
    
    # Marine Life Parameters
    marine_life_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='Count of marine life detected'
    )
    
    species_detected = models.JSONField(
        default=list,
        blank=True,
        help_text='List of species detected'
    )
    
    # Weather Parameters
    wind_speed = models.FloatField(
        null=True,
        blank=True,
        help_text='Wind speed in m/s'
    )
    
    wind_direction = models.FloatField(
        null=True,
        blank=True,
        help_text='Wind direction in degrees'
    )
    
    wave_height = models.FloatField(
        null=True,
        blank=True,
        help_text='Wave height in meters'
    )
    
    atmospheric_pressure = models.FloatField(
        null=True,
        blank=True,
        help_text='Atmospheric pressure in hPa'
    )
    
    class Meta:
        db_table = 'sensors_reading'
        verbose_name = 'Sensor Reading'
        verbose_name_plural = 'Sensor Readings'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['sensor', '-timestamp']),
            models.Index(fields=['-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.sensor.name} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"
