from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import SMSReport, VoiceCallReport, MessageTemplate, SMSConfiguration, iVoiceConfiguration
from chatbot.models import SMSReport as TwilioSMSReport
from ocean_hazard_platform.admin import admin_site

@admin.register(SMSReport, site=admin_site)
class SMSReportAdmin(admin.ModelAdmin):
    list_display = ['phone_number', 'hazard_type', 'location', 'status', 'received_at', 'admin_action_buttons']
    list_filter = ['status', 'hazard_type', 'severity', 'received_at']
    search_fields = ['phone_number', 'message_text', 'location']
    readonly_fields = ['phone_number', 'message_text', 'received_at', 'report_id', 'gps_display']
    
    fieldsets = (
        ('Message Information', {
            'fields': ('report_id', 'phone_number', 'message_text', 'received_at')
        }),
        ('Hazard Details', {
            'fields': ('hazard_type', 'location', 'severity', 'description')
        }),
        ('Location Information', {
            'fields': ('latitude', 'longitude', 'gps_display')
        }),
        ('Admin Review', {
            'fields': ('status', 'admin_notes', 'reviewed_at')
        }),
    )
    
    def gps_display(self, obj):
        if obj.latitude and obj.longitude:
            maps_url = f"https://maps.google.com/maps?q={obj.latitude},{obj.longitude}"
            return format_html(
                '<a href="{}" target="_blank" style="color: #007cba; text-decoration: none;">'
                '📍 {}, {} (View on Map)</a>', 
                maps_url, obj.latitude, obj.longitude
            )
        return "No coordinates available"
    gps_display.short_description = 'GPS Location'
    
    def admin_action_buttons(self, obj):
        if obj.status == 'pending':
            approve_url = reverse('admin:messaging_smsreport_changelist') + f'?action=approve&id={obj.id}'
            reject_url = reverse('admin:messaging_smsreport_changelist') + f'?action=reject&id={obj.id}'
            return format_html(
                '<a class="button" href="javascript:void(0)" onclick="updateStatus({}, \'approved\')" '
                'style="background: #28a745; color: white; padding: 5px 10px; margin-right: 5px; text-decoration: none; border-radius: 3px;">✓ Approve</a>'
                '<a class="button" href="javascript:void(0)" onclick="updateStatus({}, \'rejected\')" '
                'style="background: #dc3545; color: white; padding: 5px 10px; text-decoration: none; border-radius: 3px;">✗ Reject</a>',
                obj.id, obj.id
            )
        elif obj.status == 'approved':
            return format_html('<span style="color: #28a745; font-weight: bold;">✓ Approved</span>')
        elif obj.status == 'rejected':
            return format_html('<span style="color: #dc3545; font-weight: bold;">✗ Rejected</span>')
        return format_html('<span style="color: #6c757d;">Processed</span>')
    admin_action_buttons.short_description = 'Actions'
    
    class Media:
        js = ('admin/js/messaging_admin.js',)
        css = {
            'all': ('admin/css/messaging_admin.css',)
        }

@admin.register(VoiceCallReport, site=admin_site)
class VoiceCallReportAdmin(admin.ModelAdmin):
    list_display = ['phone_number', 'hazard_type', 'duration_display', 'status', 'received_at', 'audio_player']
    list_filter = ['status', 'hazard_type', 'detected_language', 'received_at']
    search_fields = ['phone_number', 'audio_transcription', 'location']
    readonly_fields = ['phone_number', 'audio_file', 'call_duration', 'received_at', 'audio_player', 'transcription_display']
    
    fieldsets = (
        ('Call Information', {
            'fields': ('report_id', 'phone_number', 'audio_file', 'audio_player', 'call_duration', 'detected_language', 'received_at')
        }),
        ('Transcription', {
            'fields': ('audio_transcription', 'transcription_display', 'transcription_confidence')
        }),
        ('Hazard Details', {
            'fields': ('hazard_type', 'location', 'severity', 'description')
        }),
        ('Location Information', {
            'fields': ('latitude', 'longitude')
        }),
        ('Admin Review', {
            'fields': ('status', 'admin_notes', 'reviewed_at')
        }),
    )
    
    def duration_display(self, obj):
        if obj.call_duration:
            total_seconds = obj.call_duration.total_seconds()
            minutes, seconds = divmod(total_seconds, 60)
            return f"{int(minutes)}:{int(seconds):02d}"
        return "Unknown"
    duration_display.short_description = 'Duration'
    
    def audio_player(self, obj):
        # Try audio_file first, then recording_url from Twilio
        audio_url = None
        
        if obj.audio_file:
            audio_url = obj.audio_file.url
        elif obj.recording_url:
            audio_url = obj.recording_url
        
        if audio_url:
            return format_html(
                '<audio controls style="width: 300px;">'
                '<source src="{}" type="audio/mpeg">'
                'Your browser does not support the audio element.'
                '</audio>'
                '<br><small><a href="{}" target="_blank">Open in new tab</a></small>',
                audio_url,
                audio_url
            )
        return "No audio file"
    audio_player.short_description = 'Audio Playback'
    
    def transcription_display(self, obj):
        if obj.audio_transcription:
            return format_html(
                '<div style="max-width: 400px; padding: 10px; background: #f8f9fa; border-left: 3px solid #007cba; border-radius: 3px;">'
                '{}</div>',
                obj.audio_transcription[:200] + ('...' if len(obj.audio_transcription) > 200 else '')
            )
        return "No transcription available"
    transcription_display.short_description = 'Transcription Preview'

