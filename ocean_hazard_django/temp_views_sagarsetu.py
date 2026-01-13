from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from users.models import User
from rewards.models import UserProfile, RewardTransaction, Badge, UserBadge
from reports.models import Report
from sensors.models import Sensor, SensorReading
from social_media.models import SocialMediaPost, TrendingHashtag, SocialMediaHotspot
from analytics.models import AlertSummary
from django.db.models import Sum, Count, Q
from django.db import models
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse
from utils.multilingual import get_translation
from decimal import Decimal
import json

def offline_demo(request):
    """Demo page for offline features"""
    return render(request, 'main/offline_demo.html')


def map_reports_check(request):
    """
    API endpoint to check for map updates
    Returns current report IDs and full report data
    Used for detecting deleted/new reports
    """
    from messaging.models import SMSReport
    from reports.models_voice_call import VoiceCallReport
    
    # Get all verified reports with coordinates
    critical_news = Report.objects.filter(
        Q(verified=True) | Q(status='verified'),
        latitude__isnull=False,
        longitude__isnull=False
    ).order_by('-date_reported')[:50]
    
    sms_reports = SMSReport.objects.filter(
        status='approved',
        latitude__isnull=False,
        longitude__isnull=False
    ).order_by('-received_at')[:20]
    
    voice_reports = VoiceCallReport.objects.filter(
        status='approved',
        latitude__isnull=False,
        longitude__isnull=False
    ).order_by('-received_at')[:20]
    
    # Combine all reports
    map_reports = []
    report_ids = []
    
    # Add regular reports
    for report in critical_news:
        if report.latitude and report.longitude:
            report_ids.append(report.id)
            map_reports.append({
                'lat': float(report.latitude),
                'lng': float(report.longitude),
                'location': report.location or 'Unknown Location',
                'hazard_type': report.report_type or 'other',
                'severity': report.severity or 'medium',
                'description': report.description[:100] + '...' if len(report.description) > 100 else report.description,
                'date': report.date_reported.strftime('%Y-%m-%d %H:%M'),
                'source': 'Web Report',
                'report_id': report.id
            })
    
    # Add SMS reports
    for sms in sms_reports:
        if sms.latitude and sms.longitude:
            report_ids.append(sms.report_id)
            map_reports.append({
                'lat': float(sms.latitude),
                'lng': float(sms.longitude),
                'location': sms.location or 'SMS Location',
                'hazard_type': sms.hazard_type or 'other',
                'severity': sms.severity or 'medium',
                'description': sms.description[:100] + '...' if len(sms.description) > 100 else sms.description,
                'date': sms.received_at.strftime('%Y-%m-%d %H:%M'),
                'source': 'SMS Report',
                'report_id': sms.report_id
            })
    
    # Add Voice reports
    for voice in voice_reports:
        if voice.latitude and voice.longitude:
            report_ids.append(voice.report_id)
            map_reports.append({
                'lat': float(voice.latitude),
                'lng': float(voice.longitude),
                'location': voice.location or 'Voice Location',
                'hazard_type': voice.hazard_type or 'other',
                'severity': voice.severity or 'medium',
                'description': voice.description[:100] + '...' if len(voice.description) > 100 else voice.description,
                'date': voice.received_at.strftime('%Y-%m-%d %H:%M'),
                'source': 'Voice Report',
                'report_id': voice.report_id
            })
    
    return JsonResponse({
        'status': 'success',
        'report_ids': report_ids,
        'reports': map_reports,
        'count': len(map_reports),
        'timestamp': timezone.now().isoformat()
    })


def all_reports_api(request):
    """
    API endpoint to fetch ALL reports (verified and unverified)
    Returns all reports with coordinates for the hotspot map visualization
    Shows 5km alert zones around each report location
    """
    from messaging.models import SMSReport
    from reports.models_voice_call import VoiceCallReport
    
    # Get ALL reports with coordinates (both verified and unverified)
    # Include all status values and verified combinations
    all_reports = Report.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).exclude(
        latitude=0,
        longitude=0
    ).order_by('-date_reported')[:200]
    
    print(f"\n{'='*60}")
    print(f"DEBUG all_reports_api: Found {all_reports.count()} web reports with coordinates")
    for r in all_reports[:3]:
        print(f"  - {r.report_type} at ({r.latitude}, {r.longitude}) - Status: {r.status}, Verified: {r.verified}")
    print(f"{'='*60}\n")
    
    sms_reports = SMSReport.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).exclude(
        latitude=0,
        longitude=0
    ).order_by('-received_at')[:50]
    
    voice_reports = VoiceCallReport.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).exclude(
        latitude=0,
        longitude=0
    ).order_by('-received_at')[:50]
    
    # Combine all reports
    map_reports = []
    report_ids = []
    
    # Add regular reports (all statuses)
    for report in all_reports:
        if report.latitude and report.longitude:
            report_ids.append(f"web_{report.id}")
            status = 'Verified' if (report.verified or report.status == 'verified') else 'Pending'
            map_reports.append({
                'lat': float(report.latitude),
                'lng': float(report.longitude),
                'location': report.location or 'Unknown Location',
                'hazard_type': report.report_type or 'other',
                'severity': report.severity or 'medium',
                'description': report.description[:100] + '...' if len(report.description) > 100 else report.description,
                'date': report.date_reported.strftime('%Y-%m-%d %H:%M'),
                'source': f'Web Report - {status}',
                'report_id': f"web_{report.id}",
                'title': f"{report.report_type.upper()} Report",
                'reported_by': report.reported_by.username if report.reported_by else 'Anonymous'
            })
    
    # Add SMS reports (all statuses)
    for sms in sms_reports:
        if sms.latitude and sms.longitude:
            report_ids.append(f"sms_{sms.report_id}")
            map_reports.append({
                'lat': float(sms.latitude),
                'lng': float(sms.longitude),
                'location': sms.location or 'SMS Location',
                'hazard_type': sms.hazard_type or 'other',
                'severity': sms.severity or 'medium',
                'description': sms.description[:100] + '...' if len(sms.description) > 100 else sms.description,
                'date': sms.received_at.strftime('%Y-%m-%d %H:%M'),
                'source': f'SMS Report - {sms.status.title()}',
                'report_id': f"sms_{sms.report_id}",
                'title': f"{sms.hazard_type.upper()} Alert",
                'reported_by': 'SMS User'
            })
    
    # Add Voice reports (all statuses)
    for voice in voice_reports:
        if voice.latitude and voice.longitude:
            report_ids.append(f"voice_{voice.report_id}")
            map_reports.append({
                'lat': float(voice.latitude),
                'lng': float(voice.longitude),
                'location': voice.location or 'Voice Location',
                'hazard_type': voice.hazard_type or 'other',
                'severity': voice.severity or 'medium',
                'description': voice.description[:100] + '...' if len(voice.description) > 100 else voice.description,
                'date': voice.received_at.strftime('%Y-%m-%d %H:%M'),
                'source': f'Voice Report - {voice.status.title()}',
                'report_id': f"voice_{voice.report_id}",
                'title': f"{voice.hazard_type.upper()} Alert",
                'reported_by': 'Voice Caller'
            })
    
    print(f"\nDEBUG: Total map_reports: {len(map_reports)}")
    
    return JsonResponse({
        'success': True,
        'status': 'success',
        'report_ids': report_ids,
        'markers': map_reports,
        'count': len(map_reports),
        'timestamp': timezone.now().isoformat()
    })



