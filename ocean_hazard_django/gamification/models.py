# Gamification models (placeholder)
from django.db import models
from users.models import User


class UserPoints(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='user_points')
    points = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gamification_userpoints'
        verbose_name = 'User Points'
        verbose_name_plural = 'User Points'

    def __str__(self):
        return f"{self.user.username} - {self.points} points"


class Badge(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(default='')
    icon = models.ImageField(upload_to='badges/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'gamification_badge'
        verbose_name = 'Badge'
        verbose_name_plural = 'Badges'

    def __str__(self):
        return self.name


class UserBadge(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_badges')
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE)
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'gamification_userbadge'
        unique_together = ('user', 'badge')
        verbose_name = 'User Badge'
        verbose_name_plural = 'User Badges'

    def __str__(self):
        return f"{self.user.username} - {self.badge.name}"


class PointTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('earned', 'Earned'),
        ('spent', 'Spent'),
        ('redeemed', 'Redeemed'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='point_transactions')
    points = models.IntegerField()
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    description = models.TextField(default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'gamification_pointtransaction'
        ordering = ['-created_at']
        verbose_name = 'Point Transaction'
        verbose_name_plural = 'Point Transactions'

    def __str__(self):
        return f"{self.user.username} - {self.points} ({self.transaction_type})"


class Leaderboard(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='leaderboard')
    rank = models.IntegerField()
    total_points = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'gamification_leaderboard'
        ordering = ['rank']
        unique_together = ('user', 'rank')
        verbose_name = 'Leaderboard'
        verbose_name_plural = 'Leaderboards'

    def __str__(self):
        return f"#{self.rank} - {self.user.username}"


class Reward(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(default='')
    points_cost = models.IntegerField(default=100)
    available_quantity = models.IntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'gamification_reward'
        verbose_name = 'Reward'
        verbose_name_plural = 'Rewards'

    def __str__(self):
        return f"{self.name} ({self.points_cost} points)"


class RewardRedemption(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reward_redemptions')
    reward = models.ForeignKey(Reward, on_delete=models.CASCADE)
    points_used = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    requested_at = models.DateTimeField(auto_now_add=True)
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_redemptions')
    processed_at = models.DateTimeField(null=True, blank=True)
    reason = models.TextField(blank=True)

    class Meta:
        db_table = 'gamification_rewardredemption'
        ordering = ['-requested_at']
        verbose_name = 'Reward Redemption'
        verbose_name_plural = 'Reward Redemptions'

    def __str__(self):
        return f"{self.user.username} - {self.reward.name} ({self.status})"