@admin.register(MessageTemplate, site=admin_site)
class MessageTemplateAdmin(admin.ModelAdmin):
    list_display = ['message_type', 'language', 'is_active', 'preview_content']
    list_filter = ['message_type', 'language', 'is_active']
    search_fields = ['template_text']
    
    fieldsets = (
        ('Template Information', {
            'fields': ('message_type', 'language', 'is_active')
        }),
        ('Template Content', {
            'fields': ('template_text',)
        }),
        ('Preview', {
            'fields': ('preview_formatted',),
            'description': 'Preview how the template will look when sent to users'
        }),
    )
    
    readonly_fields = ['preview_formatted']
    
    def preview_content(self, obj):
        return obj.template_text[:50] + ('...' if len(obj.template_text) > 50 else '')
    preview_content.short_description = 'Content Preview'
    
    def preview_formatted(self, obj):
        # Show how the template looks with sample data
        sample_data = {
            'phone_number': '+91XXXXXXXXXX',
            'location': 'Sample Location',
            'hazard_type': 'Cyclone'
        }
        
        try:
            formatted = obj.template_text.format(**sample_data)
            return format_html(
                '<div style="padding: 15px; background: #e8f4f8; border: 1px solid #007cba; border-radius: 5px; font-family: monospace;">'
                '<strong>Sample SMS Preview:</strong><br><br>'
                '{}</div>',
                formatted.replace('\n', '<br>')
            )
        except:
            return format_html(
                '<div style="padding: 15px; background: #fff3cd; border: 1px solid #ffc107; border-radius: 5px;">'
                'Template formatting error. Please check your template variables.'
                '</div>'
            )
    preview_formatted.short_description = 'Formatted Preview'

@admin.register(SMSConfiguration, site=admin_site)
class SMSConfigurationAdmin(admin.ModelAdmin):
    list_display = ['provider', 'is_active', 'phone_number_display', 'created_at']
    list_filter = ['provider', 'is_active']
    
    fieldsets = (
        ('Provider Information', {
            'fields': ('provider', 'api_key', 'sender_id', 'report_phone_number', 'is_active')
        }),
        ('Webhook Configuration', {
            'fields': ('webhook_url', 'webhook_url_display')
        }),
        ('Settings', {
            'fields': ('auto_reply_enabled', 'daily_sms_limit')
        }),
    )
    
    readonly_fields = ['webhook_url_display']
    
    def phone_number_display(self, obj):
        return obj.report_phone_number or "Not configured"
    phone_number_display.short_description = 'Phone Number'
    
    def webhook_url_display(self, obj):
        if obj.webhook_url:
            return format_html(
                '<a href="{}" target="_blank" style="color: #007cba; word-break: break-all;">{}</a>',
                obj.webhook_url, obj.webhook_url
            )
        return "Not configured"
    webhook_url_display.short_description = 'Webhook URL'

@admin.register(iVoiceConfiguration, site=admin_site)
class VoiceConfigurationAdmin(admin.ModelAdmin):
    list_display = ['provider', 'is_active', 'phone_number_display', 'created_at']
    list_filter = ['provider', 'is_active']
    
    fieldsets = (
        ('Provider Information', {
            'fields': ('provider', 'api_key', 'report_phone_number', 'is_active')
        }),
        ('Voice Settings', {
            'fields': ('max_recording_duration', 'auto_transcription_enabled', 'supported_languages')
        }),
    )
    
    def phone_number_display(self, obj):
        return obj.report_phone_number or "Not configured"
    phone_number_display.short_description = 'Phone Number'

# Custom admin views for bulk actions
class MessagingAdminMixin:
    """Mixin to add messaging-specific functionality to admin classes"""
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('bulk-approve/', self.admin_site.admin_view(self.bulk_approve_view), name='messaging_bulk_approve'),
            path('bulk-reject/', self.admin_site.admin_view(self.bulk_reject_view), name='messaging_bulk_reject'),
        ]
        return custom_urls + urls
    
    def bulk_approve_view(self, request):
        """Handle bulk approval of reports"""
        # Implementation for bulk actions
        pass
    
    def bulk_reject_view(self, request):
        """Handle bulk rejection of reports"""
        # Implementation for bulk actions
        pass