@login_required
def sms_monitor(request):
    """SMS Reports Monitor - Real-time tracking"""
    from datetime import datetime, timedelta
    
    # Get SMS reports (source='SMS' or reported via SMS)
    sms_reports = Report.objects.filter(
        source='SMS'
    ).select_related('reported_by').order_by('-date_reported')[:20]
    
    # Statistics
    total_sms = Report.objects.filter(source='SMS').count()
    
    today = timezone.now().date()
    today_sms = Report.objects.filter(
        source='SMS',
        date_reported__date=today
    ).count()
    
    pending_sms = Report.objects.filter(
        source='SMS',
        verified=False
    ).count()
    
    critical_sms = Report.objects.filter(
        source='SMS',
        severity='critical'
    ).count()
    
    context = {
        'reports': sms_reports,
        'total_sms': total_sms,
        'today_sms': today_sms,
        'pending_sms': pending_sms,
        'critical_sms': critical_sms,
    }
    
    return render(request, 'main/sms_monitor.html', context)


def home(request):
    """Home page with ALL reports (verified and unverified) displayed on map"""
    # Get user's preferred language from session or default to English
    lang = request.session.get('language', 'en')
    
    # Show verified reports in the demo section
    demo_reports = Report.objects.select_related('reported_by').filter(
        verified=True, 
        status='verified'
    ).order_by('-date_reported')[:6]
    
    demo_sensors = Sensor.objects.filter(is_active=True).order_by('name')[:3]
    recent_readings = SensorReading.objects.select_related('sensor').order_by('-timestamp')[:5]
    
    # Get live news updates - recent verified reports as news
    live_news = Report.objects.select_related('reported_by').filter(
        verified=True,
        status='verified'
    ).order_by('-date_reported')[:10]
    
    # DEBUG: Check total reports in database
    total_reports_in_db = Report.objects.all().count()
    verified_reports_count = Report.objects.filter(verified=True).count()
    status_verified_count = Report.objects.filter(status='verified').count()
    both_verified_count = Report.objects.filter(verified=True, status='verified').count()
    
    print(f"\n{'='*60}")
    print(f"REPORT VERIFICATION DEBUG:")
    print(f"Total reports in database: {total_reports_in_db}")
    print(f"Reports with verified=True: {verified_reports_count}")
    print(f"Reports with status='verified': {status_verified_count}")
    print(f"Reports with BOTH conditions: {both_verified_count}")
    print(f"{'='*60}\n")
    
    # Get ALL reports with coordinates for map - both verified AND unverified
    all_web_reports = Report.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).exclude(
        latitude=0,
        longitude=0
    ).order_by('-date_reported')[:100]
    
    print(f"\n{'='*60}")
    print(f"DEBUG: Found {all_web_reports.count()} web reports with coordinates (all statuses)")
    if all_web_reports.exists():
        for report in all_web_reports[:3]:
            print(f"  - {report.report_type} at ({report.latitude}, {report.longitude}) - Status:{report.status} Verified:{report.verified} - {report.location}")
    print(f"{'='*60}\n")
    
    # Get SMS and Voice reports for map display (ALL statuses)
    from messaging.models import SMSReport, VoiceCallReport
    
    # Get ALL SMS reports with location data
    sms_reports = SMSReport.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).exclude(
        latitude=0,
        longitude=0
    ).order_by('-received_at')[:50]
    
    # Get ALL Voice reports with location data  
    voice_reports = VoiceCallReport.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).exclude(
        latitude=0,
        longitude=0
    ).order_by('-received_at')[:50]
    
    # Calculate stats based on ALL reports with coordinates (hotspot map data)
    # Count all reports that will appear on the hotspot map
    hotspot_web_reports = all_web_reports
    hotspot_sms_reports = sms_reports
    hotspot_voice_reports = voice_reports
    
    # Total reports on hotspot map
    total_hotspot_reports = len(hotspot_web_reports) + len(hotspot_sms_reports) + len(hotspot_voice_reports)
    
    # Count active sensors (for completeness)
    active_sensors_count = Sensor.objects.filter(is_active=True, status='active').count()
    
    # Count critical alerts from ALL hotspot reports (only VERIFIED critical reports)
    critical_count = 0
    for report in hotspot_web_reports:
        if report.severity == 'critical' and (report.verified or report.status == 'verified'):
            critical_count += 1
    for report in hotspot_sms_reports:
        if report.severity == 'critical':
            critical_count += 1
    for report in hotspot_voice_reports:
        if report.severity == 'critical':
            critical_count += 1
    
    # Count verified reports from hotspot data
    # A report is considered verified if verified flag is True OR status is 'verified'
    verified_count = 0
    for report in hotspot_web_reports:
        if report.verified or report.status == 'verified':
            verified_count += 1
    
    # Basic stats for dashboard - based on hotspot map data (ALL reports with coordinates)
    stats = {
        'total_reports': total_hotspot_reports,  # All reports on hotspot map (web + sms + voice)
        'active_sensors': active_sensors_count,
        'critical_alerts': critical_count,  # Only VERIFIED critical alerts
        'verified_reports': verified_count,  # Reports with verified=True OR status='verified'
    }
    
    print(f"\n{'='*60}")
    print(f"DASHBOARD STATS (Hotspot Map Based):")
    print(f"Total Reports on Hotspot: {stats['total_reports']}")
    print(f"Critical Alerts: {stats['critical_alerts']}")
    print(f"Verified Reports: {stats['verified_reports']}")
    print(f"Active Sensors: {stats['active_sensors']}")
    print(f"{'='*60}\n")
    
    # Combine ALL reports for map markers (verified + unverified)
    map_reports = []
    
    # Add ALL regular reports (both verified and unverified)
    for report in all_web_reports:
        if report.latitude and report.longitude:
            verification_status = 'Verified' if (report.verified or report.status == 'verified') else 'Pending Review'
            map_reports.append({
                'lat': float(report.latitude),
                'lng': float(report.longitude),
                'location': report.location or 'Unknown Location',
                'hazard_type': report.report_type or 'other',
                'severity': report.severity or 'medium',
                'description': report.description[:100] + '...' if len(report.description) > 100 else report.description,
                'date': report.date_reported.strftime('%Y-%m-%d %H:%M'),
                'source': f'Web Report ({verification_status})',
                'report_id': report.id
            })
    
    # Add SMS reports
    for sms in sms_reports:
        if sms.latitude and sms.longitude:
            map_reports.append({
                'lat': float(sms.latitude),
                'lng': float(sms.longitude),
                'location': sms.location or 'SMS Location',
                'hazard_type': sms.hazard_type or 'other',
                'severity': sms.severity or 'medium',
                'description': sms.description[:100] + '...' if len(sms.description) > 100 else sms.description,
                'date': sms.received_at.strftime('%Y-%m-%d %H:%M'),
                'source': 'SMS Report',
                'report_id': sms.report_id,
                'phone': sms.phone_number[-4:]  # Last 4 digits for privacy
            })
    
    # Add Voice reports
    for voice in voice_reports:
        if voice.latitude and voice.longitude:
            map_reports.append({
                'lat': float(voice.latitude),
                'lng': float(voice.longitude),
                'location': voice.location or 'Voice Location',
                'hazard_type': voice.hazard_type or 'other',
                'severity': voice.severity or 'medium', 
                'description': voice.description[:100] + '...' if len(voice.description) > 100 else voice.description,
                'date': voice.received_at.strftime('%Y-%m-%d %H:%M'),
                'source': 'Voice Report',
                'report_id': voice.report_id,
                'phone': voice.phone_number[-4:]  # Last 4 digits for privacy
            })
    
    # Add ALL translations for home page
    translation_keys = [
        'app_title', 'welcome_message', 'select_user_type', 'normal_person', 'government_official',
        'pending_reports', 'total_users', 'active_sensors', 'critical_alerts', 'login', 'register',
        'sagar_setu_logo_text', 'features', 'live_map', 'join_us', 'hero_title', 'hero_subtitle',
        'protection_tagline', 'people_reported', 'machines_working', 'big_dangers',
        'see_danger_areas', 'very_dangerous', 'dangerous', 'be_careful', 'how_it_works',
        'see_danger', 'see_danger_desc', 'report_problem', 'report_problem_desc', 'stay_safe', 'stay_safe_desc',
        'what_we_do', 'simple_to_understand', 'take_photo_send', 'take_photo_send_desc',
        'get_warning', 'get_warning_desc', 'see_on_map', 'see_on_map_desc',
        'call_for_help', 'call_for_help_desc', 'who_are_you', 'normal_person_desc', 'normal_person_features',
        'official_desc', 'official_features', 'first_time_message', 'platform_description',
        'quick_links', 'recent_reports', 'contact_us', 'all_rights_reserved', 'privacy_policy',
        'terms_of_service', 'made_with_love', 'monitoring_protecting', 'built_with', 'dashboard',
        'report_hazard_now', 'view_live_map', 'verified_reports', 'monitoring_247', 'languages_count',
        'sms_voice_support', 'coastal_citizens', 'live_alerts', 'hazard_map_india', 'real_time_visualization',
        'all_hazards', 'cyclones', 'tsunamis', 'storm_surges', 'coastal_erosion', 'pollution',
        'social_media_hotspots', 'report_ocean_hazard', 'submit_report', 'title', 'hazard_type',
        'severity', 'location', 'description', 'brief_title', 'select_hazard_type', 'select_severity',
        'location_placeholder', 'describe_what_observed', 'cyclone', 'tsunami', 'storm_surge',
        'water_pollution', 'other', 'critical', 'high', 'medium', 'low', 'your_reports_save_lives',
        'how_sagarsetu_works', 'three_simple_steps', 'observe_detect', 'observe_detect_desc',
        'report_verify', 'report_verify_desc', 'alert_respond', 'alert_respond_desc',
        'platform_features', 'comprehensive_tools', 'for_citizens', 'for_government', 'smart_technology',
        'join_sagarsetu', 'select_role', 'citizen', 'register_as_citizen', 'official_login',
        # Feature lists
        'multimodal_reporting', 'realtime_alerts', 'multilingual_interface', 'live_hazard_map',
        'photo_voice_evidence', 'report_tracking', 'admin_dashboard', 'ai_ml_verification',
        'analytics_insights', 'social_media_monitor', 'bulk_alerts', 'historical_trends',
        'export_reports', 'ai_social_monitoring', 'fake_news_detection', 'sentiment_analysis',
        'multilingual_nlp', 'iot_sensor_integration', 'predictive_forecasting',
        # Social Media Intelligence
        'social_media_intelligence', 'ai_monitors_social', 'trending_keywords', 'trending_keywords_desc',
        'sentiment_analysis_title', 'sentiment_analysis_desc', 'fake_news_detection_title',
        'fake_news_detection_desc', 'social_hotspots', 'social_hotspots_desc',
        # Platform Impact
        'platform_impact', 'protecting_coastline', 'kilometers_coastline', 'kilometers_coastline_label',
        'coastal_population', 'coastal_population_label', 'languages_supported_count', 
        'languages_supported_label', 'verified_reports_label', 'fake_news_accuracy', 'fake_news_label',
        # Join SagarSetu
        'citizen_desc', 'report_hazards_instantly', 'receive_realtime_alerts', 'earn_rewards_badges',
        'multilanguage_support', 'government_official_desc', 'realtime_dashboard', 
        'verify_approve_reports', 'send_bulk_alerts', 'advanced_analytics'
    ]
    
    translations = {key: get_translation(key, lang) for key in translation_keys}
    
    # Debug map data
    print(f"\n{'='*60}")
    print(f"DEBUG MAP DATA:")
    print(f"Web reports count: {all_web_reports.count()}")
    print(f"SMS reports count: {sms_reports.count()}")
    print(f"Voice reports count: {voice_reports.count()}")
    print(f"Total map_reports: {len(map_reports)}")
    if map_reports:
        print(f"First map report: {map_reports[0]}")
    print(f"{'='*60}\n")
    
    # Get active sensors with latest readings
    
    # Get active sensors with latest readings
    active_sensors = Sensor.objects.filter(is_active=True, status='active').order_by('name')[:6]
    for sensor in active_sensors:
        sensor.latest_reading = sensor.readings.first()
    
    # Get verified reports for display sections (DYNAMIC - updates when admin approves)
    verified_reports = Report.objects.filter(
        verified=True,
        status='verified'
    ).select_related('reported_by').order_by('-date_reported')[:12]
    
    # Get alerts for marquee (DYNAMIC - shows latest approved reports)
    alert_reports = Report.objects.filter(
        verified=True,
        status='verified'
    ).order_by('-date_reported')[:50]
    
    # Use verified_reports instead of critical_news for display consistency
    # This ensures all sections show the same set of approved reports
    context = {
        'demo_reports': demo_reports,
        'demo_sensors': demo_sensors,
        'recent_readings': recent_readings,
        'stats': stats,
        'live_news': live_news,
        'critical_news': verified_reports,  # Use verified reports for Recent Verified Reports section
        'map_reports': json.dumps(map_reports),  # Convert to JSON for JavaScript
        'sms_reports': sms_reports,
        'voice_reports': voice_reports,
        'active_sensors': active_sensors,
        'verified_reports': verified_reports,
        'alert_reports': alert_reports,
        'is_demo': not request.user.is_authenticated,
        'is_admin': request.user.is_authenticated and request.user.is_staff,
        'lang': lang,
        'translations': translations,
    }
    
    if request.user.is_authenticated and not request.user.is_staff:
        return redirect('dashboard')
    return render(request, 'main/home_new.html', context)


