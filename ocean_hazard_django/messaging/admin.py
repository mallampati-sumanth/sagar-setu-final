from django.contrib import admin, messages
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.shortcuts import redirect
from .models import SMSReport, VoiceCallReport, MessageTemplate, SMSConfiguration, iVoiceConfiguration, WhatsAppAlert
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
        js = ('admin/js/messaging_admin.js', 'admin/js/mobile_responsive.js')
        css = {
            'all': ('admin/css/messaging_admin.css', 'admin/css/mobile_responsive.css')
        }

@admin.register(VoiceCallReport, site=admin_site)
class VoiceCallReportAdmin(admin.ModelAdmin):
    list_display = ['phone_number', 'language_display', 'extracted_location_display', 'hazard_type', 'duration_display', 'status', 'received_at', 'audio_player']
    list_filter = ['status', 'hazard_type', 'original_language_name', 'needs_translation', 'received_at']
    search_fields = ['phone_number', 'audio_transcription', 'english_translation', 'location']
    readonly_fields = ['phone_number', 'call_sid', 'recording_url', 'audio_file', 'call_duration', 'received_at', 'audio_player', 'transcription_display', 'translation_display', 'extracted_location_highlight']
    actions = ['extract_location_from_transcription', 'translate_voice_reports', 'mark_as_garbled_transcription']
    
    fieldsets = (
        ('Call Information', {
            'fields': ('report_id', 'phone_number', 'call_sid', 'recording_url', 'audio_file', 'audio_player', 'call_duration', 'received_at')
        }),
        ('Transcription', {
            'fields': ('audio_transcription', 'transcription_display', 'transcription_confidence', 'extracted_location_highlight')
        }),
        ('Translation (Auto-detected)', {
            'fields': ('original_language_name', 'original_language', 'needs_translation', 'english_translation', 'translation_display', 'translation_confidence'),
            'description': 'Automatic language detection and translation to English'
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
        audio_source = ""
        
        if obj.audio_file:
            audio_url = obj.audio_file.url
            audio_source = "Uploaded File"
        elif obj.recording_url:
            audio_url = obj.recording_url
            audio_source = "Twilio Recording"
        
        if audio_url:
            return format_html(
                '<div style="background: #303030; border: 1px solid #444; padding: 10px; border-radius: 5px; width: fit-content; min-width: 260px;">'
                '<div style="margin-bottom: 5px; font-size: 11px; color: #bbb; font-weight: bold;">🎙️ {}</div>'
                '<audio controls style="height: 32px; width: 250px; margin-bottom: 5px;">'
                '<source src="{}" type="audio/mpeg">'
                'Your browser does not support the audio element.'
                '</audio>'
                '<div><a href="{}" target="_blank" style="color: #447e9b; font-size: 11px; text-decoration: none;">⬇️ Download / Open</a></div>'
                '</div>',
                audio_source,
                audio_url,
                audio_url
            )
        return format_html('<span style="color: var(--body-quiet-color, #666);">No audio available</span>')
    audio_player.short_description = 'Audio Playback'
    
    def transcription_display(self, obj):
        if obj.audio_transcription:
            return format_html(
                '<div style="max-width: 400px; padding: 10px; background: #303030; border: 1px solid #444; border-left: 3px solid #447e9b; border-radius: 3px; color: #eee; font-size: 13px; line-height: 1.4;">'
                '{}</div>',
                obj.audio_transcription[:200] + ('...' if len(obj.audio_transcription) > 200 else '')
            )
        return "No transcription available"
    transcription_display.short_description = 'Transcription Preview'
    
    def language_display(self, obj):
        """Display detected language in list view"""
        if obj.original_language_name:
            if obj.needs_translation:
                return format_html(
                    '<span style="background: #17a2b8; color: white; padding: 3px 8px; border-radius: 3px; font-size: 11px; font-weight: bold;">🌐 {} → EN</span>',
                    obj.original_language_name
                )
            else:
                return format_html(
                    '<span style="background: #28a745; color: white; padding: 3px 8px; border-radius: 3px; font-size: 11px; font-weight: bold;">🌐 {}</span>',
                    obj.original_language_name
                )
        return format_html('<span style="color: #999; font-style: italic;">Not detected</span>')
    language_display.short_description = 'Language'
    
    def translation_display(self, obj):
        """Display translation with comparison"""
        if obj.needs_translation and obj.english_translation:
            confidence_color = '#28a745' if obj.translation_confidence and obj.translation_confidence > 0.7 else '#ffc107'
            
            return format_html(
                '<div style="max-width: 600px;">'
                '<div style="margin-bottom: 15px; padding: 10px; background: #fff3e0; border: 2px solid #ff9800; border-radius: 5px;">'
                '<div style="margin-bottom: 5px;"><strong style="color: #e65100;">📝 Original ({}):</strong></div>'
                '<div style="color: #333; font-size: 13px; line-height: 1.4;">{}</div>'
                '</div>'
                '<div style="padding: 10px; background: #e8f5e9; border: 2px solid #4caf50; border-radius: 5px;">'
                '<div style="margin-bottom: 5px;"><strong style="color: #1b5e20;">🌐 English Translation:</strong> '
                '<span style="background: {}; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px; margin-left: 5px;">{}% Confidence</span></div>'
                '<div style="color: #333; font-size: 13px; line-height: 1.4;">{}</div>'
                '</div>'
                '</div>',
                obj.original_language_name,
                obj.audio_transcription[:300] + ('...' if len(obj.audio_transcription) > 300 else ''),
                confidence_color,
                int((obj.translation_confidence or 0) * 100),
                obj.english_translation[:300] + ('...' if len(obj.english_translation) > 300 else '')
            )
        elif obj.original_language == 'en' or not obj.needs_translation:
            return format_html(
                '<div style="padding: 10px; background: #e8f5e9; border: 1px solid #4caf50; border-radius: 3px;">'
                '<span style="color: #1b5e20;">✓ Already in English - No translation needed</span>'
                '</div>'
            )
        return format_html('<span style="color: #999;">No translation available</span>')
    translation_display.short_description = 'Translation'
    
    def extracted_location_display(self, obj):
        """Display extracted location in list view"""
        if obj.location:
            return format_html(
                '<span style="background: #28a745; color: white; padding: 3px 8px; border-radius: 3px; font-size: 11px; font-weight: bold;">📍 {}</span>',
                obj.location
            )
        return format_html('<span style="color: #999; font-style: italic;">No location</span>')
    extracted_location_display.short_description = 'Location'
    
    def extracted_location_highlight(self, obj):
        """Display extracted location with full context"""
        from messaging.views import extract_location_from_text
        
        if obj.audio_transcription:
            location = extract_location_from_text(obj.audio_transcription)
            
            if location:
                # Highlight the location in the transcription
                highlighted_text = obj.audio_transcription.replace(
                    location,
                    f'<mark style="background: #ffeb3b; padding: 2px 4px; border-radius: 2px; font-weight: bold;">{location}</mark>'
                )
                
                return format_html(
                    '<div style="padding: 15px; background: #f8f9fa; border: 2px solid #28a745; border-radius: 5px;">'
                    '<div style="margin-bottom: 10px;">'
                    '<span style="background: #28a745; color: white; padding: 5px 10px; border-radius: 3px; font-weight: bold;">📍 Extracted Location: {}</span>'
                    '</div>'
                    '<div style="color: #333; font-size: 13px; line-height: 1.6;">'
                    '<strong>Full Transcription:</strong><br>{}'
                    '</div>'
                    '</div>',
                    location,
                    highlighted_text
                )
            else:
                return format_html(
                    '<div style="padding: 15px; background: #fff3cd; border: 2px solid #ffc107; border-radius: 5px;">'
                    '<div style="margin-bottom: 10px;">'
                    '<span style="background: #ffc107; color: #000; padding: 5px 10px; border-radius: 3px; font-weight: bold;">⚠️ No Location Found</span>'
                    '</div>'
                    '<div style="color: #333; font-size: 13px; line-height: 1.6;">'
                    '<strong>Transcription:</strong><br>{}'
                    '</div>'
                    '<div style="margin-top: 10px; padding: 10px; background: white; border-left: 3px solid #ffc107; font-size: 12px; color: #666;">'
                    '<strong>Tip:</strong> Location can be extracted from phrases like "at Mumbai", "in Chennai", "near Visakhapatnam", etc.'
                    '</div>'
                    '</div>',
                    obj.audio_transcription
                )
        return "No transcription available"
    extracted_location_highlight.short_description = 'Location Extraction'
    
    def extract_location_from_transcription(self, request, queryset):
        """Admin action to manually extract location from selected reports"""
        from messaging.views import extract_location_from_text
        
        updated_count = 0
        for report in queryset:
            if report.audio_transcription:
                location = extract_location_from_text(report.audio_transcription)
                if location and location != report.location:
                    report.location = location
                    report.save()
                    updated_count += 1
        
        self.message_user(
            request,
            f'Successfully extracted and updated location for {updated_count} report(s).',
            messages.SUCCESS
        )
    extract_location_from_transcription.short_description = "🔍 Extract location from transcription"
    
    def translate_voice_reports(self, request, queryset):
        """Admin action to translate voice reports from regional languages to English"""
        translated_count = 0
        already_english = 0
        failed_count = 0
        
        for report in queryset:
            if not report.audio_transcription or report.audio_transcription.strip() in ['', 'Pending transcription from Twilio...']:
                continue
            
            try:
                result = report.translate_transcription()
                
                if result:
                    if result.get('needs_translation'):
                        translated_count += 1
                        self.message_user(
                            request,
                            f'✓ Translated {report.report_id} from {result.get("source_language_name", "Unknown")} to English',
                            messages.SUCCESS
                        )
                    else:
                        already_english += 1
                else:
                    failed_count += 1
            except Exception as e:
                failed_count += 1
                self.message_user(
                    request,
                    f'✗ Translation failed for {report.report_id}: {str(e)}',
                    messages.ERROR
                )
        
        summary_msg = f'Translation complete: {translated_count} translated, {already_english} already in English'
        if failed_count > 0:
            summary_msg += f', {failed_count} failed'
        
        self.message_user(request, summary_msg, messages.INFO)
    translate_voice_reports.short_description = "🌐 Translate voice reports to English"
    
    def mark_as_garbled_transcription(self, request, queryset):
        """
        Admin action to mark garbled Twilio transcriptions and flag for manual review
        Use this when transcription is nonsensical English but actual speech was Telugu/Hindi
        """
        updated_count = 0
        
        for report in queryset:
            # Update status to indicate garbled transcription
            report.admin_notes = (report.admin_notes or '') + '\n\n[ADMIN NOTE] Twilio transcription is garbled/incorrect. Original speech likely in Telugu/Hindi. Requires manual transcription or re-recording.'
            report.status = 'received'  # Reset to received for re-processing
            
            # Clear incorrect language detection
            report.original_language = 'unknown'
            report.original_language_name = 'Unknown (garbled transcription)'
            report.needs_translation = False
            report.english_translation = ''
            
            report.save()
            updated_count += 1
        
        self.message_user(
            request,
            f'Marked {updated_count} report(s) as having garbled transcription. Status reset to "Received" for manual review.',
            messages.WARNING
        )
    mark_as_garbled_transcription.short_description = "⚠️ Mark as garbled transcription (needs manual review)"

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


# ==================== WHATSAPP ALERTS ====================

@admin.register(WhatsAppAlert, site=admin_site)
class WhatsAppAlertAdmin(admin.ModelAdmin):
    """Admin interface for WhatsApp Alerts"""
    list_display = ['phone_number_display', 'hazard_type', 'severity_badge', 'location', 'status_badge', 'sent_at']
    list_filter = ['status', 'severity', 'hazard_type', 'sent_at']
    search_fields = ['phone_number', 'location', 'hazard_type', 'user__username', 'twilio_sid']
    readonly_fields = ['twilio_sid', 'sent_at', 'delivered_at', 'read_at', 'message_preview']
    date_hierarchy = 'sent_at'
    
    fieldsets = (
        ('Alert Information', {
            'fields': ('user', 'phone_number', 'twilio_sid', 'status')
        }),
        ('Hazard Details', {
            'fields': ('hazard_type', 'severity', 'location', 'description')
        }),
        ('Message Content', {
            'fields': ('message', 'message_preview')
        }),
        ('Delivery Status', {
            'fields': ('sent_at', 'delivered_at', 'read_at', 'error_message')
        }),
        ('Retry Information', {
            'fields': ('retry_count',)
        }),
    )
    
    def phone_number_display(self, obj):
        """Display phone number nicely"""
        return format_html(
            '<a href="https://wa.me/{}" target="_blank" style="color: #25D366; text-decoration: none;">'
            '<i class="fas fa-whatsapp"></i> {}</a>',
            obj.phone_number.replace('whatsapp:', '').replace('+', ''),
            obj.phone_number
        )
    phone_number_display.short_description = 'Phone (WhatsApp)'
    
    def severity_badge(self, obj):
        """Display severity with color badge"""
        colors = {
            'low': '#28a745',
            'medium': '#ffc107',
            'high': '#fd7e14',
            'critical': '#dc3545'
        }
        color = colors.get(obj.severity, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 10px; border-radius: 3px; font-weight: bold;">{}</span>',
            color, obj.get_severity_display()
        )
    severity_badge.short_description = 'Severity'
    
    def status_badge(self, obj):
        """Display status with color badge"""
        status_colors = {
            'pending': '#6c757d',
            'sent': '#007bff',
            'delivered': '#28a745',
            'read': '#17a2b8',
            'failed': '#dc3545'
        }
        color = status_colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 10px; border-radius: 3px; font-weight: bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def message_preview(self, obj):
        """Display message preview"""
        return format_html(
            '<div style="background: #f8f9fa; padding: 15px; border-radius: 8px; border-left: 4px solid #007bff; white-space: pre-wrap; font-family: monospace;">{}</div>',
            obj.message
        )
    message_preview.short_description = 'Message Content'
    
    def has_add_permission(self, request):
        """Prevent manual creation - alerts are created automatically"""
        return False
    
    actions = ['mark_delivered', 'mark_read', 'retry_failed']
    
    def mark_delivered(self, request, queryset):
        """Action to mark alerts as delivered"""
        updated = 0
        for alert in queryset.filter(status__in=['sent', 'pending']):
            alert.mark_delivered()
            updated += 1
        self.message_user(request, f'{updated} alerts marked as delivered.')
    mark_delivered.short_description = "Mark selected as delivered"
    
    def mark_read(self, request, queryset):
        """Action to mark alerts as read"""
        updated = 0
        for alert in queryset.filter(status__in=['delivered', 'sent']):
            alert.mark_read()
            updated += 1
        self.message_user(request, f'{updated} alerts marked as read.')
    mark_read.short_description = "Mark selected as read"
    
    def retry_failed(self, request, queryset):
        """Action to retry failed alerts"""
        from .whatsapp_alerts import WhatsAppAlertService
        
        failed_alerts = queryset.filter(status='failed')
        retry_count = 0
        
        service = WhatsAppAlertService()
        
        for alert in failed_alerts:
            try:
                if alert.retry_count < 3:  # Max 3 retries
                    # Resend the alert
                    response = service.client.messages.create(
                        from_=service.twilio_whatsapp_number,
                        to=f'whatsapp:{alert.phone_number.replace("whatsapp:", "")}',
                        body=alert.message
                    )
                    alert.status = 'sent'
                    alert.twilio_sid = response.sid
                    alert.retry_count += 1
                    alert.error_message = ''
                    alert.save()
                    retry_count += 1
            except Exception as e:
                alert.error_message = str(e)
                alert.retry_count += 1
                alert.save()
        
        self.message_user(request, f'Retried {retry_count} alerts.')
    retry_failed.short_description = "Retry sending failed alerts"
