from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User
from ocean_hazard_platform.admin import admin_site


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    """Custom admin for User model"""
    
    list_display = ('username', 'email', 'full_name', 'user_type', 'status', 'verified', 
                   'reports_submitted', 'is_staff', 'date_joined')
    list_filter = ('user_type', 'status', 'verified', 'is_staff', 'is_superuser', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'location')
    ordering = ('-date_joined',)
    filter_horizontal = ('groups', 'user_permissions')
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Profile Information', {
            'fields': ('user_type', 'location', 'phone_number', 'bio', 'profile_picture')
        }),
        ('Account Status', {
            'fields': ('status', 'verified', 'reports_submitted', 'last_active')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Profile Information', {
            'fields': ('user_type', 'location', 'phone_number', 'bio')
        }),
    )
    
    readonly_fields = ('date_joined', 'last_login', 'last_active', 'reports_submitted')
    
    actions = ['mark_verified', 'mark_unverified', 'activate_users', 'deactivate_users']
    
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