def set_language(request):
    """Set user's preferred language"""
    if request.method == 'POST':
        lang = request.POST.get('language', 'en')
        request.session['language'] = lang
        return JsonResponse({'status': 'success', 'language': lang})
    return JsonResponse({'status': 'error'}, status=400)


@login_required
def dashboard(request):
    """Main dashboard view"""
    # Get language from session
    lang = request.session.get('language', 'en')
    
    # Get dashboard statistics
    stats = {
        'total_reports': Report.objects.count(),
        'active_sensors': Sensor.objects.filter(status='active').count(),
        'critical_alerts': Report.objects.filter(severity='critical', status__in=['pending', 'under_review']).count(),
        'verified_reports': Report.objects.filter(verified=True).count(),
        'total_users': User.objects.count(),
        'pending_reports': Report.objects.filter(status='pending').count(),
    }
    
    # Social Media Analytics
    social_stats = {
        'total_posts': SocialMediaPost.objects.count(),
        'urgent_posts': SocialMediaPost.objects.filter(is_urgent=True).count(),
        'fake_news': SocialMediaPost.objects.filter(is_fake_news=True).count(),
        'active_hotspots': SocialMediaHotspot.objects.filter(is_active=True).count(),
        'posts_24h': SocialMediaPost.objects.filter(
            scraped_at__gte=timezone.now() - timedelta(hours=24)
        ).count() if SocialMediaPost.objects.exists() else 0,
    }
    
    # Sentiment distribution
    sentiment_data = {
        'positive': SocialMediaPost.objects.filter(sentiment='positive').count(),
        'negative': SocialMediaPost.objects.filter(sentiment='negative').count(),
        'neutral': SocialMediaPost.objects.filter(sentiment='neutral').count(),
    }
    
    # Recent social media posts (urgent ones)
    recent_social_posts = SocialMediaPost.objects.filter(
        is_urgent=True
    ).order_by('-scraped_at')[:5]
    
    # Top trending hashtags
    trending_hashtags = TrendingHashtag.objects.order_by('-mention_count')[:10]
    
    # Active hotspots
    active_hotspots = SocialMediaHotspot.objects.filter(is_active=True).order_by('-risk_score')[:5]
    
    # Recent reports
    recent_reports = Report.objects.select_related('reported_by').order_by('-date_reported')[:5]
    
    # Recent sensor readings
    recent_readings = SensorReading.objects.select_related('sensor').order_by('-timestamp')[:10]
    
    # Active sensors
    sensors = Sensor.objects.filter(is_active=True).order_by('name')
    
    # Alert summaries
    alerts = AlertSummary.objects.filter(date=timezone.now().date()).order_by('-critical_incidents')
    
    # Add translations for dashboard
    translation_keys = [
        'dashboard', 'welcome_message', 'total_reports', 'active_sensors', 'critical_alerts',
        'pending_reports', 'live_map', 'recent_reports', 'sensors', 'analytics',
        'report_hazard', 'view_live_map', 'sagar_setu_logo_text', 'monitoring_protecting',
        'built_with', 'all_rights_reserved', 'features'
    ]
    translations = {key: get_translation(key, lang) for key in translation_keys}
    
    context = {
        'stats': stats,
        'social_stats': social_stats,
        'sentiment_data': sentiment_data,
        'recent_reports': recent_reports,
        'recent_readings': recent_readings,
        'recent_social_posts': recent_social_posts,
        'trending_hashtags': trending_hashtags,
        'active_hotspots': active_hotspots,
        'sensors': sensors,
        'alerts': alerts,
        'lang': lang,
        'translations': translations,
    }
    
    return render(request, 'main/dashboard_new.html', context)


