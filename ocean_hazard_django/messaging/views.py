import json
import logging
from datetime import datetime, timedelta
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404
from django.contrib import messages
from django.core.files.base import ContentFile
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
import re
import requests
from requests.auth import HTTPBasicAuth

from .models import (
    SMSReport, VoiceCallReport, MessageTemplate, 
    SMSConfiguration, iVoiceConfiguration
)
from .serializers import SMSReportSerializer, VoiceCallReportSerializer

logger = logging.getLogger(__name__)

@csrf_exempt
def test_endpoint(request):
    """Test endpoint to verify ngrok connection"""
    return JsonResponse({
        'status': 'success',
        'message': 'Ngrok connection working!',
        'method': request.method,
        'path': request.path
    })

@csrf_exempt
@require_POST
def sms_webhook(request):
    """
    Webhook endpoint to receive SMS messages from service providers
    Supports TextLocal, MSG91, Twilio formats
    """
    try:
        # Get SMS configuration
        sms_config = SMSConfiguration.objects.filter(is_active=True).first()
        if not sms_config:
            logger.error("No active SMS configuration found")
            return JsonResponse({'error': 'SMS service not configured'}, status=500)
        
        # Parse incoming SMS based on provider
        provider = sms_config.provider.lower()
        
        if provider == 'textlocal':
            phone_number = request.POST.get('sender')
            message_text = request.POST.get('content')
            received_time = request.POST.get('inNumber')
            
        elif provider == 'msg91':
            phone_number = request.POST.get('mobiles')
            message_text = request.POST.get('text')
            received_time = datetime.now()
            
        elif provider == 'twilio':
            phone_number = request.POST.get('From')
            message_text = request.POST.get('Body')
            received_time = datetime.now()
            
        else:
            # Generic format
            phone_number = request.POST.get('phone') or request.POST.get('from')
            message_text = request.POST.get('message') or request.POST.get('text')
            received_time = datetime.now()
        
        if not phone_number or not message_text:
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        
        # Clean phone number
        phone_number = clean_phone_number(phone_number)
        
        # Check if this is a new conversation - send welcome message
        existing_reports = SMSReport.objects.filter(phone_number=phone_number).exists()
        
        if not existing_reports:
            # Send welcome message and format guide
            send_welcome_sms(phone_number)
            return JsonResponse({'status': 'welcome_sent'})
        
        # Parse the SMS message for hazard information
        parsed_data = parse_sms_message(message_text)
        
        if not parsed_data:
            # Send format guide if message doesn't match expected format
            send_format_guide_sms(phone_number)
            return JsonResponse({'status': 'format_guide_sent'})
        
        # Create SMS report
        sms_report = SMSReport.objects.create(
            phone_number=phone_number,
            message_text=message_text,
            hazard_type=parsed_data.get('hazard_type', 'other'),
            location=parsed_data.get('location', ''),
            severity=parsed_data.get('severity', 'medium'),
            description=parsed_data.get('description', ''),
            latitude=parsed_data.get('latitude'),
            longitude=parsed_data.get('longitude'),
            status='received'
        )
        
        # Send confirmation SMS
        send_confirmation_sms(phone_number, sms_report.id)
        
        logger.info(f"SMS report created: {sms_report.id} from {phone_number}")
        return JsonResponse({'status': 'success', 'report_id': sms_report.id})
        
    except Exception as e:
        logger.error(f"SMS webhook error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

@csrf_exempt
@require_POST  
def voice_webhook(request):
    """
    Webhook endpoint to receive voice calls from Twilio
    """
    from datetime import timedelta
    import traceback
    
    try:
        # Log incoming call
        logger.info("=" * 80)
        logger.info("VOICE WEBHOOK RECEIVED")
        logger.info(f"POST data: {request.POST.dict()}")
        logger.info("=" * 80)
        
        # Get data from Twilio
        phone_number = request.POST.get('From', '')
        call_sid = request.POST.get('CallSid', '')
        
        logger.info(f"Creating VoiceCallReport - From: {phone_number}, CallSid: {call_sid}")
        
        # Create voice report with all required fields
        voice_report = VoiceCallReport.objects.create(
            phone_number=phone_number,
            call_sid=call_sid,
            caller_name='',
            call_duration=timedelta(seconds=0),
            audio_transcription='',
            description='',
            status='received'
        )
        
        logger.info(f"✅ Created VoiceCallReport ID: {voice_report.id}, Report ID: {voice_report.report_id}, CallSid: {voice_report.call_sid}")
        logger.info("=" * 80)
        
        # Return TwiML to record the call
        twiml = '''<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="alice" language="hi-IN">नमस्कार। कृपया समुद्री खतरे की रिपोर्ट करें। बीप के बाद बोलना शुरू करें।</Say>
    <Record 
        timeout="10" 
        transcribe="true" 
        transcribeCallback="https://04b709420ed2.ngrok-free.app/messaging/voice/recording/"
        recordingStatusCallback="https://04b709420ed2.ngrok-free.app/messaging/voice/recording/"
        maxLength="60"
    />
    <Say voice="alice" language="hi-IN">धन्यवाद। आपकी रिपोर्ट प्राप्त हुई है।</Say>
</Response>'''
        
        return HttpResponse(twiml, content_type='text/xml')
        
    except Exception as e:
        logger.error(f"Voice webhook error: {str(e)}")
        logger.error(traceback.format_exc())
        return JsonResponse({'error': str(e)}, status=500)
        
        # Return TwiML response for Twilio (default provider)
        twiml_response = f'''<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say voice="alice" language="hi-IN">नमस्कार। कृपया समुद्री खतरे की रिपोर्ट करें। बीप के बाद बोलना शुरू करें।</Say>
    <Record 
        timeout="30" 
        transcribe="true" 
        transcribeCallback="https://04b709420ed2.ngrok-free.app/messaging/voice/recording/"
        recordingStatusCallback="https://04b709420ed2.ngrok-free.app/messaging/voice/recording/"
        maxLength="180"
    />
    <Say voice="alice" language="hi-IN">धन्यवाद। आपकी रिपोर्ट प्राप्त हुई है।</Say>
</Response>'''
        return HttpResponse(twiml_response, content_type='text/xml')
        
    except Exception as e:
        logger.error(f"Voice webhook error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return JsonResponse({'error': 'Internal server error'}, status=500)

@csrf_exempt
@require_POST
def voice_recording_webhook(request):
    """
    Webhook to receive voice recording and transcription
    """
    try:
        # Log all received data
        logger.info("=" * 80)
        logger.info("RECORDING WEBHOOK RECEIVED")
        logger.info(f"POST data: {request.POST.dict()}")
        logger.info("=" * 80)
        
        call_sid = request.POST.get('CallSid') or request.POST.get('call_id')
        recording_url = request.POST.get('RecordingUrl') or request.POST.get('recording_url')
        transcription = request.POST.get('TranscriptionText', '')
        duration = request.POST.get('RecordingDuration', 0)
        
        logger.info(f"Extracted - CallSid: {call_sid}, RecordingUrl: {recording_url}, Duration: {duration}")
        
        if not call_sid:
            logger.error("Missing call SID!")
            return JsonResponse({'error': 'Missing call SID'}, status=400)
        
        # Find the voice report
        logger.info(f"Searching for VoiceCallReport with call_sid: {call_sid}")
        voice_report = VoiceCallReport.objects.filter(call_sid=call_sid).first()
        
        if not voice_report:
            logger.warning(f"Voice report not found for call_sid: {call_sid}")
            logger.info(f"Existing call_sids in database: {list(VoiceCallReport.objects.values_list('call_sid', flat=True))}")
            return JsonResponse({'error': 'Voice report not found'}, status=404)
        
        # Update voice report with recording details
        voice_report.recording_url = recording_url
        voice_report.audio_transcription = transcription
        
        # Download the recording from Twilio
        if recording_url:
            try:
                logger.info(f"Downloading recording from: {recording_url}")
                
                # Twilio credentials from settings
                from django.conf import settings
                TWILIO_ACCOUNT_SID = getattr(settings, 'TWILIO_ACCOUNT_SID', 'AC48be26f3954b03c7adf671c504d20eaa')
                TWILIO_AUTH_TOKEN = getattr(settings, 'TWILIO_AUTH_TOKEN', None)
                
                if not TWILIO_AUTH_TOKEN:
                    logger.error("TWILIO_AUTH_TOKEN not configured in settings!")
                    # Continue without downloading - at least save the URL
                else:
                    # Download the recording with authentication
                    response = requests.get(
                        recording_url,
                        auth=HTTPBasicAuth(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN),
                        stream=True,
                        timeout=30
                    )
                    
                    if response.status_code == 200:
                        # Generate filename from call_sid
                        filename = f"{call_sid}_{voice_report.report_id}.mp3"
                        
                        # Save to audio_file field
                        voice_report.audio_file.save(
                            filename,
                            ContentFile(response.content),
                            save=False
                        )
                        logger.info(f"✅ Recording downloaded and saved: {filename}")
                    else:
                        logger.error(f"Failed to download recording: {response.status_code}")
            except Exception as download_error:
                logger.error(f"Error downloading recording: {download_error}")
                import traceback
                logger.error(traceback.format_exc())
        
        # Update call duration
        if duration:
            try:
                voice_report.call_duration = timedelta(seconds=int(duration))
            except:
                pass
        
        # Update status
        voice_report.status = 'transcribed' if transcription else 'received'
        
        # Parse transcription for hazard information (optional)
        if transcription:
            try:
                parsed_data = parse_voice_transcription(transcription)
                voice_report.hazard_type = parsed_data.get('hazard_type', 'other')
                voice_report.location = parsed_data.get('location', '')
                voice_report.severity = parsed_data.get('severity', 'medium')
                voice_report.description = transcription
            except Exception as parse_error:
                logger.error(f"Error parsing transcription: {parse_error}")
                voice_report.description = transcription
        
        voice_report.save()
        
        logger.info(f"✅ Voice recording successfully saved to report ID: {voice_report.id}")
        logger.info(f"Recording URL: {voice_report.recording_url}")
        logger.info(f"Call Duration: {voice_report.call_duration}")
        logger.info("=" * 80)
        
        return JsonResponse({'status': 'success'})
        
    except Exception as e:
        logger.error(f"Voice recording webhook error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return JsonResponse({'error': 'Internal server error'}, status=500)

@staff_member_required
@require_POST
def update_report_status(request):
    """
    Admin endpoint to update SMS/Voice report status
    """
    try:
        report_id = request.POST.get('report_id')
        new_status = request.POST.get('status')
        
        if not report_id or not new_status:
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        
        # Try SMS report first
        sms_report = SMSReport.objects.filter(id=report_id).first()
        if sms_report:
            sms_report.status = new_status
            sms_report.processed_at = datetime.now()
            sms_report.save()
            
            # Send status update SMS
            send_status_update_sms(sms_report.phone_number, new_status, sms_report.id)
            return JsonResponse({'success': True, 'type': 'sms'})
        
        # Try voice report
        voice_report = VoiceCallReport.objects.filter(id=report_id).first()
        if voice_report:
            voice_report.status = new_status
            voice_report.processed_at = datetime.now()
            voice_report.save()
            
            # Send status update SMS (voice reports get SMS confirmation)
            send_status_update_sms(voice_report.phone_number, new_status, voice_report.id)
            return JsonResponse({'success': True, 'type': 'voice'})
        
        return JsonResponse({'error': 'Report not found'}, status=404)
        
    except Exception as e:
        logger.error(f"Update status error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

@staff_member_required
@require_POST
def bulk_update_status(request):
    """
    Admin endpoint for bulk status updates
    """
    try:
        report_ids = json.loads(request.POST.get('report_ids', '[]'))
        new_status = request.POST.get('status')
        
        if not report_ids or not new_status:
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        
        updated_count = 0
        
        # Update SMS reports
        sms_reports = SMSReport.objects.filter(id__in=report_ids)
        for report in sms_reports:
            report.status = new_status
            report.processed_at = datetime.now()
            report.save()
            send_status_update_sms(report.phone_number, new_status, report.id)
            updated_count += 1
        
        # Update Voice reports  
        voice_reports = VoiceCallReport.objects.filter(id__in=report_ids)
        for report in voice_reports:
            report.status = new_status
            report.processed_at = datetime.now()
            report.save()
            send_status_update_sms(report.phone_number, new_status, report.id)
            updated_count += 1
        
        return JsonResponse({'success': True, 'updated_count': updated_count})
        
    except Exception as e:
        logger.error(f"Bulk update error: {str(e)}")
        return JsonResponse({'error': 'Internal server error'}, status=500)

def send_sms(phone_number, message, template_type=None):
    """
    Send SMS using configured provider
    """
    try:
        sms_config = SMSConfiguration.objects.filter(is_active=True).first()
        if not sms_config:
            logger.info(f"Demo SMS to {phone_number}: {message}")
            return True  # For demo purposes, return success
        
        # Use template if specified
        if template_type:
            template = MessageTemplate.objects.filter(
                message_type=template_type,
                is_active=True
            ).first()
            if template:
                message = template.template_text
        
        # Send via configured provider
        provider = sms_config.provider.lower()
        
        if provider == 'textlocal':
            return send_textlocal_sms(phone_number, message, sms_config)
        elif provider == 'msg91':
            return send_msg91_sms(phone_number, message, sms_config)
        elif provider == 'twilio':
            return send_twilio_sms(phone_number, message, sms_config)
        
        logger.error(f"Unsupported SMS provider: {provider}")
        return False
        
    except Exception as e:
        logger.error(f"Send SMS error: {str(e)}")
        return False

@api_view(['POST'])
def send_sms_api(request):
    """API endpoint to send SMS"""
    phone_number = request.data.get('phone_number')
    message = request.data.get('message')
    template_type = request.data.get('template_type')
    
    if not phone_number or not message:
        return Response({'error': 'Missing phone_number or message'}, status=400)
    
    success = send_sms(phone_number, message, template_type)
    return Response({'success': success})

@require_http_methods(["GET"])
def demo_send_sms(request):
    """Demo endpoint to test SMS sending"""
    phone_number = request.GET.get('phone', '+919876543210')
    message = request.GET.get('message', 'Test message from SagarSetu')
    
    success = send_sms(phone_number, message)
    
    return JsonResponse({
        'success': success,
        'message': f'Demo SMS sent to {phone_number}',
        'content': message
    })

@require_http_methods(["GET"])  
def demo_simulate_call(request):
    """Demo endpoint to simulate voice call"""
    phone_number = request.GET.get('phone', '+918765432109')
    
    # Create a demo voice report
    voice_report = VoiceCallReport.objects.create(
        phone_number=phone_number,
        caller_name='Demo Caller',
        call_duration=timedelta(minutes=1, seconds=45),
        audio_transcription='This is a demo voice report about coastal erosion near the beach area',
        transcription_confidence=0.95,
        hazard_type='coastal_erosion',
        severity='medium',
        location='Demo Beach',
        latitude=15.2993,
        longitude=74.1240,
        detected_language='en',
        status='received'
    )
    
    return JsonResponse({
        'success': True,
        'message': f'Demo voice report created',
        'report_id': voice_report.report_id,
        'transcription': voice_report.audio_transcription
    })

# Helper functions

def clean_phone_number(phone):
    """Clean and format phone number"""
    phone = re.sub(r'[^\d+]', '', phone)
    if phone.startswith('+91'):
        return phone
    elif phone.startswith('91'):
        return '+' + phone
    elif phone.startswith('0'):
        return '+91' + phone[1:]
    else:
        return '+91' + phone

def parse_sms_message(message):
    """Parse SMS message for hazard information"""
    # Expected format: "HAZARD LOCATION SEVERITY DESCRIPTION"
    # Example: "CYCLONE MUMBAI HIGH Strong winds and heavy rain expected"
    
    message = message.upper().strip()
    parts = message.split()
    
    if len(parts) < 3:
        return None
    
    hazard_types = ['CYCLONE', 'TSUNAMI', 'STORM', 'FLOOD', 'HURRICANE']
    severity_levels = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
    
    hazard_type = 'other'
    location = ''
    severity = 'medium'
    description = ''
    
    # Find hazard type
    for i, part in enumerate(parts):
        if part in hazard_types:
            hazard_type = part.lower()
            break
    
    # Extract location (assume it's after hazard type)
    if i + 1 < len(parts):
        location = parts[i + 1]
    
    # Find severity
    for part in parts:
        if part in severity_levels:
            severity = part.lower()
            break
    
    # Description is remaining text
    if i + 2 < len(parts):
        description = ' '.join(parts[i + 2:])
    
    return {
        'hazard_type': hazard_type,
        'location': location,
        'severity': severity,
        'description': description
    }

def parse_voice_transcription(transcription):
    """Parse voice transcription for hazard information"""
    # Similar logic to SMS parsing but more flexible for natural speech
    transcription_upper = transcription.upper()
    
    hazard_keywords = {
        'CYCLONE': ['CYCLONE', 'HURRICANE', 'STORM'],
        'TSUNAMI': ['TSUNAMI', 'TIDAL WAVE'],
        'FLOOD': ['FLOOD', 'FLOODING', 'WATER'],
        'STORM': ['STORM', 'THUNDER', 'LIGHTNING']
    }
    
    severity_keywords = {
        'high': ['HIGH', 'SEVERE', 'DANGEROUS', 'CRITICAL'],
        'medium': ['MEDIUM', 'MODERATE'],
        'low': ['LOW', 'MINOR', 'LIGHT']
    }
    
    hazard_type = 'other'
    severity = 'medium'
    location = ''
    
    # Find hazard type
    for htype, keywords in hazard_keywords.items():
        if any(keyword in transcription_upper for keyword in keywords):
            hazard_type = htype.lower()
            break
    
    # Find severity
    for sev, keywords in severity_keywords.items():
        if any(keyword in transcription_upper for keyword in keywords):
            severity = sev
            break
    
    # Extract location from transcription using multiple patterns
    location = extract_location_from_text(transcription)
    
    return {
        'hazard_type': hazard_type,
        'severity': severity,
        'location': location,
        'description': transcription
    }


def extract_location_from_text(text):
    """
    Extract location information from natural speech text.
    Handles multiple patterns:
    - "at [location]"
    - "in [location]"
    - "near [location]"
    - "[location] beach/port/village/etc"
    - Direct place names (Indian coastal cities/towns)
    """
    import re
    
    # Convert to original case for better matching
    location = ''
    
    # Pattern 1: Location indicators (at, in, near, from)
    location_patterns = [
        r'(?:at|in|near|from|around)\s+([A-Za-z\s]+?)(?:\s+(?:beach|port|village|town|city|coast|area|region|district|taluk|mandal)|[,.]|$)',
        r'(?:location|place|spot)\s+(?:is|:)?\s*([A-Za-z\s]+?)(?:[,.]|$)',
        r'I am (?:at|in|near)\s+([A-Za-z\s]+?)(?:[,.]|$)',
    ]
    
    for pattern in location_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            location = match.group(1).strip()
            break
    
    # Pattern 2: Known Indian coastal cities/towns
    # List of major coastal locations in India
    coastal_locations = [
        'Mumbai', 'Chennai', 'Kolkata', 'Visakhapatnam', 'Vizag', 'Kochi', 'Cochin',
        'Mangalore', 'Goa', 'Panaji', 'Panjim', 'Thiruvananthapuram', 'Trivandrum',
        'Kozhikode', 'Calicut', 'Surat', 'Daman', 'Diu', 'Pondicherry', 'Puducherry',
        'Kakinada', 'Machilipatnam', 'Nellore', 'Rajahmundry', 'Puri', 'Paradip',
        'Digha', 'Karwar', 'Udupi', 'Kannur', 'Alappuzha', 'Alleppey', 'Kollam',
        'Varkala', 'Kovalam', 'Rameswaram', 'Tuticorin', 'Nagapattinam', 'Cuddalore',
        'Mahabalipuram', 'Ennore', 'Veraval', 'Porbandar', 'Dwarka', 'Okha',
        'Mandvi', 'Ratnagiri', 'Vengurla', 'Malvan', 'Alibag', 'Dahanu', 'Bhavnagar',
        'Dwarka', 'Jamnagar', 'Morbi', 'Mundra', 'Kandla', 'Rann of Kutch',
        'Andaman', 'Nicobar', 'Port Blair', 'Havelock', 'Neil Island',
        'Lakshadweep', 'Kavaratti', 'Agatti', 'Minicoy'
    ]
    
    # Check if any coastal location is mentioned in the text
    if not location:
        text_upper = text.upper()
        for loc in coastal_locations:
            if loc.upper() in text_upper:
                location = loc
                break
    
    # Pattern 3: Extract any capitalized words that might be place names
    # Only if no location found yet
    if not location:
        # Look for sequences of capitalized words (likely place names)
        capitalized_pattern = r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b'
        matches = re.findall(capitalized_pattern, text)
        # Filter out common words and keep potential location names
        common_words = {'I', 'AM', 'THE', 'A', 'AN', 'IS', 'AT', 'IN', 'NEAR', 'FROM', 'THERE', 'HERE'}
        for match in matches:
            if match.upper() not in common_words and len(match) > 2:
                location = match
                break
    
    # Clean up location string
    if location:
        # Remove extra whitespace
        location = ' '.join(location.split())
        # Limit length
        if len(location) > 100:
            location = location[:100]
    
    return location

def send_welcome_sms(phone_number):
    """Send welcome message to new users"""
    send_sms(phone_number, '', 'welcome')

def send_format_guide_sms(phone_number):
    """Send format guide SMS"""
    send_sms(phone_number, '', 'format_guide')

def send_confirmation_sms(phone_number, report_id):
    """Send confirmation SMS"""
    template = MessageTemplate.objects.filter(
        template_type='confirmation',
        is_active=True
    ).first()
    
    if template:
        message = template.content.format(report_id=report_id)
        send_sms(phone_number, message)

def send_status_update_sms(phone_number, status, report_id):
    """Send status update SMS"""
    template_type = 'approval' if status == 'approved' else 'rejection'
    template = MessageTemplate.objects.filter(
        template_type=template_type,
        is_active=True
    ).first()
    
    if template:
        message = template.content.format(
            report_id=report_id,
            status=status
        )
        send_sms(phone_number, message)

def send_textlocal_sms(phone_number, message, config):
    """Send SMS via TextLocal"""
    # Implementation depends on TextLocal API
    pass

def send_msg91_sms(phone_number, message, config):
    """Send SMS via MSG91"""
    # Implementation depends on MSG91 API
    pass

def send_twilio_sms(phone_number, message, config):
    """Send SMS via Twilio"""
    # Implementation depends on Twilio API
    pass

# API Views for mobile apps

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_sms_reports(request):
    """API endpoint to get SMS reports"""
    reports = SMSReport.objects.all().order_by('-received_at')
    serializer = SMSReportSerializer(reports, many=True)
    return Response(serializer.data)

@api_view(['GET'])  
@permission_classes([IsAuthenticated])
def api_voice_reports(request):
    """API endpoint to get voice reports"""
    reports = VoiceCallReport.objects.all().order_by('-received_at')
    serializer = VoiceCallReportSerializer(reports, many=True)
    return Response(serializer.data)

@api_view(['GET'])
def api_message_templates(request):
    """API endpoint to get message templates"""
    templates = MessageTemplate.objects.filter(is_active=True)
    data = [{
        'type': t.template_type,
        'language': t.language,
        'content': t.content
    } for t in templates]
    return Response(data)