# Apply the mixin to existing admin classes
SMSReportAdmin.__bases__ = (MessagingAdminMixin,) + SMSReportAdmin.__bases__
VoiceCallReportAdmin.__bases__ = (MessagingAdminMixin,) + VoiceCallReportAdmin.__bases__


# ==================== TWILIO SMS & VOICE REPORTS ====================

@admin.register(TwilioSMSReport, site=admin_site)
class TwilioSMSReportAdmin(admin.ModelAdmin):
    """Admin for Twilio SMS Reports"""
    list_display = ['phone_number', 'hazard_type', 'severity', 'status', 'received_at', 'location_preview']
    list_filter = ['status', 'hazard_type', 'severity', 'received_at']
    search_fields = ['phone_number', 'raw_message', 'location_text']
    readonly_fields = ['sms_id', 'received_at', 'processed_at', 'parsed_data']
    date_hierarchy = 'received_at'
    
    fieldsets = (
        ('Message Information', {
            'fields': ('sms_id', 'phone_number', 'received_at', 'raw_message')
        }),
        ('Hazard Details', {
            'fields': ('hazard_type', 'severity', 'location_text', 'description', 'latitude', 'longitude')
        }),
        ('Processing', {
            'fields': ('status', 'processed_at', 'parsed_data', 'error_message')
        }),
        ('Linked Report', {
            'fields': ('report',)
        }),
    )
    
    def location_preview(self, obj):
        if obj.latitude and obj.longitude:
            return format_html(
                '<a href="https://www.google.com/maps/@{},{},15z" target="_blank">{}, {}</a>',
                obj.latitude, obj.longitude, obj.latitude, obj.longitude
            )
        return obj.location_text or "No location"
    location_preview.short_description = "Location"


# @admin.register(TwilioVoiceReport, site=admin_site)
# class TwilioVoiceReportAdmin(admin.ModelAdmin):
#     """Admin for Twilio Voice Call Reports with Audio Player"""
#     list_display = ['phone_number', 'hazard_type', 'severity', 'status', 'received_at', 'call_duration_display', 'play_recording']
#     list_filter = ['status', 'hazard_type', 'severity', 'received_at']
#     search_fields = ['phone_number', 'call_sid', 'transcription_text', 'location_text']
#     readonly_fields = ['call_id', 'call_sid', 'received_at', 'processed_at', 'get_audio_player', 'recording_sid', 'parsed_data']
#     date_hierarchy = 'received_at'
#     
#     fieldsets = (
#         ('Call Information', {
#             'fields': ('call_id', 'call_sid', 'phone_number', 'received_at', 'call_duration', 'recording_duration')
#         }),
#         ('Recording', {
#             'fields': ('get_audio_player', 'recording_url', 'recording_sid')
#         }),
#         ('Transcription', {
#             'fields': ('transcription_text', 'transcription_confidence')
#         }),
#         ('Hazard Details', {
#             'fields': ('hazard_type', 'severity', 'location_text', 'description', 'latitude', 'longitude')
#         }),
#         ('Processing', {
#             'fields': ('status', 'processed_at', 'parsed_data', 'error_message')
#         }),
#         ('Linked Report', {
#             'fields': ('report',)
#         }),
#     )
#     
#     def call_duration_display(self, obj):
#         if obj.call_duration:
#             minutes, seconds = divmod(obj.call_duration, 60)
#             return f"{minutes}m {seconds}s"
#         return "N/A"
#     call_duration_display.short_description = "Duration"
#     
#     def play_recording(self, obj):
#         if obj.recording_url:
#             return format_html(
#                 '<audio controls style="width: 200px; height: 30px;"><source src="{}" type="audio/mpeg"></audio>',
#                 obj.recording_url
#             )
#         return "No recording"
#     play_recording.short_description = "Quick Play"
#     
#     def get_audio_player(self, obj):
#         if obj.recording_url:
#             return format_html(
#                 '''
#                 <div style="margin: 10px 0;">
#                     <audio controls style="width: 100%; max-width: 500px;">
#                         <source src="{}" type="audio/mpeg">
#                         Your browser does not support the audio element.
#                     </audio>
#                     <div style="margin-top: 10px;">
#                         <a href="{}" target="_blank" class="button">Download Recording</a>
#                         <span style="margin-left: 15px; color: #666;">Duration: {} seconds</span>
#                     </div>
#                 </div>
#                 ''',
#                 obj.recording_url,
#                 obj.recording_url,
#                 obj.recording_duration or 'Unknown'
#             )
#         return "No recording available"
#     get_audio_player.short_description = "Audio Recording"