@login_required
def profile_view(request):
    """
    User profile page with rewards dashboard and profile editing.
    """
    user = request.user

    if request.method == 'POST':
        # Handle profile update
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        
        # Optionally update phone number if your User model has it
        if hasattr(user, 'phone_number'):
            user.phone_number = request.POST.get('phone_number', user.phone_number)
        
        user.save()
        messages.success(request, 'Your profile has been updated successfully!')
        return redirect('profile')

    # Get or create the user's rewards profile
    rewards_profile, created = UserProfile.objects.get_or_create(user=user)
    
    # Get user's submitted reports
    submitted_reports = Report.objects.filter(reported_by=user).order_by('-date_reported')
    
    # Get user's earned badges
    earned_badges = UserBadge.objects.filter(user=user).select_related('badge').order_by('-earned_at')
    
    # Get user's transaction history
    transactions = RewardTransaction.objects.filter(user=user).order_by('-created_at')
    
    # Stats for the profile page
    stats = {
        'total_reports': submitted_reports.count(),
        'verified_reports': submitted_reports.filter(verified=True).count(),
        'pending_reports': submitted_reports.filter(status='pending').count(),
        'resolved_reports': submitted_reports.filter(status='resolved').count(),
    }
    
    context = {
        'user': user,
        'stats': stats,
        'submitted_reports': submitted_reports[:10],  # Show recent 10
        'rewards_profile': rewards_profile,
        'earned_badges': earned_badges,
        'transactions': transactions,
    }
    
    return render(request, 'main/profile.html', context)


