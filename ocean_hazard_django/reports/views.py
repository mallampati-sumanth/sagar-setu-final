from rest_framework import viewsets, filters, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly, IsAdminUser, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.conf import settings
from .models import Report, ReportImage, ReportComment, HardwareDeviceReport
from .serializers import (
    ReportSerializer, ReportDetailSerializer, ReportCreateSerializer,
    ReportImageSerializer, ReportCommentSerializer, ReportGeoJSONSerializer
)


class ReportViewSet(viewsets.ModelViewSet):
    """ViewSet for Report model"""
    queryset = Report.objects.all().select_related('reported_by', 'verified_by')
    serializer_class = ReportSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['report_type', 'severity', 'status', 'verified', 'reported_by']
    search_fields = ['title', 'description', 'location']
    ordering_fields = ['date_reported', 'priority_score', 'severity']
    ordering = ['-date_reported']
    
    def get_serializer_class(self):
        """Use appropriate serializer based on action"""
        if self.action == 'create':
            return ReportCreateSerializer
        elif self.action == 'retrieve':
            return ReportDetailSerializer
        return ReportSerializer
    
    def get_queryset(self):
        """Filter queryset based on user permissions"""
        queryset = super().get_queryset()
        
        # Non-authenticated users only see verified reports
        if not self.request.user.is_authenticated:
            return queryset.filter(verified=True)
        
        # Regular users see verified + their own reports
        if not self.request.user.is_staff:
            return queryset.filter(
                verified=True
            ) | queryset.filter(
                reported_by=self.request.user
            )
        
        # Staff see everything
        return queryset
    
    def perform_create(self, serializer):
        """Set reported_by to current user"""
        serializer.save(reported_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending reports (staff only)"""
        if not request.user.is_staff:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        pending = self.queryset.filter(status='pending')
        serializer = self.get_serializer(pending, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def critical(self, request):
        """Get critical severity reports"""
        critical = self.queryset.filter(severity='critical', verified=True)
        serializer = self.get_serializer(critical, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def geojson(self, request):
        """Get reports as GeoJSON for mapping"""
        reports = self.get_queryset().filter(verified=True)
        
        # Apply filters
        report_type = request.query_params.get('report_type')
        severity = request.query_params.get('severity')
        
        if report_type:
            reports = reports.filter(report_type=report_type)
        if severity:
            reports = reports.filter(severity=severity)
        
        serializer = ReportGeoJSONSerializer(reports, many=True)
        
        return Response({
            'type': 'FeatureCollection',
            'features': serializer.data
        })
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def verify(self, request, pk=None):
        """Verify a report (admin only)"""
        report = self.get_object()
        report.verified = True
        report.verified_by = request.user
        report.verification_date = timezone.now()
        report.status = 'verified'
        report.save()
        
        serializer = self.get_serializer(report)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def resolve(self, request, pk=None):
        """Mark report as resolved"""
        report = self.get_object()
        report.status = 'resolved'
        report.resolved_date = timezone.now()
        report.resolution_notes = request.data.get('resolution_notes', '')
        report.save()
        
        serializer = self.get_serializer(report)
        return Response(serializer.data)


class ReportImageViewSet(viewsets.ModelViewSet):
    """ViewSet for ReportImage model"""
    queryset = ReportImage.objects.all().select_related('report')
    serializer_class = ReportImageSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['report', 'has_geotag', 'location_verified']


class ReportCommentViewSet(viewsets.ModelViewSet):
    """ViewSet for ReportComment model"""
    queryset = ReportComment.objects.all().select_related('report', 'author')
    serializer_class = ReportCommentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['report', 'author']
    ordering = ['-created_at']
    
    def perform_create(self, serializer):
        """Set author to current user"""
        serializer.save(author=self.request.user)


# ====================================
# Hardware Device API Endpoints
# For ESP8266/ESP32 IoT Devices
# ====================================

@api_view(['POST'])
@permission_classes([AllowAny])  # No auth needed for IoT devices
def hardware_device_alert(request):
    """
    Receive emergency alerts from ESP8266/ESP32 hardware devices
    For people WITHOUT mobile phones
    
    Expected JSON payload:
    {
        "device_id": "IR_REMOTE_001",
        "hazard_type": "cyclone",
        "latitude": 16.5062,
        "longitude": 80.6480,
        "hazard_code": "1",  // optional
        "led_confirmed": true,  // optional
        "buzzer_confirmed": true  // optional
    }
    """
    try:
        data = request.data
        
        # Extract data from ESP8266 POST request
        device_id = data.get('device_id', 'UNKNOWN_DEVICE')
        hazard_type = data.get('hazard_type', 'emergency')
        latitude = float(data.get('latitude', 0.0))
        longitude = float(data.get('longitude', 0.0))
        hazard_code = data.get('hazard_code', '')
        led_confirmed = data.get('led_confirmed', False)
        buzzer_confirmed = data.get('buzzer_confirmed', False)
        
        # Validate coordinates
        if latitude == 0.0 or longitude == 0.0:
            return Response({
                'status': 'error',
                'message': 'Invalid GPS coordinates'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create hardware device report
        hardware_report = HardwareDeviceReport.objects.create(
            device_id=device_id,
            device_type='ESP8266',
            hazard_type=hazard_type,
            hazard_code=hazard_code,
            latitude=latitude,
            longitude=longitude,
            status='pending',
            led_pattern_confirmed=led_confirmed,
            buzzer_confirmed=buzzer_confirmed,
            alert_time=timezone.now()
        )
        
        return Response({
            'status': 'success',
            'message': 'Hardware alert received successfully',
            'report_id': hardware_report.pk,
            'device_id': device_id,
            'hazard_type': hazard_type,
            'timestamp': hardware_report.alert_time.isoformat()
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({
            'status': 'error',
            'message': f'Failed to process alert: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def keypad_device_alert(request):
    """
    Receive alerts from keypad emergency boxes
    Handles numeric codes (1-9) for different hazard types
    """
    try:
        data = request.data
        
        device_id = data.get('device_id', 'KEYPAD_UNKNOWN')
        hazard_code = data.get('hazard_code', '0')
        latitude = float(data.get('latitude', 0.0))
        longitude = float(data.get('longitude', 0.0))
        
        # Map hazard codes to types
        hazard_map = {
            '1': 'cyclone',
            '2': 'tsunami',
            '3': 'storm',
            '4': 'flood',
            '5': 'pollution',
            '6': 'accident',
            '7': 'erosion',
            '8': 'jellyfish',
            '9': 'debris'
        }
        
        hazard_type = hazard_map.get(hazard_code, 'emergency')
        
        hardware_report = HardwareDeviceReport.objects.create(
            device_id=device_id,
            device_type='KEYPAD_BOX',
            hazard_type=hazard_type,
            hazard_code=hazard_code,
            latitude=latitude,
            longitude=longitude,
            status='pending',
            alert_time=timezone.now()
        )
        
        return Response({
            'status': 'success',
            'message': f'Keypad alert {hazard_code} received',
            'report_id': hardware_report.pk,
            'hazard_type': hazard_type
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({
            'status': 'error',
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def remote_device_alert(request):
    """
    Receive alerts from IR remote control systems
    """
    try:
        data = request.data
        
        device_id = data.get('device_id', 'IR_REMOTE_UNKNOWN')
        hazard_type = data.get('hazard_type', 'emergency')
        latitude = float(data.get('latitude', 0.0))
        longitude = float(data.get('longitude', 0.0))
        
        hardware_report = HardwareDeviceReport.objects.create(
            device_id=device_id,
            device_type='IR_REMOTE',
            hazard_type=hazard_type,
            latitude=latitude,
            longitude=longitude,
            status='pending',
            led_pattern_confirmed=True,  # IR remote always confirms
            buzzer_confirmed=True,
            alert_time=timezone.now()
        )
        
        return Response({
            'status': 'success',
            'message': 'IR remote alert received',
            'report_id': hardware_report.pk
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({
            'status': 'error',
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def voice_webhook(request):
    """
    Twilio Voice webhook - records caller's voice message and forwards to admin
    """
    from django.http import HttpResponse
    from twilio.twiml.voice_response import VoiceResponse
    from messaging.models import VoiceCallReport
    from datetime import timedelta
    
    response = VoiceResponse()
    
    # Check if this is a recording callback
    recording_url = request.POST.get('RecordingUrl', None)
    recording_duration = request.POST.get('RecordingDuration', '0')
    caller = request.POST.get('From', 'Unknown')
    call_sid = request.POST.get('CallSid', '')
    
    print(f"🎙️ VOICE WEBHOOK CALLED - Recording URL: {recording_url}, Caller: {caller}")
    
    if recording_url:
        # Save the voice report to VoiceCallReport
        try:
            import requests
            from django.core.files.base import ContentFile
            
            # Convert duration to timedelta
            duration_seconds = int(recording_duration)
            call_duration = timedelta(seconds=duration_seconds)
            
            # Add .mp3 extension for playback
            recording_url_with_format = recording_url + '.mp3'
            
            print(f"📝 Creating VoiceCallReport for caller: {caller}, duration: {duration_seconds}s")
            print(f"🔗 Recording URL: {recording_url_with_format}")
            
            # Download the recording from Twilio
            audio_content = None
            try:
                # Twilio credentials (if available in settings)
                if hasattr(settings, 'TWILIO_ACCOUNT_SID') and hasattr(settings, 'TWILIO_AUTH_TOKEN'):
                    auth = (settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
                    response_download = requests.get(recording_url_with_format, auth=auth, timeout=10)
                    if response_download.status_code == 200:
                        audio_content = ContentFile(response_download.content)
                        print(f"✅ Downloaded {len(response_download.content)} bytes from Twilio")
            except Exception as download_error:
                print(f"⚠️ Could not download recording: {download_error}")
            
            voice_report = VoiceCallReport.objects.create(
                phone_number=caller,
                call_sid=call_sid,
                call_duration=call_duration,
                recording_url=recording_url_with_format,
                audio_transcription="Pending transcription from Twilio...",
                severity='high',
                status='received',
                description=f"Voice hazard report received via phone call. Duration: {duration_seconds} seconds."
            )
            
            # Save downloaded audio file if we got it
            if audio_content:
                filename = f"{call_sid}_{voice_report.id}.mp3"
                voice_report.audio_file.save(filename, audio_content, save=True)
                print(f"💾 Saved audio file: {filename}")
            
            print(f"✅ VoiceCallReport created successfully! ID: {voice_report.id}")
            
            response.say("Thank you. Your voice report has been recorded and sent to our emergency response team.", voice='alice', language='en-IN')
            response.say("Stay safe. Goodbye.", voice='alice', language='en-IN')
        except Exception as e:
            print(f"❌ Error saving voice report: {e}")
            import traceback
            traceback.print_exc()
            response.say("Your report was recorded but there was an error saving it. Our team will review the call logs.", voice='alice', language='en-IN')
    else:
        print("📞 Initial call - showing recording prompt")
        # Initial greeting - ask user to record their emergency
        response.say("Welcome to Sagar Setu Hazard Reporting.", voice='alice', language='en-IN')
        response.say("After the beep, describe the emergency.", voice='alice', language='en-IN')
        response.say("Press the hash key when done.", voice='alice', language='en-IN')
        response.pause(length=1)
        
        # Record the caller's message
        response.record(
            action='/reports/voice/',
            method='POST',
            max_length=120,  # 2 minutes max
            transcribe=True,
            transcribe_callback='/reports/voice/transcription/',
            finish_on_key='#',
            play_beep=True
        )
        
        response.say("We did not receive your recording. Please try calling again.", voice='alice', language='en-IN')
    
    return HttpResponse(str(response), content_type='text/xml')


@api_view(['POST'])
@permission_classes([AllowAny])
def voice_transcription_callback(request):
    """
    Receives transcription from Twilio after voice recording
    Automatically detects language and translates to English if needed
    """
    from django.http import HttpResponse
    from messaging.models import VoiceCallReport
    
    transcription_text = request.POST.get('TranscriptionText', '')
    recording_sid = request.POST.get('RecordingSid', '')
    call_sid = request.POST.get('CallSid', '')
    
    print(f"📝 Transcription received for Call SID: {call_sid}")
    print(f"📄 Transcription: {transcription_text[:100]}...")
    
    # Update the report with transcription
    try:
        voice_report = VoiceCallReport.objects.filter(call_sid=call_sid).first()
        if voice_report:
            voice_report.audio_transcription = transcription_text
            voice_report.status = 'transcribed'
            voice_report.save()
            print(f"✅ Updated VoiceCallReport #{voice_report.id} with transcription")
            
            # Detect language and translate if needed
            try:
                print(f"🌐 Processing language detection and translation...")
                translation_result = voice_report.translate_transcription()
                
                if translation_result:
                    lang_name = translation_result.get('source_language_name', 'Unknown')
                    needs_trans = translation_result.get('needs_translation', False)
                    
                    if needs_trans:
                        print(f"✅ Detected {lang_name} and translated to English")
                        print(f"   Original: {transcription_text[:50]}...")
                        print(f"   Translation: {translation_result.get('translated_text', '')[:50]}...")
                    else:
                        print(f"✅ Detected {lang_name} (no translation needed)")
            except Exception as trans_error:
                print(f"⚠️ Translation failed: {trans_error}")
                import traceback
                traceback.print_exc()
        else:
            print(f"⚠️ No VoiceCallReport found for Call SID: {call_sid}")
    except Exception as e:
        print(f"❌ Error updating transcription: {e}")
    
    return HttpResponse("OK", content_type='text/plain')


@api_view(['POST'])
@permission_classes([AllowAny])
def anonymous_report(request):
    """
    Handle anonymous hazard reports submitted without login
    """
    from django.http import JsonResponse
    from users.models import User
    import json
    
    try:
        # Extract form data
        name = request.POST.get('name', '').strip()
        phone = request.POST.get('phone', '').strip()
        aadhar_number = request.POST.get('aadhar_number', '').strip()
        report_type = request.POST.get('report_type', '').strip()
        location = request.POST.get('location', '').strip()
        description = request.POST.get('description', '').strip()
        severity = request.POST.get('severity', 'medium').strip()
        photo = request.FILES.get('photo')
        
        # Validate required fields
        if not all([name, phone, aadhar_number, report_type, location, description]):
            return JsonResponse({
                'success': False,
                'error': 'All required fields must be filled'
            }, status=400)
        
        # Validate Aadhar number (12 digits)
        if not aadhar_number.isdigit() or len(aadhar_number) != 12:
            return JsonResponse({
                'success': False,
                'error': 'Invalid Aadhar number. Must be 12 digits.'
            }, status=400)
        
        # Validate phone number (10 digits)
        if not phone.isdigit() or len(phone) != 10:
            return JsonResponse({
                'success': False,
                'error': 'Invalid phone number. Must be 10 digits.'
            }, status=400)
        
        # Create or get anonymous user
        username = f"anonymous_{aadhar_number}"
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'first_name': name,
                'phone_number': phone,
                'aadhar_number': aadhar_number,
                'user_type': 'citizen',
                'is_active': True
            }
        )
        
        # If user exists, update their info
        if not created:
            user.first_name = name
            user.phone_number = phone
            user.save()
        
        # Auto-generate report ID
        last_report = Report.objects.order_by('-id').first()
        if last_report:
            try:
                last_id_num = int(last_report.id.split('-')[1])
                new_id = f"RPT-{str(last_id_num + 1).zfill(3)}"
            except (ValueError, IndexError):
                new_id = "RPT-001"
        else:
            new_id = "RPT-001"
        
        # Create the report
        report = Report.objects.create(
            id=new_id,
            title=f"{report_type.replace('_', ' ').title()} - {location}",
            description=description,
            report_type=report_type,
            severity=severity,
            location=location,
            reported_by=user,
            status='pending',
            verified=False,
            latitude=0.0,  # Default coordinates
            longitude=0.0
        )
        
        # Handle photo upload
        if photo:
            from .models import ReportImage
            ReportImage.objects.create(
                report=report,
                image=photo,
                caption=f"Photo submitted by {name}"
            )
        
        print(f"✅ Anonymous report created: #{report.id} by {name} (Aadhar: {aadhar_number})")
        
        return JsonResponse({
            'success': True,
            'message': 'Report submitted successfully',
            'report_id': report.id
        })
        
    except Exception as e:
        print(f"❌ Error creating anonymous report: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

