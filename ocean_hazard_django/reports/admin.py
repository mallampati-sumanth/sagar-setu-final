from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import Report, ReportImage, ReportComment, HardwareDeviceReport
from ocean_hazard_platform.admin import admin_site
from rewards.utils import award_points_for_verified_report

# Import ML-powered admin
from .admin_ml import EnhancedMLReportAdmin


class ReportImageInline(admin.TabularInline):
    """Inline admin for report images with geotag info and ML classification"""
    model = ReportImage
    extra = 1
    readonly_fields = ('uploaded_at', 'gps_latitude', 'gps_longitude', 'gps_timestamp', 
                      'camera_make', 'camera_model', 'location_status', 'ml_classification_status',
                      'ai_detection_badge', 'hazard_detection_badge')
    
    fieldsets = (
        ('Image', {
            'fields': ('image', 'caption')
        }),
        ('EXIF Data', {
            'fields': ('gps_latitude', 'gps_longitude', 'gps_timestamp', 
                      'camera_make', 'camera_model', 'location_status'),
            'classes': ('collapse',)
        }),
        ('ML Classification', {
            'fields': ('ml_classification_status', 'ai_detection_badge', 'hazard_detection_badge'),
            'classes': ('collapse',)
        }),
    )
    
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
    
    def ml_classification_status(self, obj):
        """Show ML classification status"""
        if obj.classification_completed:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ Classified</span><br>'
                '<small style="color: #666;">at {}</small>',
                obj.classified_at.strftime('%Y-%m-%d %H:%M') if obj.classified_at else 'Unknown'
            )
        return format_html('<span style="color: orange;">⏳ Not Classified Yet</span>')
    ml_classification_status.short_description = 'ML Status'
    
    def ai_detection_badge(self, obj):
        """Show AI generation detection result"""
        if not obj.classification_completed:
            return format_html('<span style="color: #999;">-</span>')
        
        if obj.is_ai_generated:
            color = '#d32f2f'  # Red for AI
            icon = '🤖'
            text = 'AI Generated'
        else:
            color = '#388e3c'  # Green for real
            icon = '📷'
            text = 'Real Photo'
        
        return format_html(
            '<div style="background: {}; color: white; padding: 4px 8px; border-radius: 4px; display: inline-block;">'
            '{} {} ({}% confidence)</div>',
            color, icon, text, obj.ai_confidence
        )
    ai_detection_badge.short_description = 'AI Detection'
    
    def hazard_detection_badge(self, obj):
        """Show hazard type detection result"""
        if not obj.classification_completed:
            return format_html('<span style="color: #999;">-</span>')
        
        # Severity colors
        severity_colors = {
            'critical': '#d32f2f',
            'high': '#f57c00',
            'medium': '#1976d2',
            'low': '#388e3c'
        }
        
        color = severity_colors.get(obj.ml_severity, '#666')
        
        return format_html(
            '<div style="padding: 4px;">'
            '<strong>{}</strong> ({}% confidence)<br>'
            '<span style="background: {}; color: white; padding: 2px 6px; border-radius: 3px; font-size: 0.9em;">{}</span><br>'
            '<small style="color: #666;">{}</small>'
            '</div>',
            obj.detected_hazard_type.replace('_', ' ').title() if obj.detected_hazard_type else 'Unknown',
            obj.hazard_confidence,
            color,
            obj.ml_severity.upper() if obj.ml_severity else 'UNKNOWN',
            obj.ml_description[:100] + '...' if obj.ml_description and len(obj.ml_description) > 100 else obj.ml_description or ''
        )
    hazard_detection_badge.short_description = 'Hazard Detection'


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
    
    def get_queryset(self, request):
        """Exclude voice reports - they should appear in VoiceCallReport instead"""
        qs = super().get_queryset(request)
        return qs.exclude(title__icontains='voice report')
    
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
        if obj.voice_recording_url:
            # Twilio recording URL
            return format_html(
                '<div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 15px; border-radius: 8px; max-width: 400px;">'
                '<audio controls style="width: 100%;"><source src="{}" type="audio/mpeg"></audio>'
                '<p style="color: white; margin: 5px 0 0 0; font-size: 11px;">Twilio Recording</p>'
                '</div>',
                obj.voice_recording_url
            )
        elif obj.voice_recording:
            # Uploaded recording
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
    """Admin interface for ReportImage model with geotag details and ML classification"""
    
    list_display = ('report', 'caption', 'uploaded_at', 'geotag_status', 'camera_info', 
                   'ml_status_display', 'ai_badge', 'hazard_badge')
    list_filter = ('uploaded_at', 'camera_make', 'classification_completed', 'is_ai_generated', 
                  'detected_hazard_type', 'ml_severity')
    search_fields = ('report__id', 'caption', 'camera_make', 'camera_model', 'detected_hazard_type')
    ordering = ('-uploaded_at',)
    readonly_fields = ('uploaded_at', 'gps_latitude', 'gps_longitude', 'gps_timestamp',
                      'camera_make', 'camera_model', 'classification_completed', 'classified_at',
                      'ml_status_display', 'ai_badge', 'hazard_badge', 'ml_analysis_display')
    
    actions = ['classify_with_gemini']
    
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
        ('ML Classification (Gemini AI)', {
            'fields': (
                'ml_status_display',
                'ai_badge',
                'hazard_badge',
                'is_ai_generated',
                'ai_confidence',
                'detected_hazard_type',
                'hazard_confidence',
                'ml_severity',
                'ml_description',
                'ml_analysis_display',
                'classification_completed',
                'classified_at'
            ),
            'description': 'AI-powered image classification using Google Gemini Vision API'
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
    
    def ml_status_display(self, obj):
        """Show ML classification status"""
        if obj.classification_completed:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ Classified</span><br>'
                '<small style="color: #666;">at {}</small>',
                obj.classified_at.strftime('%Y-%m-%d %H:%M') if obj.classified_at else 'Unknown'
            )
        return format_html(
            '<span style="color: orange; font-weight: bold;">⏳ Not Classified</span><br>'
            '<small style="color: #999;">Use "Classify with Gemini AI" action</small>'
        )
    ml_status_display.short_description = 'ML Status'
    
    def ai_badge(self, obj):
        """Show AI detection badge"""
        if not obj.classification_completed:
            return format_html('<span style="color: #999;">-</span>')
        
        if obj.is_ai_generated:
            return format_html(
                '<span style="background: #d32f2f; color: white; padding: 4px 8px; border-radius: 4px; display: inline-block;">'
                '🤖 AI ({}%)</span>',
                obj.ai_confidence
            )
        else:
            return format_html(
                '<span style="background: #388e3c; color: white; padding: 4px 8px; border-radius: 4px; display: inline-block;">'
                '📷 Real ({}%)</span>',
                obj.ai_confidence
            )
    ai_badge.short_description = 'AI Detection'
    
    def hazard_badge(self, obj):
        """Show hazard detection badge"""
        if not obj.classification_completed or not obj.detected_hazard_type:
            return format_html('<span style="color: #999;">-</span>')
        
        severity_colors = {
            'critical': '#d32f2f',
            'high': '#f57c00',
            'medium': '#1976d2',
            'low': '#388e3c'
        }
        color = severity_colors.get(obj.ml_severity, '#666')
        
        return format_html(
            '<div style="line-height: 1.5;">'
            '<strong>{}</strong> ({}%)<br>'
            '<span style="background: {}; color: white; padding: 2px 6px; border-radius: 3px; font-size: 0.85em;">{}</span>'
            '</div>',
            obj.detected_hazard_type.replace('_', ' ').title(),
            obj.hazard_confidence,
            color,
            obj.ml_severity.upper() if obj.ml_severity else 'UNKNOWN'
        )
    hazard_badge.short_description = 'Hazard Type'
    
    def ml_analysis_display(self, obj):
        """Display full ML analysis"""
        if obj.ml_analysis:
            return format_html(
                '<div style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-width: 600px;">'
                '<pre style="white-space: pre-wrap; font-family: monospace; font-size: 12px;">{}</pre>'
                '</div>',
                obj.ml_analysis
            )
        return format_html('<span style="color: #999;">No analysis available</span>')
    ml_analysis_display.short_description = 'Full AI Analysis'
    
    def classify_with_gemini(self, request, queryset):
        """Admin action to classify selected images with Gemini AI"""
        from django.contrib import messages
        
        classified_count = 0
        failed_count = 0
        
        for image in queryset:
            try:
                success = image.classify_image()
                if success:
                    classified_count += 1
                    self.message_user(
                        request,
                        f"✓ Classified image for report #{image.report.id}: "
                        f"{'🤖 AI' if image.is_ai_generated else '📷 Real'} | "
                        f"{image.detected_hazard_type.replace('_', ' ').title()} "
                        f"({image.ml_severity.upper()})",
                        messages.SUCCESS
                    )
                else:
                    failed_count += 1
                    self.message_user(
                        request,
                        f"✗ Failed to classify image for report #{image.report.id}",
                        messages.ERROR
                    )
            except Exception as e:
                failed_count += 1
                self.message_user(
                    request,
                    f"✗ Error classifying report #{image.report.id}: {str(e)}",
                    messages.ERROR
                )
        
        if classified_count > 0:
            self.message_user(
                request,
                f"Successfully classified {classified_count} image(s)",
                messages.SUCCESS
            )
        
        if failed_count > 0:
            self.message_user(
                request,
                f"Failed to classify {failed_count} image(s). Check API quota or image file existence.",
                messages.WARNING
            )
    
    classify_with_gemini.short_description = "🤖 Classify selected images with Gemini AI"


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


@admin.register(HardwareDeviceReport)
class HardwareDeviceReportAdmin(admin.ModelAdmin):
    """
    Admin interface for Hardware Device Reports
    For reports from people WITHOUT mobile phones using IoT devices
    """
    
    list_display = (
        'device_id', 
        'hazard_display', 
        'device_status_badge',
        'location_display',
        'alert_time_display',
        'status_badge',
        'reliability_badge',
        'quick_actions'
    )
    
    list_filter = (
        'status',
        'hazard_type',
        'device_type',
        'alert_time',
        'verified_by'
    )
    
    search_fields = (
        'device_id',
        'location_name',
        'admin_notes'
    )
    
    ordering = ('-alert_time',)
    
    readonly_fields = (
        'alert_time',
        'received_time',
        'verified_at',
        'device_map_display',
        'confirmation_status'
    )
    
    fieldsets = (
        ('🚨 Emergency Alert Information', {
            'fields': ('device_id', 'device_type', 'hazard_type', 'hazard_code')
        }),
        ('📍 Location Details', {
            'fields': ('latitude', 'longitude', 'location_name', 'device_map_display')
        }),
        ('⏰ Timestamps', {
            'fields': ('alert_time', 'received_time', 'verified_at')
        }),
        ('✅ Verification & Status', {
            'fields': ('status', 'verified_by', 'admin_notes')
        }),
        ('📊 Device Reliability', {
            'fields': ('device_reliability_score', 'confirmation_status')
        }),
    )
    
    actions = ['approve_reports', 'reject_reports', 'mark_false_alarm']
    
    def hazard_display(self, obj):
        """Display hazard with icon"""
        icons = {
            'cyclone': '🌀',
            'tsunami': '🌊',
            'storm': '🌪️',
            'flood': '💧',
            'pollution': '☣️',
            'accident': '🚢',
            'erosion': '🏖️',
            'jellyfish': '🪼',
            'debris': '🗑️',
            'emergency': '🚨'
        }
        icon = icons.get(obj.hazard_type, '⚠️')
        return format_html(
            '<strong>{} {}</strong>',
            icon,
            obj.get_hazard_type_display()
        )
    hazard_display.short_description = 'Hazard Type'
    
    def device_status_badge(self, obj):
        """Show device online/offline status"""
        time_diff = timezone.now() - obj.alert_time
        if time_diff.seconds < 300:  # 5 minutes
            return format_html(
                '<span style="display: inline-block; background: #28a745; color: white; padding: 5px 10px; border-radius: 4px; font-size: 11px; font-weight: bold; white-space: nowrap;">🟢 ONLINE</span>'
            )
        else:
            return format_html(
                '<span style="display: inline-block; background: #6c757d; color: white; padding: 5px 10px; border-radius: 4px; font-size: 11px; font-weight: bold; white-space: nowrap;">⚫ OFFLINE</span>'
            )
    device_status_badge.short_description = 'Device Status'
    
    def location_display(self, obj):
        """Display location with GPS coordinates"""
        if obj.location_name:
            return format_html(
                '<strong>{}</strong><br><small style="color: #666;">GPS: {}, {}</small>',
                obj.location_name,
                f'{obj.latitude:.4f}',
                f'{obj.longitude:.4f}'
            )
        return format_html(
            '<small style="color: #666;">GPS: {}, {}</small>',
            f'{obj.latitude:.4f}',
            f'{obj.longitude:.4f}'
        )
    location_display.short_description = 'Location'
    
    def alert_time_display(self, obj):
        """Display alert time in readable format"""
        time_diff = timezone.now() - obj.alert_time
        if time_diff.seconds < 60:
            time_ago = f"{time_diff.seconds}s ago"
        elif time_diff.seconds < 3600:
            time_ago = f"{time_diff.seconds // 60}m ago"
        else:
            time_ago = f"{time_diff.seconds // 3600}h ago"
        
        return format_html(
            '<strong>{}</strong><br><small style="color: #666;">{}</small>',
            obj.alert_time.strftime('%H:%M:%S'),
            time_ago
        )
    alert_time_display.short_description = 'Alert Time'
    
    def status_badge(self, obj):
        """Display status with color coding"""
        colors = {
            'pending': '#ffc107',
            'verified': '#28a745',
            'rejected': '#dc3545',
            'false_alarm': '#6c757d'
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="display: inline-block; background: {}; color: white; padding: 5px 12px; border-radius: 4px; font-weight: bold; font-size: 11px; white-space: nowrap;">{}</span>',
            color,
            obj.get_status_display().upper()
        )
    status_badge.short_description = 'Status'
    
    def reliability_badge(self, obj):
        """Display device reliability score"""
        score = obj.device_reliability_score
        if score >= 80:
            color = '#28a745'
            label = 'HIGH'
        elif score >= 50:
            color = '#ffc107'
            label = 'MEDIUM'
        else:
            color = '#dc3545'
            label = 'LOW'
        
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 8px; border-radius: 3px; font-size: 11px;">{} ({}%)</span>',
            color,
            label,
            score
        )
    reliability_badge.short_description = 'Reliability'
    
    def quick_actions(self, obj):
        """Quick approve/reject buttons"""
        if obj.status == 'pending':
            return format_html(
                '<a class="button" style="background: #28a745; color: white; padding: 5px 10px; border-radius: 3px; text-decoration: none; margin-right: 5px;" href="/admin/reports/hardwaredevicereport/{}/approve/">✓ Approve</a>'
                '<a class="button" style="background: #dc3545; color: white; padding: 5px 10px; border-radius: 3px; text-decoration: none;" href="/admin/reports/hardwaredevicereport/{}/reject/">✗ Reject</a>',
                obj.pk,
                obj.pk
            )
        return format_html('<span style="color: #666;">—</span>')
    quick_actions.short_description = 'Actions'
    
    def device_map_display(self, obj):
        """Display device location on embedded map"""
        return format_html(
            '''
            <div style="border: 2px solid #007bff; border-radius: 10px; padding: 20px; background: #ffffff; box-shadow: 0 2px 8px rgba(0,0,0,0.1); margin: 10px 0;">
                <h3 style="margin: 0 0 15px 0; color: #007bff; font-size: 18px; border-bottom: 2px solid #e9ecef; padding-bottom: 10px;">📍 Device Location Map</h3>
                <div style="background: #f8f9fa; padding: 10px; border-radius: 5px; margin-bottom: 10px;">
                    <strong>GPS Coordinates:</strong> {}, {} | <strong>Device:</strong> {}
                </div>
                <div id="map-{}" style="height: 500px; width: 100%; border: 2px solid #dee2e6; border-radius: 8px;"></div>
                <script src="https://unpkg.com/leaflet@1.7.1/dist/leaflet.js"></script>
                <link rel="stylesheet" href="https://unpkg.com/leaflet@1.7.1/dist/leaflet.css" />
                <script>
                    setTimeout(function() {{
                        var map = L.map('map-{}').setView([{}, {}], 14);
                        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
                            attribution: '© OpenStreetMap contributors'
                        }}).addTo(map);
                        var marker = L.marker([{}, {}]).addTo(map);
                        marker.bindPopup('<div style="text-align: center;"><h4>{}</h4><p><strong>Device:</strong> {}</p><p><strong>GPS:</strong> {}, {}</p></div>').openPopup();
                        setTimeout(function() {{ map.invalidateSize(); }}, 100);
                    }}, 500);
                </script>
            </div>
            ''',
            f'{obj.latitude:.4f}',
            f'{obj.longitude:.4f}',
            obj.device_id,
            obj.pk,
            obj.pk,
            obj.latitude,
            obj.longitude,
            obj.latitude,
            obj.longitude,
            obj.get_hazard_type_display(),
            obj.device_id,
            f'{obj.latitude:.4f}',
            f'{obj.longitude:.4f}'
        )
    device_map_display.short_description = 'Map View'
    
    def confirmation_status(self, obj):
        """Show LED and buzzer confirmation status"""
        led_status = '✅ LED Confirmed' if obj.led_pattern_confirmed else '❌ No LED Confirmation'
        buzzer_status = '✅ Buzzer Confirmed' if obj.buzzer_confirmed else '❌ No Buzzer Confirmation'
        
        return format_html(
            '<div style="background: #e9ecef; padding: 10px; border-radius: 5px;">'
            '<p style="margin: 5px 0;"><strong>LED Pattern:</strong> {}</p>'
            '<p style="margin: 5px 0;"><strong>Buzzer:</strong> {}</p>'
            '</div>',
            led_status,
            buzzer_status
        )
    confirmation_status.short_description = 'Device Confirmation'
    
    # Admin Actions
    def approve_reports(self, request, queryset):
        """Approve selected hardware reports"""
        count = 0
        for report in queryset.filter(status='pending'):
            report.approve(request.user)
            count += 1
        
        self.message_user(
            request,
            f'Successfully approved {count} hardware device report(s). Public reports created.'
        )
    approve_reports.short_description = '✅ Approve selected reports'
    
    def reject_reports(self, request, queryset):
        """Reject selected hardware reports"""
        count = 0
        for report in queryset.filter(status='pending'):
            report.reject(request.user, reason='Rejected by admin')
            count += 1
        
        self.message_user(
            request,
            f'Rejected {count} hardware device report(s).'
        )
    reject_reports.short_description = '❌ Reject selected reports'
    
    def mark_false_alarm(self, request, queryset):
        """Mark reports as false alarms"""
        count = queryset.update(status='false_alarm')
        self.message_user(
            request,
            f'Marked {count} report(s) as false alarm. Device reliability scores reduced.'
        )
    mark_false_alarm.short_description = '⚠️ Mark as false alarm'
    
    class Media:
        css = {
            'all': ('admin/css/hardware_device_admin.css', 'admin/css/mobile_responsive.css')
        }
        js = ('admin/js/mobile_responsive.js',)


# Register models with custom admin site
# Using ML-powered admin for Report model
admin_site.register(Report, EnhancedMLReportAdmin)
admin_site.register(ReportImage, ReportImageAdmin)
admin_site.register(ReportComment, ReportCommentAdmin)
admin_site.register(HardwareDeviceReport, HardwareDeviceReportAdmin)

# Import community validation admin (auto-registers via decorator)
from . import admin_community_validation