@login_required
def redeem_points_view(request):
    """Handles the point redemption logic."""
    if request.method == 'POST':
        user = request.user
        try:
            profile = UserProfile.objects.get(user=user)
        except UserProfile.DoesNotExist:
            messages.error(request, "User profile not found.")
            return redirect('profile')

        points_to_redeem = 1000
        subsidy_amount = Decimal('100.00')

        if profile.available_points >= points_to_redeem:
            # 1. Deduct points
            profile.available_points -= points_to_redeem
            
            # 2. Add subsidy
            profile.total_subsidy_earned += subsidy_amount
            profile.save()

            # Create transaction records
            RewardTransaction.objects.create(
                user=user,
                transaction_type='redeem',
                points=-points_to_redeem,
                reason="Redeemed for subsidy",
                description=f"User redeemed {points_to_redeem} points."
            )
            RewardTransaction.objects.create(
                user=user,
                transaction_type='subsidy',
                points=0,
                subsidy_amount=subsidy_amount,
                reason="Subsidy from point redemption",
                description=f"Converted {points_to_redeem} points to Gé¦{subsidy_amount}."
            )
            messages.success(request, f"Successfully redeemed {points_to_redeem} points for a Gé¦{subsidy_amount} subsidy!")
        else:
            messages.error(request, "You do not have enough points to redeem.")
            
    return redirect('profile')


def sensors_view(request):
    """Sensors overview page"""
    sensors = Sensor.objects.all().order_by('name')
    
    # Get latest readings for each sensor
    for sensor in sensors:
        sensor.latest_reading = sensor.readings.first()
    
    context = {
        'sensors': sensors,
        'total_sensors': sensors.count(),
        'active_sensors': sensors.filter(status='active').count(),
        'maintenance_sensors': sensors.filter(status='maintenance_required').count(),
    }
    
    return render(request, 'main/sensors.html', context)


def reports_view(request):
    """Reports overview page with creation functionality"""
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, 'Please login to submit a report.')
            return redirect('login')
            
        # Handle new report creation
        # Handle new report creation
        title = request.POST.get('title')
        report_type = request.POST.get('report_type')
        severity = request.POST.get('severity')
        location = request.POST.get('location')
        description = request.POST.get('description')
        latitude = request.POST.get('latitude')
        longitude = request.POST.get('longitude')
        voice_recording_data = request.POST.get('voice_recording_data')
        voice_duration = request.POST.get('voice_duration')
        
        # Debug logging
        print(f"DEBUG: Voice recording data received: {bool(voice_recording_data)}")
        print(f"DEBUG: Voice duration: {voice_duration}")
        if voice_recording_data:
            print(f"DEBUG: Voice data length: {len(voice_recording_data)}")
            print(f"DEBUG: Voice data prefix: {voice_recording_data[:50] if len(voice_recording_data) > 50 else voice_recording_data}")
        
        if title and report_type and severity and location and description:
            # Generate unique report ID
            import uuid
            report_id = f"RPT-{str(uuid.uuid4())[:8].upper()}"
            
            # Create the report with pending status (requires admin approval)
            report = Report.objects.create(
                id=report_id,
                title=title,
                report_type=report_type,
                severity=severity,
                location=location,
                description=description,
                reported_by=request.user,
                latitude=float(latitude) if latitude else None,
                longitude=float(longitude) if longitude else None,
                status='pending',  # Requires admin approval
                verified=False,   # Not verified until admin approves
            )
            
            # Handle voice recording if present
            if voice_recording_data:
                import base64
                from django.core.files.base import ContentFile
                
                try:
                    print(f"DEBUG: Processing voice recording for report {report_id}")
                    # Extract the base64 data (format: "data:audio/webm;base64,XXXXX")
                    format_part, base64_data = voice_recording_data.split(';base64,')
                    audio_format = format_part.split('/')[1]  # Extract 'webm', 'mp3', etc.
                    print(f"DEBUG: Audio format: {audio_format}")
                    
                    # Decode base64 to binary
                    audio_data = base64.b64decode(base64_data)
                    print(f"DEBUG: Decoded audio data size: {len(audio_data)} bytes")
                    
                    # Create a unique filename
                    filename = f"voice_report_{report_id}.{audio_format}"
                    
                    # Save to the voice_recording field
                    report.voice_recording.save(filename, ContentFile(audio_data), save=True)
                    print(f"DEBUG: Voice recording saved successfully: {filename}")
                    
                except Exception as e:
                    import traceback
                    print(f"ERROR processing voice recording: {e}")
                    print(f"Traceback: {traceback.format_exc()}")
                    messages.warning(request, 'Voice recording could not be processed, but report was saved.')
            else:
                print(f"DEBUG: No voice recording data received for report {report_id}")
            
            
            # Handle image uploads with geotag extraction
            images = request.FILES.getlist('images')
            geotagged_images = 0
            location_verified = False
            
            for image in images:
                from reports.models import ReportImage
                from reports.utils import extract_gps_info, validate_geotag_authenticity
                
                # Save the image first
                report_image = ReportImage.objects.create(
                    report=report,
                    image=image,
                    caption=f"Evidence for {report.title}"
                )
                
                # Extract GPS information from image
                try:
                    gps_info = extract_gps_info(report_image.image.path)
                    if gps_info:
                        report_image.gps_latitude = gps_info['latitude']
                        report_image.gps_longitude = gps_info['longitude']
                        report_image.gps_timestamp = gps_info['timestamp']
                        report_image.camera_make = gps_info['camera_make']
                        report_image.camera_model = gps_info['camera_model']
                        report_image.save()
                        
                        geotagged_images += 1
                        
                        # Validate location authenticity
                        if report.latitude and report.longitude:
                            if validate_geotag_authenticity(
                                report.latitude, report.longitude,
                                gps_info['latitude'], gps_info['longitude']
                            ):
                                location_verified = True
                except Exception as e:
                    print(f"Error processing image geotags: {e}")
            
            # Provide feedback about geotag processing
            if geotagged_images > 0:
                if location_verified:
                    messages.success(request, 
                        f'Report submitted successfully with {geotagged_images} geotagged image(s)! '
                        'Location verified. Awaiting admin approval.')
                else:
                    messages.warning(request, 
                        f'Report submitted with {geotagged_images} geotagged image(s), '
                        'but location could not be verified. Awaiting admin review.')
            else:
                messages.info(request, 
                    'Report submitted successfully! Note: No geotagged images detected. '
                    'Awaiting admin approval.')
            
            return redirect('reports')
        else:
            messages.error(request, 'Please fill in all required fields.')
    
    reports = Report.objects.select_related('reported_by').order_by('-date_reported')
    
    # Filter by type if provided
    type_filter = request.GET.get('type')
    if type_filter:
        reports = reports.filter(report_type=type_filter)
    
    # Filter by status if provided
    status_filter = request.GET.get('status')
    if status_filter:
        reports = reports.filter(status=status_filter)
    
    # Filter by severity if provided
    severity_filter = request.GET.get('severity')
    if severity_filter:
        reports = reports.filter(severity=severity_filter)
    
    # Filter by location if provided (search in location, title, and description)
    location_filter = request.GET.get('location')
    if location_filter:
        from django.db.models import Q
        reports = reports.filter(
            Q(location__icontains=location_filter) |
            Q(title__icontains=location_filter) |
            Q(description__icontains=location_filter)
        )
    
    context = {
        'reports': reports,
        'total_reports': Report.objects.count(),
        'pending_reports': Report.objects.filter(status='pending').count(),
        'verified_reports': Report.objects.filter(verified=True).count(),
        'critical_reports': Report.objects.filter(severity='critical').count(),
        'type_filter': type_filter,
        'status_filter': status_filter,
        'severity_filter': severity_filter,
        'location_filter': location_filter,
    }
    
    return render(request, 'main/reports.html', context)


