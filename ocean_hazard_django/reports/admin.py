from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import Report, ReportImage, ReportComment
from ocean_hazard_platform.admin import admin_site
from rewards.utils import award_points_for_verified_report

# Import ML-powered admin
from .admin_ml import EnhancedMLReportAdmin


class ReportImageInline(admin.TabularInline):
    """Inline admin for report images with geotag info"""
    model = ReportImage
    extra = 1
    readonly_fields = ('uploaded_at', 'gps_latitude', 'gps_longitude', 'gps_timestamp', 
                      'camera_make', 'camera_model', 'location_status')
    
    def location_status(self, obj):
        """Show location verification status"""
        if obj.gps_latitude and obj.gps_longitude:
            from reports.utils import validate_geotag_authenticity
            if obj.report.latitude and obj.report.longitude:
                if validate_geotag_authenticity(
                    obj.report.latitude, obj.report.longitude,
                    obj.gps_latitude, obj.gps_longitude
                ):
                    return format_html('<span style="color: green;">✓ Verified</span>')
                else:
                    return format_html('<span style="color: red;">✗ Location Mismatch</span>')
            return format_html('<span style="color: orange;">⚠ No Report Location</span>')
        return format_html('<span style="color: gray;">No GPS Data</span>')
    location_status.short_description = 'Location Status'


class ReportCommentInline(admin.TabularInline):
    """Inline admin for report comments"""
    model = ReportComment
    extra = 1
    readonly_fields = ('created_at',)


# Old basic admin - kept for reference but not used
# Using EnhancedMLReportAdmin instead (imported from admin_ml.py)
class ReportAdmin(admin.ModelAdmin):
    """Admin interface for Report model"""
    
    list_display = ('id', 'title', 'report_type', 'severity', 'status', 'verified', 
                   'reported_by', 'date_reported', 'geotagged_status', 'approval_priority')
    list_filter = ('report_type', 'severity', 'status', 'verified', 'reporter_type', 'date_reported')
    search_fields = ('id', 'title', 'description', 'location', 'reporter_name', 'reporter_email')
    ordering = ('-date_reported',)
    readonly_fields = ('date_reported', 'date_verified', 'date_resolved', 'geotagged_summary', 'voice_recording_player')
    inlines = [ReportImageInline, ReportCommentInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'title', 'report_type', 'description')
        }),
        ('Location', {
            'fields': ('location', 'latitude', 'longitude')
        }),
        ('Severity & Status', {
            'fields': ('severity', 'status', 'priority_score')
        }),
        ('Reporter Information', {
            'fields': ('reported_by', 'reporter_name', 'reporter_email', 'reporter_type')
        }),
        ('Evidence', {
            'fields': ('voice_recording_player',)
        }),
        ('Verification', {
            'fields': ('verified', 'verified_by', 'date_verified')
        }),
        ('Impact Assessment', {
            'fields': ('estimated_area', 'estimated_impact', 'actions_taken')
        }),
        ('Timestamps', {
            'fields': ('date_reported', 'date_resolved')
        }),
    )
    
    def voice_recording_player(self, obj):
        """Display audio player for voice recordings"""
        if obj.voice_recording:
            return format_html(
                '<audio controls><source src="{}" type="audio/webm"></audio>',
                obj.voice_recording.url
            )
        return format_html('<span style="color: gray;">No voice recording</span>')
    voice_recording_player.short_description = 'Voice Recording'
    
    actions = ['approve_and_verify', 'mark_verified', 'mark_resolved', 'mark_dismissed', 'increase_priority']
    
    def geotagged_status(self, obj):
        """Show geotagged image status"""
        geotagged_count = obj.images.filter(
            gps_latitude__isnull=False, 
            gps_longitude__isnull=False
        ).count()
        total_images = obj.images.count()
        
        if geotagged_count == 0:
            return format_html('<span style="color: red;">No Geotags</span>')
        elif geotagged_count == total_images:
            return format_html('<span style="color: green;">✓ All Geotagged ({}/{})</span>', 
                             geotagged_count, total_images)
        else:
            return format_html('<span style="color: orange;">Partial ({}/{})</span>', 
                             geotagged_count, total_images)
    geotagged_status.short_description = 'Geotag Status'
    
    def approval_priority(self, obj):
        """Show approval priority with color coding"""
        if obj.verified:
            return format_html('<span style="color: green;">✓ Approved</span>')
        
        # Calculate priority based on severity, geotagging, and freshness
        days_old = (timezone.now() - obj.date_reported).days
        geotagged_images = obj.images.filter(
            gps_latitude__isnull=False, 
            gps_longitude__isnull=False
        ).count()
        
        priority = 0
        if obj.severity == 'critical':
            priority += 40
        elif obj.severity == 'high':
            priority += 30
        elif obj.severity == 'medium':
            priority += 20
        else:
            priority += 10
            
        if geotagged_images > 0:
            priority += 20
            
        if days_old == 0:
            priority += 20
        elif days_old <= 1:
            priority += 15
        elif days_old <= 3:
            priority += 10
        
        if priority >= 70:
            color = 'red'
            status = 'High Priority'
        elif priority >= 50:
            color = 'orange'
            status = 'Medium Priority'
        else:
            color = 'gray'
            status = 'Low Priority'
            
        return format_html('<span style="color: {};">{}</span>', color, status)
    approval_priority.short_description = 'Priority'
    

    def geotagged_summary(self, obj):
        """Detailed summary of geotagged images for readonly field"""
        summary = []
        for img in obj.images.all():
            if img.gps_latitude and img.gps_longitude:
                summary.append(f"📍 {img.gps_latitude:.6f}, {img.gps_longitude:.6f}")
                if img.camera_make:
                    summary.append(f"📱 {img.camera_make} {img.camera_model}")
                if img.gps_timestamp:
                    summary.append(f"🕒 {img.gps_timestamp}")
        return "\n".join(summary) if summary else "No geotagged images"
    geotagged_summary.short_description = 'Geotag Summary'
    
    def approve_and_verify(self, request, queryset):
        """Approve reports and make them visible on home page"""
        count = 0
        awarded_points_messages = []
        for report in queryset.filter(verified=False):
            report.verified = True
            report.verified_by = request.user
            report.date_verified = timezone.now()
            report.status = 'verified'
            report.save()
            
            # Award points to the user
            transaction, message = award_points_for_verified_report(report)
            if transaction:
                awarded_points_messages.append(message)

            count += 1
        
        self.message_user(request, 
                         f'{count} reports approved and will now appear on the home page.')
        
        if awarded_points_messages:
            for msg in awarded_points_messages:
                self.message_user(request, msg)

    approve_and_verify.short_description = '✓ Approve for Public Display'
    
    def mark_verified(self, request, queryset):
        count = 0
        awarded_points_messages = []
        for report in queryset:
            if not report.verified:
                report.verified = True
                report.verified_by = request.user
                report.date_verified = timezone.now()
                report.status = 'verified'
                report.save()

                # Award points to the user
                transaction, message = award_points_for_verified_report(report)
                if transaction:
                    awarded_points_messages.append(message)

                count += 1
        self.message_user(request, f'{count} reports marked as verified.')
        if awarded_points_messages:
            for msg in awarded_points_messages:
                self.message_user(request, msg)
    mark_verified.short_description = 'Mark selected reports as verified'
    
    def mark_resolved(self, request, queryset):
        count = 0
        for report in queryset:
            if report.status != 'resolved':
                report.mark_resolved()
                count += 1
        self.message_user(request, f'{count} reports marked as resolved.')
    mark_resolved.short_description = 'Mark selected reports as resolved'
    
    def mark_dismissed(self, request, queryset):
        count = queryset.update(status='dismissed')
        self.message_user(request, f'{count} reports dismissed.')
    mark_dismissed.short_description = 'Dismiss selected reports'
    
    def increase_priority(self, request, queryset):
        for report in queryset:
            if report.priority_score < 90:
                report.priority_score = min(report.priority_score + 10, 100)
                report.save()
        self.message_user(request, 'Priority increased for selected reports.')
    increase_priority.short_description = 'Increase priority of selected reports'


