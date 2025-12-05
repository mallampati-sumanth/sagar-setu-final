from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator


class Badge(models.Model):
    """Achievement badges that users can earn"""
    
    BADGE_TYPES = [
        ('milestone', 'Milestone Achievement'),
        ('special', 'Special Recognition'),
        ('seasonal', 'Seasonal Event'),
        ('rare', 'Rare Achievement'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    icon = models.CharField(max_length=50, help_text='Emoji or icon code for the badge')
    badge_type = models.CharField(max_length=20, choices=BADGE_TYPES)
    points_required = models.IntegerField(default=0, help_text='Points required to earn this badge')
    color = models.CharField(max_length=20, default='#3b82f6', help_text='Badge color (hex code)')
    is_active = models.BooleanField(default=True)
    
    # Achievement criteria
    reports_required = models.IntegerField(default=0, blank=True)
    accuracy_required = models.FloatField(default=0.0, blank=True)
    streak_required = models.IntegerField(default=0, blank=True)
    
    class Meta:
        db_table = 'rewards_badge'
        verbose_name = 'Badge'
        verbose_name_plural = 'Badges'
        ordering = ['-points_required', 'name']
    
    def __str__(self):
        return f"{self.icon} {self.name}"


class UserProfile(models.Model):
    """Extended user profile for gamification and rewards"""
    
    TRUST_LEVELS = [
        ('novice', 'Novice Reporter'),
        ('trusted', 'Trusted Reporter'),
        ('veteran', 'Veteran Reporter'),
        ('expert', 'Expert Reporter'),
        ('legend', 'Legendary Reporter'),
    ]
    
    SUBSIDY_TIERS = [
        ('none', 'Not Eligible'),
        ('bronze', 'Bronze Tier - 10% subsidy'),
        ('silver', 'Silver Tier - 25% subsidy'),
        ('gold', 'Gold Tier - 50% subsidy'),
        ('platinum', 'Platinum Tier - 75% subsidy'),
    ]
    
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    # Points and reputation
    total_points = models.IntegerField(default=0, help_text='Total points earned by user')
    available_points = models.IntegerField(default=0, help_text='Points available for redemption (not yet redeemed)')
    reputation_score = models.FloatField(
        default=0.0,
        help_text='Reputation score based on report accuracy (0-100)',
        validators=[MinValueValidator(0.0)]
    )
    trust_level = models.CharField(
        max_length=20,
        choices=TRUST_LEVELS,
        default='novice',
        help_text='Trust level based on performance'
    )
    
    # Activity metrics
    verified_reports = models.IntegerField(default=0, help_text='Number of reports verified as accurate')
    rejected_reports = models.IntegerField(default=0, help_text='Number of reports rejected or flagged as false')
    critical_alerts = models.IntegerField(default=0, help_text='Number of critical hazards reported')
    reports_with_evidence = models.IntegerField(default=0, help_text='Reports with photo/voice evidence')
    geotagged_reports = models.IntegerField(default=0, help_text='Reports with verified GPS location')
    
    # Streak tracking
    current_streak = models.IntegerField(default=0, help_text='Current consecutive days with verified reports')
    longest_streak = models.IntegerField(default=0, help_text='Longest streak ever achieved')
    last_report_date = models.DateField(null=True, blank=True, help_text='Date of last report submission')
    
    # Subsidy system
    subsidy_eligible = models.BooleanField(default=False, help_text='Eligible for government subsidies')
    subsidy_tier = models.CharField(
        max_length=20,
        choices=SUBSIDY_TIERS,
        default='none',
        help_text='Subsidy tier based on contribution'
    )
    total_subsidy_earned = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.0,
        help_text='Total subsidy amount earned (in INR)'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'rewards_user_profile'
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
        ordering = ['-reputation_score', '-total_points']
    
    def __str__(self):
        return f"{self.user.username} - {self.trust_level} ({self.total_points} pts)"


class RewardTransaction(models.Model):
    """Track all reward point transactions"""
    
    TRANSACTION_TYPES = [
        ('earn', 'Points Earned'),
        ('redeem', 'Points Redeemed'),
        ('bonus', 'Bonus Points'),
        ('penalty', 'Penalty Deduction'),
        ('subsidy', 'Subsidy Conversion'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transactions'
    )
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    points = models.IntegerField(help_text='Positive for earn, negative for spend')
    reason = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Optional links
    related_report = models.ForeignKey(
        'reports.Report',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reward_transactions'
    )
    related_badge = models.ForeignKey(
        'Badge',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Subsidy tracking
    subsidy_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.0,
        help_text='Subsidy amount if applicable (INR)'
    )
    
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'rewards_transaction'
        verbose_name = 'Reward Transaction'
        verbose_name_plural = 'Reward Transactions'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.transaction_type} ({self.points} pts)"


class UserBadge(models.Model):
    """Track badges earned by users"""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='badges'
    )
    badge = models.ForeignKey('Badge', on_delete=models.CASCADE)
    earned_at = models.DateTimeField(default=timezone.now)
    is_displayed = models.BooleanField(default=True, help_text='Show this badge on profile')
    
    class Meta:
        db_table = 'rewards_user_badge'
        verbose_name = 'User Badge'
        verbose_name_plural = 'User Badges'
        ordering = ['-earned_at']
        unique_together = [['user', 'badge']]
    
    def __str__(self):
        return f"{self.user.username} - {self.badge.name}"


class Leaderboard(models.Model):
    """Leaderboard entries for different time periods"""
    
    PERIOD_TYPES = [
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
        ('all_time', 'All Time'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='leaderboard_entries'
    )
    period_type = models.CharField(max_length=20, choices=PERIOD_TYPES)
    period_start = models.DateField()
    period_end = models.DateField()
    rank = models.IntegerField()
    points_earned = models.IntegerField()
    reports_verified = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'rewards_leaderboard'
        verbose_name = 'Leaderboard Entry'
        verbose_name_plural = 'Leaderboard Entries'
        ordering = ['period_type', 'rank']
        unique_together = [['user', 'period_type', 'period_start']]
    
    def __str__(self):
        return f"#{self.rank} {self.user.username} - {self.period_type}"