def analytics_view(request):
    """Analytics and charts page - Redirect to external social media analytics"""
    return redirect('https://practicedly-glossemic-terry.ngrok-free.dev/social-media/')


def login_view(request):
    """User login page with demo data"""
    # Get language from session
    lang = request.session.get('language', 'en')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.status == 'active':
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Your account is not active.')
        else:
            messages.error(request, 'Invalid username or password.')
    
    # Show verified demo reports on login page
    demo_reports = Report.objects.select_related('reported_by').filter(
        verified=True, 
        status='verified'
    ).order_by('-date_reported')[:3]
    
    demo_stats = {
        'total_reports': Report.objects.filter(verified=True).count(),
        'active_sensors': Sensor.objects.filter(is_active=True).count(),
        'critical_alerts': Report.objects.filter(severity='critical', verified=True).count(),
    }
    
    # Add translations
    translation_keys = [
        'sagar_setu_logo_text', 'welcome_back', 'login_to_account', 'username', 'password',
        'login', 'dont_have_account', 'register_here', 'back_to_home'
    ]
    translations = {key: get_translation(key, lang) for key in translation_keys}
    
    context = {
        'demo_reports': demo_reports,
        'demo_stats': demo_stats,
        'lang': lang,
        'translations': translations,
    }
    
    return render(request, 'main/login_beautiful.html', context)