@admin.register(ReportImage)
class ReportImageAdmin(admin.ModelAdmin):
    """Admin interface for ReportImage model with geotag details"""
    
    list_display = ('report', 'caption', 'uploaded_at', 'geotag_status', 'camera_info')
    list_filter = ('uploaded_at', 'camera_make')
    search_fields = ('report__id', 'caption', 'camera_make', 'camera_model')
    ordering = ('-uploaded_at',)
    readonly_fields = ('uploaded_at', 'gps_latitude', 'gps_longitude', 'gps_timestamp',
                      'camera_make', 'camera_model')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('report', 'image', 'caption', 'uploaded_at')
        }),
        ('GPS Information', {
            'fields': ('gps_latitude', 'gps_longitude', 'gps_timestamp'),
            'description': 'Automatically extracted from image EXIF data'
        }),
        ('Camera Information', {
            'fields': ('camera_make', 'camera_model'),
            'description': 'Device information from image metadata'
        }),
    )
    
    def geotag_status(self, obj):
        """Show GPS status"""
        if obj.gps_latitude and obj.gps_longitude:
            return format_html('<span style="color: green;">✓ Geotagged</span>')
        return format_html('<span style="color: red;">No GPS</span>')
    geotag_status.short_description = 'GPS Status'
    
    def camera_info(self, obj):
        """Show camera information"""
        if obj.camera_make:
            return f"{obj.camera_make} {obj.camera_model}".strip()
        return "Unknown"
    camera_info.short_description = 'Camera'


@admin.register(ReportComment)
class ReportCommentAdmin(admin.ModelAdmin):
    """Admin interface for ReportComment model"""
    
    list_display = ('report', 'author', 'content_preview', 'is_internal', 'created_at')
    list_filter = ('is_internal', 'created_at', 'author')
    search_fields = ('report__id', 'content', 'author__username')
    ordering = ('-created_at',)
    readonly_fields = ('created_at',)
    
    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'Content Preview'


# Register models with custom admin site
# Using ML-powered admin for Report model
admin_site.register(Report, EnhancedMLReportAdmin)
admin_site.register(ReportImage, ReportImageAdmin)
admin_site.register(ReportComment, ReportCommentAdmin)

