from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import TelegramUser, ImageSubmission, ChatbotInteraction, BotConfiguration
from ocean_hazard_platform.admin import admin_site

# Telegram admin functionality disabled per user request
# @admin.register(TelegramUser)
class TelegramUserAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'telegram_username', 'registration_status', 'organization', 'total_images_submitted', 'registration_date', 'last_activity']
    list_filter = ['registration_status', 'is_active', 'registration_date', 'organization']
    search_fields = ['first_name', 'last_name', 'telegram_username', 'organization']
    readonly_fields = ['telegram_id', 'registration_date', 'total_images_submitted', 'last_activity']
    
    fieldsets = (
        ('Telegram Information', {
            'fields': ('telegram_id', 'telegram_username', 'first_name', 'last_name', 'phone_number')
        }),
        ('Registration Details', {
            'fields': ('registration_status', 'registration_date', 'approved_by', 'approval_date')
        }),
        ('Organization Details', {
            'fields': ('organization', 'designation', 'location')
        }),
        ('Activity Tracking', {
            'fields': ('is_active', 'last_activity', 'total_images_submitted')
        }),
    )
    
    actions = ['approve_users', 'reject_users', 'suspend_users']
    
    def approve_users(self, request, queryset):
        for user in queryset.filter(registration_status='pending'):
            user.approve_registration(request.user)
        self.message_user(request, f"Approved {queryset.count()} users.")
    approve_users.short_description = "Approve selected users"
    
    def reject_users(self, request, queryset):
        queryset.update(registration_status='rejected')
        self.message_user(request, f"Rejected {queryset.count()} users.")
    reject_users.short_description = "Reject selected users"
    
    def suspend_users(self, request, queryset):
        queryset.update(registration_status='suspended', is_active=False)
        self.message_user(request, f"Suspended {queryset.count()} users.")
    suspend_users.short_description = "Suspend selected users"


# @admin.register(ImageSubmission)
class ImageSubmissionAdmin(admin.ModelAdmin):
    list_display = ['submission_id', 'telegram_user', 'get_image_thumbnail', 'hazard_type', 'severity_level', 'processing_status', 'submission_time', 'get_location']
    list_filter = ['processing_status', 'hazard_type', 'severity_level', 'submission_time', 'alert_generated', 'is_valid']
    search_fields = ['telegram_user__first_name', 'telegram_user__last_name', 'user_prompt', 'admin_notes']
    readonly_fields = ['submission_id', 'submission_time', 'telegram_message_id', 'exif_data', 'image_metadata', 'get_image_preview', 'get_location_map']
    
    fieldsets = (
        ('Submission Details', {
            'fields': ('submission_id', 'telegram_user', 'submission_time', 'telegram_message_id')
        }),
        ('Content', {
            'fields': ('get_image_preview', 'image', 'user_prompt')
        }),
        ('Location Data', {
            'fields': ('latitude', 'longitude', 'location_accuracy', 'address', 'get_location_map')
        }),
        ('Classification', {
            'fields': ('processing_status', 'hazard_type', 'severity_level', 'ai_analysis')
        }),
        ('Review & Actions', {
            'fields': ('reviewed_by', 'review_date', 'admin_notes', 'is_valid', 'alert_generated', 'follow_up_required')
        }),
        ('Technical Data', {
            'fields': ('exif_data', 'image_metadata'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_processed', 'generate_alerts', 'flag_for_review']
    
    def get_image_thumbnail(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width: 50px; height: 50px; object-fit: cover; border-radius: 4px;" />', obj.image.url)
        return "No Image"
    get_image_thumbnail.short_description = "Preview"
    
    def get_image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-width: 400px; max-height: 300px; border-radius: 8px;" />', obj.image.url)
        return "No Image"
    get_image_preview.short_description = "Image Preview"
    
    def get_location(self, obj):
        return obj.get_location_display()
    get_location.short_description = "Location"
    
    def get_location_map(self, obj):
        if obj.latitude and obj.longitude:
            map_url = f"https://www.google.com/maps/@{obj.latitude},{obj.longitude},15z"
            return format_html('<a href="{}" target="_blank">View on Google Maps</a>', map_url)
        return "No location data"
    get_location_map.short_description = "Map View"
    
    def mark_as_processed(self, request, queryset):
        for submission in queryset:
            submission.mark_processed(request.user)
        self.message_user(request, f"Marked {queryset.count()} submissions as processed.")
    mark_as_processed.short_description = "Mark as processed"
    
    def generate_alerts(self, request, queryset):
        alert_count = 0
        for submission in queryset:
            if submission.generate_alert():
                alert_count += 1
        self.message_user(request, f"Generated {alert_count} alerts from {queryset.count()} submissions.")
    generate_alerts.short_description = "Generate alerts"
    
    def flag_for_review(self, request, queryset):
        queryset.update(processing_status='flagged')
        self.message_user(request, f"Flagged {queryset.count()} submissions for review.")
    flag_for_review.short_description = "Flag for review"


# @admin.register(ChatbotInteraction)
class ChatbotInteractionAdmin(admin.ModelAdmin):
    list_display = ['telegram_user', 'interaction_type', 'timestamp', 'get_user_message_preview']
    list_filter = ['interaction_type', 'timestamp']
    search_fields = ['telegram_user__first_name', 'telegram_user__last_name', 'user_message', 'bot_response']
    readonly_fields = ['timestamp', 'telegram_message_id']
    
    fieldsets = (
        ('Interaction Details', {
            'fields': ('telegram_user', 'interaction_type', 'timestamp', 'session_id')
        }),
        ('Messages', {
            'fields': ('user_message', 'bot_response', 'telegram_message_id')
        }),
        ('Context', {
            'fields': ('context_data',),
            'classes': ('collapse',)
        }),
    )
    
    def get_user_message_preview(self, obj):
        return obj.user_message[:50] + "..." if len(obj.user_message) > 50 else obj.user_message
    get_user_message_preview.short_description = "Message Preview"


# @admin.register(BotConfiguration)
class BotConfigurationAdmin(admin.ModelAdmin):
    list_display = ['bot_username', 'is_active', 'registration_open', 'auto_approval', 'daily_submission_limit', 'updated_at']
    list_filter = ['is_active', 'registration_open', 'auto_approval', 'enable_alerts']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Bot Settings', {
            'fields': ('bot_token', 'bot_username', 'is_active')
        }),
        ('Registration Settings', {
            'fields': ('registration_open', 'auto_approval', 'require_location')
        }),
        ('Limits & Quotas', {
            'fields': ('daily_submission_limit', 'max_image_size_mb')
        }),
        ('Notifications', {
            'fields': ('admin_notification_chat_id', 'enable_alerts')
        }),
        ('Messages', {
            'fields': ('welcome_message', 'help_message')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def has_add_permission(self, request):
        # Only allow one active configuration
        return not BotConfiguration.objects.filter(is_active=True).exists()


# Custom admin site configuration - Ocean Hazard Monitoring System
admin.site.site_header = "Sagar Setu - Ocean Hazard Monitoring System"
admin.site.site_title = "Ocean Hazard Admin"
admin.site.index_title = "Ocean Hazard Management Dashboard"

# Register with custom admin site
admin_site.register(TelegramUser, TelegramUserAdmin)
admin_site.register(ImageSubmission, ImageSubmissionAdmin)
admin_site.register(ChatbotInteraction, ChatbotInteractionAdmin)
admin_site.register(BotConfiguration, BotConfigurationAdmin)