def logout_view(request):
    """User logout"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


def register_view(request):
    """User registration page"""
    # Get language from session
    lang = request.session.get('language', 'en')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone_number = request.POST.get('phone_number')
        user_type = request.POST.get('user_type', 'citizen')
        state = request.POST.get('state', '')
        city = request.POST.get('city', '')
        aadhar_number = request.POST.get('aadhar_number', '')
        aadhar_photo = request.FILES.get('aadhar_photo')
        
        # Debug output
        print(f"=ƒô¥ Registration Data:")
        print(f"  Username: {username}")
        print(f"  Aadhar Number: {aadhar_number}")
        print(f"  Aadhar Photo: {aadhar_photo}")
        
        # Validation
        if password1 != password2:
            messages.error(request, 'añ¬añ+añ+añ¦añ¦aÑìañí añ«aÑêañÜ añ¿añ¦aÑÇañé añ¦aÑï añ¦añ¦aÑç! / Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'añ»aÑéañ£añ+añ¦añ¿aÑçañ« añ¬añ¦añ¦aÑç añ+aÑç añ¦aÑê! / Username already exists.')
        else:
            # Create user
            user = User.objects.create_user(
                username=username,
                password=password1,
                first_name=first_name,
                last_name=last_name,
                user_type=user_type,
                location=f"{city}, {state}" if city and state else city or state
            )
            # Store additional fields
            if hasattr(user, 'phone_number'):
                user.phone_number = phone_number
            if hasattr(user, 'aadhar_number') and aadhar_number:
                user.aadhar_number = aadhar_number
                print(f"G£à Set aadhar_number: {aadhar_number}")
            if hasattr(user, 'aadhar_photo') and aadhar_photo:
                user.aadhar_photo = aadhar_photo
                print(f"G£à Set aadhar_photo: {aadhar_photo.name}")
            user.save()
            print(f"=ƒÆ+ User saved! Aadhar Number: {user.aadhar_number}, Aadhar Photo: {user.aadhar_photo}")
            
            messages.success(request, 'añàañòañ+añëañéañƒ añ¼añ¿ añùañ»añ+! añàañ¼ añ¦aÑëañùañ+añ¿ añòañ¦aÑçañé / Account created! Please log in.')
            return redirect('login')
    
    # Add translations
    translation_keys = [
        'sagar_setu_logo_text', 'join_sagar_setu', 'ocean_safety_platform', 'what_you_get',
        'report_hazard', 'take_photo_report', 'get_alerts', 'danger_alerts', 'view_live_map',
        'know_danger_location', 'stay_safe', 'stay_safe_always', 'create_account', 'completely_free',
        'easy_2_minutes', 'your_name', 'last_name', 'username', 'like_ram', 'like_kumar',
        'like_ram123', 'easy_to_remember', 'mobile_number', 'for_alerts', 'what_do_you_do',
        'select', 'state', 'city', 'like_mumbai_chennai', 'password', 'min_6_characters',
        'confirm_password', 'reenter_password', 'agree_terms', 'already_have_account',
        'login_here', 'back_to_home', 'fisherman', 'coastal_resident', 'researcher', 'other', 'register',
        'normal_person', 'government_official'
    ]
    translations = {key: get_translation(key, lang) for key in translation_keys}
    
    context = {
        'lang': lang,
        'translations': translations,
    }
    
    return render(request, 'main/register_beautiful.html', context)


@login_required
def profile_view(request):
    """
    User profile page with rewards dashboard and profile editing.
    """
    user = request.user

    if request.method == 'POST':
        # Handle profile update
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        
        # Optionally update phone number if your User model has it
        if hasattr(user, 'phone_number'):
            user.phone_number = request.POST.get('phone_number', user.phone_number)
        
        user.save()
        messages.success(request, 'Your profile has been updated successfully!')
        return redirect('profile')

    # Get or create the user's rewards profile
    rewards_profile, created = UserProfile.objects.get_or_create(user=user)
    
    # Get user's submitted reports
    submitted_reports = Report.objects.filter(reported_by=user).order_by('-date_reported')
    
    # Get user's earned badges
    earned_badges = UserBadge.objects.filter(user=user).select_related('badge').order_by('-earned_at')
    
    # Get user's transaction history
    transactions = RewardTransaction.objects.filter(user=user).order_by('-created_at')
    
    # Stats for the profile page
    stats = {
        'total_reports': submitted_reports.count(),
        'verified_reports': submitted_reports.filter(verified=True).count(),
        'pending_reports': submitted_reports.filter(status='pending').count(),
        'resolved_reports': submitted_reports.filter(status='resolved').count(),
    }
    
    context = {
        'user': user,
        'stats': stats,
        'submitted_reports': submitted_reports[:10],  # Show recent 10
        'rewards_profile': rewards_profile,
        'earned_badges': earned_badges,
        'transactions': transactions,
    }
    
    return render(request, 'main/profile.html', context)


@login_required
def redeem_points_view(request):
    """Handles the point redemption logic."""
    if request.method == 'POST':
        user = request.user
        try:
            profile = UserProfile.objects.get(user=user)
        except UserProfile.DoesNotExist:
            messages.error(request, "User profile not found.")
            return redirect('profile')

        points_to_redeem = 1000
        subsidy_amount = Decimal('100.00')

        if profile.available_points >= points_to_redeem:
            # 1. Deduct points
            profile.available_points -= points_to_redeem
            
            # 2. Add subsidy
            profile.total_subsidy_earned += subsidy_amount
            profile.save()

            # Create transaction records
            RewardTransaction.objects.create(
                user=user,
                transaction_type='redeem',
                points=-points_to_redeem,
                reason="Redeemed for subsidy",
                description=f"User redeemed {points_to_redeem} points."
            )
            RewardTransaction.objects.create(
                user=user,
                transaction_type='subsidy',
                points=0,
                subsidy_amount=subsidy_amount,
                reason="Subsidy from point redemption",
                description=f"Converted {points_to_redeem} points to Gé¦{subsidy_amount}."
            )
            messages.success(request, f"Successfully redeemed {points_to_redeem} points for a Gé¦{subsidy_amount} subsidy!")
        else:
            messages.error(request, "You do not have enough points to redeem.")
            
    return redirect('profile')


def sensors_view(request):
    """Sensors overview page"""
    sensors = Sensor.objects.all().order_by('name')
    
    # Get latest readings for each sensor
    for sensor in sensors:
        sensor.latest_reading = sensor.readings.first()
    
    context = {
        'sensors': sensors,
        'total_sensors': sensors.count(),
        'active_sensors': sensors.filter(status='active').count(),
        'maintenance_sensors': sensors.filter(status='maintenance_required').count(),
    }
    
    return render(request, 'main/sensors.html', context)


def reports_view(request):
    """Reports overview page with creation functionality"""
    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.error(request, 'Please login to submit a report.')
            return redirect('login')
            
        # Handle new report creation
        # Handle new report creation
        title = request.POST.get('title')
        report_type = request.POST.get('report_type')
        severity = request.POST.get('severity')
        location = request.POST.get('location')
        description = request.POST.get('description')
        latitude = request.POST.get('latitude')
        longitude = request.POST.get('longitude')
        voice_recording_data = request.POST.get('voice_recording_data')
        voice_duration = request.POST.get('voice_duration')
        
        # Debug logging
        print(f"DEBUG: Voice recording data received: {bool(voice_recording_data)}")
        print(f"DEBUG: Voice duration: {voice_duration}")
        if voice_recording_data:
            print(f"DEBUG: Voice data length: {len(voice_recording_data)}")
            print(f"DEBUG: Voice data prefix: {voice_recording_data[:50] if len(voice_recording_data) > 50 else voice_recording_data}")
        
        if title and report_type and severity and location and description:
            # Generate unique report ID
            import uuid
            report_id = f"RPT-{str(uuid.uuid4())[:8].upper()}"
            
            # Create the report with pending status (requires admin approval)
            report = Report.objects.create(
                id=report_id,
                title=title,
                report_type=report_type,
                severity=severity,
                location=location,
                description=description,
                reported_by=request.user,
                latitude=float(latitude) if latitude else None,
                longitude=float(longitude) if longitude else None,
                status='pending',  # Requires admin approval
                verified=False,   # Not verified until admin approves
            )
            
            # Handle voice recording if present
            if voice_recording_data:
                import base64
                from django.core.files.base import ContentFile
                
                try:
                    print(f"DEBUG: Processing voice recording for report {report_id}")
                    # Extract the base64 data (format: "data:audio/webm;base64,XXXXX")
                    format_part, base64_data = voice_recording_data.split(';base64,')
                    audio_format = format_part.split('/')[1]  # Extract 'webm', 'mp3', etc.
                    print(f"DEBUG: Audio format: {audio_format}")
                    
                    # Decode base64 to binary
                    audio_data = base64.b64decode(base64_data)
                    print(f"DEBUG: Decoded audio data size: {len(audio_data)} bytes")
                    
                    # Create a unique filename
                    filename = f"voice_report_{report_id}.{audio_format}"
                    
                    # Save to the voice_recording field
                    report.voice_recording.save(filename, ContentFile(audio_data), save=True)
                    print(f"DEBUG: Voice recording saved successfully: {filename}")
                    
                except Exception as e:
                    import traceback
                    print(f"ERROR processing voice recording: {e}")
                    print(f"Traceback: {traceback.format_exc()}")
                    messages.warning(request, 'Voice recording could not be processed, but report was saved.')
            else:
                print(f"DEBUG: No voice recording data received for report {report_id}")
            
            
            # Handle image uploads with geotag extraction
            images = request.FILES.getlist('images')
            geotagged_images = 0
            location_verified = False
            
            for image in images:
                from reports.models import ReportImage
                from reports.utils import extract_gps_info, validate_geotag_authenticity
                
                # Save the image first
                report_image = ReportImage.objects.create(
                    report=report,
                    image=image,
                    caption=f"Evidence for {report.title}"
                )
                
                # Extract GPS information from image
                try:
                    gps_info = extract_gps_info(report_image.image.path)
                    if gps_info:
                        report_image.gps_latitude = gps_info['latitude']
                        report_image.gps_longitude = gps_info['longitude']
                        report_image.gps_timestamp = gps_info['timestamp']
                        report_image.camera_make = gps_info['camera_make']
                        report_image.camera_model = gps_info['camera_model']
                        report_image.save()
                        
                        geotagged_images += 1
                        
                        # Validate location authenticity
                        if report.latitude and report.longitude:
                            if validate_geotag_authenticity(
                                report.latitude, report.longitude,
                                gps_info['latitude'], gps_info['longitude']
                            ):
                                location_verified = True
                except Exception as e:
                    print(f"Error processing image geotags: {e}")
            
            # Provide feedback about geotag processing
            if geotagged_images > 0:
                if location_verified:
                    messages.success(request, 
                        f'Report submitted successfully with {geotagged_images} geotagged image(s)! '
                        'Location verified. Awaiting admin approval.')
                else:
                    messages.warning(request, 
                        f'Report submitted with {geotagged_images} geotagged image(s), '
                        'but location could not be verified. Awaiting admin review.')
            else:
                messages.info(request, 
                    'Report submitted successfully! Note: No geotagged images detected. '
                    'Awaiting admin approval.')
            
            return redirect('reports')
        else:
            messages.error(request, 'Please fill in all required fields.')
    
    reports = Report.objects.select_related('reported_by').order_by('-date_reported')
    
    # Filter by type if provided
    type_filter = request.GET.get('type')
    if type_filter:
        reports = reports.filter(report_type=type_filter)
    
    # Filter by status if provided
    status_filter = request.GET.get('status')
    if status_filter:
        reports = reports.filter(status=status_filter)
    
    # Filter by severity if provided
    severity_filter = request.GET.get('severity')
    if severity_filter:
        reports = reports.filter(severity=severity_filter)
    
    # Filter by location if provided (search in location, title, and description)
    location_filter = request.GET.get('location')
    if location_filter:
        from django.db.models import Q
        reports = reports.filter(
            Q(location__icontains=location_filter) |
            Q(title__icontains=location_filter) |
            Q(description__icontains=location_filter)
        )
    
    context = {
        'reports': reports,
        'total_reports': Report.objects.count(),
        'pending_reports': Report.objects.filter(status='pending').count(),
        'verified_reports': Report.objects.filter(verified=True).count(),
        'critical_reports': Report.objects.filter(severity='critical').count(),
        'type_filter': type_filter,
        'status_filter': status_filter,
        'severity_filter': severity_filter,
        'location_filter': location_filter,
    }
    
    return render(request, 'main/reports.html', context)


def analytics_view(request):
    """Analytics and charts page - Redirect to external social media analytics"""
    return redirect('https://practicedly-glossemic-terry.ngrok-free.dev/social-media/')


def login_view(request):
    """User login page with demo data"""
    # Get language from session
    lang = request.session.get('language', 'en')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.status == 'active':
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Your account is not active.')
        else:
            messages.error(request, 'Invalid username or password.')
    
    # Show verified demo reports on login page
    demo_reports = Report.objects.select_related('reported_by').filter(
        verified=True, 
        status='verified'
    ).order_by('-date_reported')[:3]
    
    demo_stats = {
        'total_reports': Report.objects.filter(verified=True).count(),
        'active_sensors': Sensor.objects.filter(is_active=True).count(),
        'critical_alerts': Report.objects.filter(severity='critical', verified=True).count(),
    }
    
    # Add translations
    translation_keys = [
        'sagar_setu_logo_text', 'welcome_back', 'login_to_account', 'username', 'password',
        'login', 'dont_have_account', 'register_here', 'back_to_home'
    ]
    translations = {key: get_translation(key, lang) for key in translation_keys}
    
    context = {
        'demo_reports': demo_reports,
        'demo_stats': demo_stats,
        'lang': lang,
        'translations': translations,
    }
    
    return render(request, 'main/login_beautiful.html', context)


def logout_view(request):
    """User logout"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


