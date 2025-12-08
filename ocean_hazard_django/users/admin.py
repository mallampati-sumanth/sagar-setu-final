from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import User
from ocean_hazard_platform.admin import admin_site


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    """Custom admin for User model"""
    
    list_display = ('username', 'email', 'full_name', 'user_type', 'status', 'verified', 
                   'reports_submitted', 'is_staff', 'date_joined', 'aadhar_status')
    list_filter = ('user_type', 'status', 'verified', 'is_staff', 'is_superuser', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'location', 'aadhar_number')
    ordering = ('-date_joined',)
    filter_horizontal = ('groups', 'user_permissions')
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Profile Information', {
            'fields': ('user_type', 'location', 'phone_number', 'bio', 'profile_picture')
        }),
        ('Identity Verification', {
            'fields': ('aadhar_number', 'aadhar_photo', 'aadhar_preview'),
            'description': 'Aadhar card details for user verification'
        }),
        ('Account Status', {
            'fields': ('status', 'verified', 'reports_submitted', 'last_active')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Profile Information', {
            'fields': ('user_type', 'location', 'phone_number', 'bio', 'aadhar_number', 'aadhar_photo')
        }),
    )
    
    readonly_fields = ('date_joined', 'last_login', 'last_active', 'reports_submitted', 'aadhar_preview')
    
    actions = ['mark_verified', 'mark_unverified', 'activate_users', 'deactivate_users']
    
    def aadhar_status(self, obj):
        """Display Aadhar verification status"""
        if obj.aadhar_number and obj.aadhar_photo:
            return format_html('<span style="color: #28a745; font-weight: bold;">✓ Complete</span>')
        elif obj.aadhar_number:
            return format_html('<span style="color: #ffc107; font-weight: bold;">⚠ Partial</span>')
        return format_html('<span style="color: #6c757d;">- Not Provided</span>')
    aadhar_status.short_description = 'Aadhar Status'
    
    def aadhar_preview(self, obj):
        """Display Aadhar photo preview"""
        if obj.aadhar_photo:
            return format_html(
                '<div style="background: #f8f9fa; padding: 15px; border-radius: 8px; border: 1px solid #dee2e6;">'
                '<div style="margin-bottom: 10px;"><strong>Aadhar Number:</strong> {}</div>'
                '<div style="margin-bottom: 10px;"><strong>Aadhar Document:</strong></div>'
                '<img src="{}" style="max-width: 400px; max-height: 300px; border: 2px solid #dee2e6; border-radius: 5px; display: block; margin-bottom: 10px;">'
                '<a href="{}" target="_blank" style="color: #007bff; text-decoration: none;">📥 Download Full Size</a>'
                '</div>',
                obj.aadhar_number or 'Not provided',
                obj.aadhar_photo.url,
                obj.aadhar_photo.url
            )
        return format_html('<span style="color: #6c757d;">No Aadhar document uploaded</span>')
    aadhar_preview.short_description = 'Aadhar Document Preview'
    
    def mark_verified(self, request, queryset):
        count = queryset.update(verified=True)
        self.message_user(request, f'{count} users marked as verified.')
    mark_verified.short_description = 'Mark selected users as verified'
    
    def mark_unverified(self, request, queryset):
        count = queryset.update(verified=False)
        self.message_user(request, f'{count} users marked as unverified.')
    mark_unverified.short_description = 'Mark selected users as unverified'
    
    def activate_users(self, request, queryset):
        count = queryset.update(status='active')
        self.message_user(request, f'{count} users activated.')
    activate_users.short_description = 'Activate selected users'
    
    def deactivate_users(self, request, queryset):
        count = queryset.update(status='inactive')
        self.message_user(request, f'{count} users deactivated.')
    deactivate_users.short_description = 'Deactivate selected users'


# Register with custom admin site
admin_site.register(User, CustomUserAdmin)
