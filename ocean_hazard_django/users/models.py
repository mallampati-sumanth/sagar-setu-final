from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """Custom user model for Ocean Hazard Platform"""
    
    USER_TYPES = [
        ('citizen', 'Citizen Reporter'),
        ('researcher', 'Marine Researcher'),
        ('official', 'Government Official'),
        ('admin', 'System Administrator'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
    ]
    
    user_type = models.CharField(
        max_length=20,
        choices=USER_TYPES,
        default='citizen',
        help_text='Role of the user in the system'
    )
    
    location = models.CharField(
        max_length=255,
        blank=True,
        help_text='User location (e.g., Mumbai, Maharashtra)'
    )
    
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        help_text='Contact phone number'
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active',
        help_text='Current status of the user account'
    )
    
    verified = models.BooleanField(
        default=False,
        help_text='Whether the user is verified by administrators'
    )
    
    reports_submitted = models.PositiveIntegerField(
        default=0,
        help_text='Total number of reports submitted by user'
    )
    
    join_date = models.DateTimeField(
        default=timezone.now,
        help_text='Date when user joined the platform'
    )
    
    last_active = models.DateTimeField(
        auto_now=True,
        help_text='Last time user was active'
    )
    
    bio = models.TextField(
        blank=True,
        max_length=500,
        help_text='User biography or description'
    )
    
    profile_picture = models.ImageField(
        upload_to='profile_pics/',
        blank=True,
        null=True,
        help_text='User profile picture'
    )
    
    aadhar_number = models.CharField(
        max_length=12,
        blank=True,
        help_text='Aadhar card number (12 digits) for verification'
    )
    
    aadhar_photo = models.ImageField(
        upload_to='aadhar_documents/%Y/%m/%d/',
        blank=True,
        null=True,
        help_text='Aadhar card photo for identity verification'
    )
    
    class Meta:
        db_table = 'users_user'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-date_joined']
    
    def __str__(self):
        return f"{self.username} ({self.get_user_type_display()})"
    
    @property
    def full_name(self):
        """Return user's full name"""
        return f"{self.first_name} {self.last_name}".strip() or self.username
    
    def increment_reports_count(self):
        """Increment the reports submitted count"""
        self.reports_submitted += 1
        self.save(update_fields=['reports_submitted'])
