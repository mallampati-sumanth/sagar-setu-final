from django.shortcuts import render, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count, Q, Avg
from datetime import datetime, timedelta
import json

from .models import TelegramUser, ImageSubmission, ChatbotInteraction, BotConfiguration


@staff_member_required
def chatbot_analytics_dashboard(request):
    """Main analytics dashboard for chatbot data"""
    
    # Get basic statistics
    stats = {
        'total_users': TelegramUser.objects.count(),
        'approved_users': TelegramUser.objects.filter(registration_status='approved').count(),
        'pending_users': TelegramUser.objects.filter(registration_status='pending').count(),
        'total_submissions': ImageSubmission.objects.count(),
        'submissions_today': ImageSubmission.objects.filter(submission_time__date=timezone.now().date()).count(),
        'submissions_this_week': ImageSubmission.objects.filter(
            submission_time__gte=timezone.now() - timedelta(days=7)
        ).count(),
    }
    
    # Get recent submissions
    recent_submissions = ImageSubmission.objects.select_related('telegram_user').order_by('-submission_time')[:10]
    
    # Get pending approvals
    pending_users = TelegramUser.objects.filter(registration_status='pending').order_by('-registration_date')[:5]
    
    # Get hazard type distribution
    hazard_stats = ImageSubmission.objects.values('hazard_type').annotate(
        count=Count('id')
    ).order_by('-count')
    
    context = {
        'stats': stats,
        'recent_submissions': recent_submissions,
        'pending_users': pending_users,
        'hazard_stats': hazard_stats,
        'page_title': 'Telegram Bot Analytics'
    }
    
    return render(request, 'chatbot/analytics_dashboard.html', context)


@staff_member_required
def submissions_map_data(request):
    """API endpoint for map data of submissions"""
    
    # Get submissions with location data
    submissions = ImageSubmission.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False
    ).select_related('telegram_user')
    
    # Apply filters
    hazard_type = request.GET.get('hazard_type')
    if hazard_type:
        submissions = submissions.filter(hazard_type=hazard_type)
    
    days_back = request.GET.get('days', 30)
    try:
        days_back = int(days_back)
        cutoff_date = timezone.now() - timedelta(days=days_back)
        submissions = submissions.filter(submission_time__gte=cutoff_date)
    except (ValueError, TypeError):
        pass
    
    # Prepare map data
    map_data = []
    for submission in submissions:
        map_data.append({
            'id': str(submission.submission_id),
            'lat': float(submission.latitude),
            'lng': float(submission.longitude),
            'title': f"{submission.hazard_type or 'Unknown'} - {submission.telegram_user.get_full_name()}",
            'description': submission.user_prompt[:100] + ('...' if len(submission.user_prompt) > 100 else ''),
            'hazard_type': submission.hazard_type,
            'severity': submission.severity_level,
            'date': submission.submission_time.isoformat(),
            'user': submission.telegram_user.get_full_name(),
            'status': submission.processing_status,
            'image_url': submission.image.url if submission.image else None
        })
    
    return JsonResponse({
        'submissions': map_data,
        'total_count': len(map_data)
    })


@staff_member_required  
def submissions_timeline_data(request):
    """API endpoint for timeline chart data"""
    
    days_back = int(request.GET.get('days', 30))
    cutoff_date = timezone.now() - timedelta(days=days_back)
    
    # Get daily submission counts
    daily_counts = {}
    submissions = ImageSubmission.objects.filter(submission_time__gte=cutoff_date)
    
    for submission in submissions:
        date_key = submission.submission_time.date().isoformat()
        if date_key not in daily_counts:
            daily_counts[date_key] = {'total': 0, 'by_hazard': {}}
        
        daily_counts[date_key]['total'] += 1
        
        hazard = submission.hazard_type or 'unknown'
        if hazard not in daily_counts[date_key]['by_hazard']:
            daily_counts[date_key]['by_hazard'][hazard] = 0
        daily_counts[date_key]['by_hazard'][hazard] += 1
    
    # Fill in missing dates with zero counts
    current_date = cutoff_date.date()
    end_date = timezone.now().date()
    
    timeline_data = []
    while current_date <= end_date:
        date_key = current_date.isoformat()
        timeline_data.append({
            'date': date_key,
            'total': daily_counts.get(date_key, {}).get('total', 0),
            'by_hazard': daily_counts.get(date_key, {}).get('by_hazard', {})
        })
        current_date += timedelta(days=1)
    
    return JsonResponse({
        'timeline': timeline_data
    })


@staff_member_required
def user_activity_data(request):
    """API endpoint for user activity statistics"""
    
    # Get user registration timeline
    registration_timeline = {}
    users = TelegramUser.objects.all()
    
    for user in users:
        date_key = user.registration_date.date().isoformat()
        if date_key not in registration_timeline:
            registration_timeline[date_key] = {'total': 0, 'approved': 0, 'pending': 0, 'rejected': 0}
        
        registration_timeline[date_key]['total'] += 1
        registration_timeline[date_key][user.registration_status] += 1
    
    # Get most active users
    active_users = TelegramUser.objects.annotate(
        submission_count=Count('image_submissions')
    ).filter(
        submission_count__gt=0
    ).order_by('-submission_count')[:10]
    
    active_users_data = []
    for user in active_users:
        active_users_data.append({
            'name': user.get_full_name(),
            'organization': user.organization or 'Not specified',
            'submissions': user.submission_count,
            'last_activity': user.last_activity.isoformat() if user.last_activity else None
        })
    
    return JsonResponse({
        'registration_timeline': registration_timeline,
        'active_users': active_users_data
    })


@staff_member_required
def submission_detail(request, submission_id):
    """Detailed view of a specific submission"""
    
    submission = get_object_or_404(ImageSubmission, submission_id=submission_id)
    
    # Get related interactions
    interactions = ChatbotInteraction.objects.filter(
        telegram_user=submission.telegram_user,
        timestamp__date=submission.submission_time.date()
    ).order_by('timestamp')
    
    context = {
        'submission': submission,
        'interactions': interactions,
        'page_title': f'Submission {submission.submission_id}'
    }
    
    return render(request, 'chatbot/submission_detail.html', context)


@staff_member_required
def bot_status(request):
    """Bot status and configuration view"""
    
    try:
        config = BotConfiguration.objects.filter(is_active=True).first()
    except BotConfiguration.DoesNotExist:
        config = None
    
    # Get recent interactions
    recent_interactions = ChatbotInteraction.objects.select_related('telegram_user').order_by('-timestamp')[:20]
    
    # Get error logs (if any)
    error_submissions = ImageSubmission.objects.filter(processing_status='error').order_by('-submission_time')[:10]
    
    context = {
        'config': config,
        'recent_interactions': recent_interactions,
        'error_submissions': error_submissions,
        'page_title': 'Bot Status & Configuration'
    }
    
    return render(request, 'chatbot/bot_status.html', context)