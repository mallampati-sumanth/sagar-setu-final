from rest_framework import serializers
from .models import SMSReport, VoiceCallReport, MessageTemplate

class SMSReportSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    hazard_type_display = serializers.CharField(source='get_hazard_type_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    
    class Meta:
        model = SMSReport
        fields = [
            'id', 'phone_number', 'original_message', 'hazard_type', 'hazard_type_display',
            'location_name', 'latitude', 'longitude', 'severity', 'severity_display',
            'description', 'status', 'status_display', 'received_at', 'processed_at',
            'admin_notes'
        ]
        read_only_fields = ['id', 'received_at', 'processed_at']

class VoiceCallReportSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    hazard_type_display = serializers.CharField(source='get_hazard_type_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    duration_formatted = serializers.SerializerMethodField()
    
    class Meta:
        model = VoiceCallReport
        fields = [
            'id', 'phone_number', 'call_sid', 'audio_file', 'transcription',
            'confidence_score', 'language', 'duration', 'duration_formatted',
            'hazard_type', 'hazard_type_display', 'location_name', 'latitude', 'longitude',
            'severity', 'severity_display', 'description', 'status', 'status_display',
            'received_at', 'processed_at', 'admin_notes'
        ]
        read_only_fields = ['id', 'received_at', 'processed_at']
    
    def get_duration_formatted(self, obj):
        if obj.duration:
            minutes, seconds = divmod(obj.duration, 60)
            return f"{int(minutes)}:{int(seconds):02d}"
        return "0:00"

class MessageTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageTemplate
        fields = ['id', 'template_type', 'language', 'content', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']