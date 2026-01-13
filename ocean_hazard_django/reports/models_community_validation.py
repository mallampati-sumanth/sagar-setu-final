"""
Community Validation Models
Allows nearby users to validate reports within a time window
"""

from django.db import models
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
from math import radians, cos, sin, asin, sqrt


class CommunityValidation(models.Model):
    """
    Community validation settings for reports
    Tracks validation window and voting statistics
    """
    
    report = models.OneToOneField(
        'Report',
        on_delete=models.CASCADE,
        related_name='community_validation',
        help_text='Report being validated'
    )
    
    # Validation window settings
    validation_start_time = models.DateTimeField(
        auto_now_add=True,
        help_text='When validation period started'
    )
    
    validation_duration_hours = models.PositiveIntegerField(
        default=1,
        help_text='Duration of validation window in hours (default: 1 hour)'
    )
    
    validation_radius_km = models.FloatField(
        default=5.0,
        help_text='Radius in kilometers for nearby users to vote (default: 5km)'
    )
    
    # Voting statistics
    upvotes_count = models.PositiveIntegerField(
        default=0,
        help_text='Number of users who confirmed the report'
    )
    
    downvotes_count = models.PositiveIntegerField(
        default=0,
        help_text='Number of users who disputed the report'
    )
    
    # Validation status
    is_validation_active = models.BooleanField(
        default=True,
        help_text='Whether validation window is still open'
    )
    
    validation_closed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When validation window was closed'
    )
    
    # Admin decision
    admin_reviewed = models.BooleanField(
        default=False,
        help_text='Whether admin has reviewed the community votes'
    )
    
    admin_decision = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('approved', 'Approved - Report Valid'),
            ('rejected', 'Rejected - Report Invalid'),
            ('needs_investigation', 'Needs Investigation'),
        ],
        default='pending',
        help_text='Admin decision based on community votes'
    )
    
    admin_notes = models.TextField(
        blank=True,
        help_text='Admin notes on the decision'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'reports_community_validation'
        verbose_name = 'Community Validation'
        verbose_name_plural = 'Community Validations'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Validation for {self.report.id} - ↑{self.upvotes_count} ↓{self.downvotes_count}"
    
    @property
    def validation_end_time(self):
        """Calculate when validation window ends"""
        return self.validation_start_time + timedelta(hours=self.validation_duration_hours)
    
    @property
    def time_remaining(self):
        """Get time remaining in validation window"""
        if not self.is_validation_active:
            return timedelta(0)
        
        remaining = self.validation_end_time - timezone.now()
        return remaining if remaining.total_seconds() > 0 else timedelta(0)
    
    @property
    def is_expired(self):
        """Check if validation window has expired"""
        return timezone.now() >= self.validation_end_time
    
    @property
    def total_votes(self):
        """Total number of votes received"""
        return self.upvotes_count + self.downvotes_count
    
    @property
    def confidence_score(self):
        """Calculate confidence score (0-100) based on votes"""
        if self.total_votes == 0:
            return 50  # Neutral score when no votes
        
        # Calculate percentage of upvotes
        upvote_ratio = (self.upvotes_count / self.total_votes) * 100
        
        # Weight by total votes (more votes = more confidence)
        vote_weight = min(self.total_votes / 10, 1.0)  # Max weight at 10 votes
        
        # Base score from upvote ratio, adjusted by vote weight
        score = upvote_ratio * vote_weight + 50 * (1 - vote_weight)
        
        return round(score, 1)
    
    @property
    def validation_status_display(self):
        """Human-readable validation status"""
        if not self.is_validation_active:
            return "Closed"
        elif self.is_expired:
            return "Expired - Awaiting Admin Review"
        else:
            hours = int(self.time_remaining.total_seconds() // 3600)
            minutes = int((self.time_remaining.total_seconds() % 3600) // 60)
            return f"Active - {hours}h {minutes}m remaining"
    
    def close_validation(self):
        """Close the validation window"""
        self.is_validation_active = False
        self.validation_closed_at = timezone.now()
        self.save()
    
    def check_and_auto_close(self):
        """Automatically close validation if time expired"""
        if self.is_validation_active and self.is_expired:
            self.close_validation()
            return True
        return False


class CommunityVote(models.Model):
    """
    Individual votes from community members
    """
    
    VOTE_CHOICES = [
        ('upvote', 'Confirm - Report is Accurate'),
        ('downvote', 'Dispute - Report is Inaccurate'),
    ]
    
    validation = models.ForeignKey(
        CommunityValidation,
        on_delete=models.CASCADE,
        related_name='votes',
        help_text='Community validation this vote belongs to'
    )
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='community_votes',
        help_text='User who voted'
    )
    
    vote_type = models.CharField(
        max_length=10,
        choices=VOTE_CHOICES,
        help_text='Type of vote (upvote/downvote)'
    )
    
    # User location at time of voting
    user_latitude = models.FloatField(
        help_text='User latitude at time of vote'
    )
    
    user_longitude = models.FloatField(
        help_text='User longitude at time of vote'
    )
    
    distance_from_report_km = models.FloatField(
        help_text='Distance from report location in kilometers'
    )
    
    # Optional feedback
    comment = models.TextField(
        blank=True,
        help_text='Optional comment from voter'
    )
    
    # Metadata
    voted_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text='IP address for fraud prevention'
    )
    
    class Meta:
        db_table = 'reports_community_vote'
        verbose_name = 'Community Vote'
        verbose_name_plural = 'Community Votes'
        ordering = ['-voted_at']
        unique_together = [['validation', 'user']]  # One vote per user per report
        indexes = [
            models.Index(fields=['validation', 'vote_type']),
            models.Index(fields=['user', '-voted_at']),
        ]
    
    def __str__(self):
        vote_icon = "👍" if self.vote_type == 'upvote' else "👎"
        return f"{vote_icon} {self.user.username} on {self.validation.report.id}"
    
    @staticmethod
    def calculate_distance(lat1, lon1, lat2, lon2):
        """
        Calculate distance between two points using Haversine formula
        Returns distance in kilometers
        """
        # Convert decimal degrees to radians
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        
        # Radius of Earth in kilometers
        r = 6371
        
        return c * r
    
    def save(self, *args, **kwargs):
        """Calculate distance before saving"""
        if not self.distance_from_report_km:
            report = self.validation.report
            self.distance_from_report_km = self.calculate_distance(
                self.user_latitude,
                self.user_longitude,
                report.latitude,
                report.longitude
            )
        
        super().save(*args, **kwargs)
        
        # Update vote counts in validation
        self.validation.upvotes_count = self.validation.votes.filter(vote_type='upvote').count()
        self.validation.downvotes_count = self.validation.votes.filter(vote_type='downvote').count()
        self.validation.save()