def register_view(request):
    """User registration page"""
    # Get language from session
    lang = request.session.get('language', 'en')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone_number = request.POST.get('phone_number')
        user_type = request.POST.get('user_type', 'citizen')
        state = request.POST.get('state', '')
        city = request.POST.get('city', '')
        aadhar_number = request.POST.get('aadhar_number', '')
        aadhar_photo = request.FILES.get('aadhar_photo')
        
        # Validation
        if password1 != password2:
            messages.error(request, 'añ¬añ+añ+añ¦añ¦aÑìañí añ«aÑêañÜ añ¿añ¦aÑÇañé añ¦aÑï añ¦añ¦aÑç! / Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'añ»aÑéañ£añ+añ¦añ¿aÑçañ« añ¬añ¦añ¦aÑç añ+aÑç añ¦aÑê! / Username already exists.')
        else:
            # Create user
            user = User.objects.create_user(
                username=username,
                password=password1,
                first_name=first_name,
                last_name=last_name,
                user_type=user_type,
                location=f"{city}, {state}" if city and state else city or state,
                phone_number=phone_number,
                aadhar_number=aadhar_number
            )
            # Store Aadhar photo if provided
            if aadhar_photo:
                user.aadhar_photo = aadhar_photo
                user.save()
            
            messages.success(request, 'añàañòañ+añëañéañƒ añ¼añ¿ añùañ»añ+! añåañ¬añòaÑç añåañºañ+añ¦ añ¦añ+añ¦añ¦añú añ+añ½añ¦aññañ+añ¬aÑéañ¦aÑìañ¦añò añ+añ¦aÑçañ£aÑç añùañÅaÑñ añàañ¼ añ¦aÑëañùañ+añ¿ añòañ¦aÑçañé / Account created! Your Aadhar details saved successfully. Please log in.')
            return redirect('login')
    
    # Add translations
    translation_keys = [
        'sagar_setu_logo_text', 'join_sagar_setu', 'ocean_safety_platform', 'what_you_get',
        'report_hazard', 'take_photo_report', 'get_alerts', 'danger_alerts', 'view_live_map',
        'know_danger_location', 'stay_safe', 'stay_safe_always', 'create_account', 'completely_free',
        'easy_2_minutes', 'your_name', 'last_name', 'username', 'like_ram', 'like_kumar',
        'like_ram123', 'easy_to_remember', 'mobile_number', 'for_alerts', 'what_do_you_do',
        'select', 'state', 'city', 'like_mumbai_chennai', 'password', 'min_6_characters',
        'confirm_password', 'reenter_password', 'agree_terms', 'already_have_account',
        'login_here', 'back_to_home', 'fisherman', 'coastal_resident', 'researcher', 'other', 'register',
        'normal_person', 'government_official'
    ]
    translations = {key: get_translation(key, lang) for key in translation_keys}
    
    context = {
        'lang': lang,
        'translations': translations,
    }
    
    return render(request, 'main/register_beautiful.html', context)
