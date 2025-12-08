from django.contrib import admin
from django.utils.html import format_html
from .models import Badge, UserProfile, RewardTransaction, UserBadge, Leaderboard
from ocean_hazard_platform.admin import admin_site


@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    """Admin interface for badges"""
    
    list_display = ('icon_display', 'name', 'badge_type', 'points_required', 'is_active', 'requirements')
    list_filter = ('badge_type', 'is_active')
    search_fields = ('name', 'description')
    ordering = ['-points_required']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'icon', 'badge_type', 'color', 'is_active')
        }),
        ('Point Requirements', {
            'fields': ('points_required',)
        }),
        ('Achievement Criteria', {
            'fields': ('reports_required', 'accuracy_required', 'streak_required'),
            'description': 'Additional requirements beyond points'
        }),
    )
    
    def icon_display(self, obj):
        return format_html(
            '<span style="font-size: 24px; color: {};">{}</span>',
            obj.color, obj.icon
        )
    icon_display.short_description = 'Icon'
    
    def requirements(self, obj):
        reqs = []
        if obj.reports_required:
            reqs.append(f"{obj.reports_required} reports")
        if obj.accuracy_required:
            reqs.append(f"{obj.accuracy_required}% accuracy")
        if obj.streak_required:
            reqs.append(f"{obj.streak_required} day streak")
        return ", ".join(reqs) if reqs else "Points only"
    requirements.short_description = 'Requirements'


class UserBadgeInline(admin.TabularInline):
    """Inline view of badges earned by a user."""
    model = UserBadge
    fk_name = "user"
    extra = 0
    readonly_fields = ('badge_display', 'earned_at')
    fields = ('badge_display', 'earned_at', 'is_displayed')
    ordering = ('-earned_at',)

    def badge_display(self, obj):
        return format_html(
            '<span style="font-size: 18px; color: {};">{} {}</span>',
            obj.badge.color, obj.badge.icon, obj.badge.name
        )
    badge_display.short_description = 'Badge'

    def has_add_permission(self, request, obj=None):
        return False

class RewardTransactionInline(admin.TabularInline):
    """Inline view of a user's reward transactions."""
    model = RewardTransaction
    fk_name = "user"
    extra = 0
    readonly_fields = ('created_at', 'transaction_type', 'points', 'reason', 'related_report', 'subsidy_amount')
    fields = ('created_at', 'transaction_type', 'points', 'reason', 'related_report', 'subsidy_amount')
    ordering = ('-created_at',)

    def has_add_permission(self, request, obj=None):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Admin interface for user profiles"""
    
    list_display = ('user', 'trust_level', 'total_points', 'reputation_score', 
                   'verified_reports', 'current_streak', 'subsidy_tier')
    list_filter = ('trust_level', 'subsidy_tier', 'subsidy_eligible')
    search_fields = ('user__username', 'user__email')
    ordering = ['-reputation_score', '-total_points']
    readonly_fields = ('created_at', 'updated_at', 'total_points', 'available_points', 'reputation_score', 'verified_reports', 'rejected_reports', 'critical_alerts', 'reports_with_evidence', 'geotagged_reports', 'current_streak', 'longest_streak', 'last_report_date', 'total_subsidy_earned')
    
    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('Points & Reputation', {
            'fields': ('total_points', 'available_points', 'reputation_score', 'trust_level')
        }),
        ('Activity Metrics', {
            'fields': ('verified_reports', 'rejected_reports', 'critical_alerts', 
                      'reports_with_evidence', 'geotagged_reports')
        }),
        ('Streak Tracking', {
            'fields': ('current_streak', 'longest_streak', 'last_report_date')
        }),
        ('Subsidy Information', {
            'fields': ('subsidy_eligible', 'subsidy_tier', 'total_subsidy_earned')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    inlines = [] # Inlines removed due to ForeignKey issue
    actions = ['redeem_points_for_subsidy']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')

    def redeem_points_for_subsidy(self, request, queryset):
        """Admin action to redeem 1000 points for a ₹100 subsidy."""
        redeemed_count = 0
        for profile in queryset:
            if profile.available_points >= 1000:
                # 1. Deduct points
                profile.available_points -= 1000
                profile.save()
                RewardTransaction.objects.create(
                    user=profile.user,
                    transaction_type='redeem',
                    points=-1000,
                    reason="Redeemed for subsidy",
                    description="Admin-initiated redemption."
                )

                # 2. Add subsidy
                subsidy_amount = 100.00
                profile.total_subsidy_earned += subsidy_amount
                profile.save()
                RewardTransaction.objects.create(
                    user=profile.user,
                    transaction_type='subsidy',
                    points=0,
                    subsidy_amount=subsidy_amount,
                    reason="Subsidy from point redemption",
                    description=f"Converted 1000 points to ₹{subsidy_amount}."
                )
                
                redeemed_count += 1
            else:
                self.message_user(request, f"User {profile.user.username} has insufficient points.", level='WARNING')
        
        if redeemed_count > 0:
            self.message_user(request, f"Successfully redeemed points for {redeemed_count} user(s).")

    redeem_points_for_subsidy.short_description = "Redeem 1000 points for ₹100 subsidy"



@admin.register(RewardTransaction)
class RewardTransactionAdmin(admin.ModelAdmin):
    """Admin interface for reward transactions"""
    
    list_display = ('user', 'transaction_type', 'points', 'reason', 'related_report', 
                   'subsidy_amount', 'created_at')
    list_filter = ('transaction_type', 'created_at')
    search_fields = ('user__username', 'reason', 'description')
    ordering = ['-created_at']
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Transaction Details', {
            'fields': ('user', 'transaction_type', 'points', 'reason', 'description')
        }),
        ('Related Items', {
            'fields': ('related_report', 'related_badge')
        }),
        ('Subsidy', {
            'fields': ('subsidy_amount',)
        }),
        ('Timestamp', {
            'fields': ('created_at',)
        }),
    )


@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    """Admin interface for user badges"""
    
    list_display = ('user', 'badge_display', 'earned_at', 'is_displayed')
    list_filter = ('badge', 'is_displayed', 'earned_at')
    search_fields = ('user__username', 'badge__name')
    ordering = ['-earned_at']
    readonly_fields = ('earned_at',)
    date_hierarchy = 'earned_at'
    
    def badge_display(self, obj):
        return format_html(
            '<span style="font-size: 18px; color: {};">{} {}</span>',
            obj.badge.color, obj.badge.icon, obj.badge.name
        )
    badge_display.short_description = 'Badge'


@admin.register(Leaderboard)
class LeaderboardAdmin(admin.ModelAdmin):
    """Admin interface for leaderboard"""
    
    list_display = ('rank', 'user', 'period_type', 'points_earned', 'reports_verified', 
                   'period_start', 'period_end')
    list_filter = ('period_type', 'period_start')
    search_fields = ('user__username',)
    ordering = ['period_type', 'rank']
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Ranking', {
            'fields': ('rank', 'user', 'period_type')
        }),
        ('Period', {
            'fields': ('period_start', 'period_end')
        }),
        ('Metrics', {
            'fields': ('points_earned', 'reports_verified')
        }),
        ('Timestamp', {
            'fields': ('created_at',)
        }),
    )


# Register with custom admin site
admin_site.register(Badge, BadgeAdmin)
admin_site.register(UserProfile, UserProfileAdmin)
admin_site.register(RewardTransaction, RewardTransactionAdmin)
admin_site.register(UserBadge, UserBadgeAdmin)
admin_site.register(Leaderboard, LeaderboardAdmin)
