"""
Community Validation Views
Handle voting and validation display for nearby users
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import Q
from django.contrib import messages

from .models import Report
from .models_community_validation import CommunityValidation, CommunityVote


@login_required
def nearby_reports_for_validation(request):
    """
    Show reports within radius that need community validation
    Only shows reports where validation window is active
    """
    # Get user's current location from request (can be from GPS or manual input)
    user_lat = request.GET.get('lat')
    user_lon = request.GET.get('lon')
    
    if not user_lat or not user_lon:
        # Show page with location request
        return render(request, 'reports/nearby_validations.html', {
            'message': 'Please share your location to see nearby reports for validation',
            'user_location': None,
            'validations': [],
            'radius_km': 5
        })
    
    user_lat = float(user_lat)
    user_lon = float(user_lon)
    
    # Get all active validations
    active_validations = CommunityValidation.objects.filter(
        is_validation_active=True
    ).select_related('report')
    
    # Filter by distance and check if user already voted
    nearby_validations = []
    for validation in active_validations:
        # Check if validation expired
        if validation.is_expired:
            validation.check_and_auto_close()
            continue
        
        # Calculate distance
        distance = CommunityVote.calculate_distance(
            user_lat, user_lon,
            validation.report.latitude,
            validation.report.longitude
        )
        
        # Check if within radius
        if distance <= validation.validation_radius_km:
            # Check if user already voted
            has_voted = validation.votes.filter(user=request.user).exists()
            
            nearby_validations.append({
                'validation': validation,
                'report': validation.report,
                'distance_km': round(distance, 2),
                'has_voted': has_voted,
                'user_vote': validation.votes.filter(user=request.user).first() if has_voted else None
            })
    
    # Sort by distance
    nearby_validations.sort(key=lambda x: x['distance_km'])
    
    # Prepare validation data for template
    validations_for_template = []
    for item in nearby_validations:
        val = item['validation']
        validations_for_template.append({
            'id': val.id,
            'report': val.report,
            'distance_km': item['distance_km'],
            'upvotes_count': val.upvotes_count,
            'downvotes_count': val.downvotes_count,
            'confidence_score': val.confidence_score,
            'time_remaining': str(val.time_remaining).split('.')[0] if not val.is_expired else 'Expired',
            'validation_start_time': val.validation_start_time,
            'user_voted': item['has_voted'],
            'user_vote_type': item['user_vote'].vote_type if item['user_vote'] else None,
        })
    
    context = {
        'validations': validations_for_template,
        'user_location': {'latitude': user_lat, 'longitude': user_lon},
        'radius_km': 5,
        'total_count': len(validations_for_template),
    }
    
    return render(request, 'reports/nearby_validations.html', context)


@login_required
@require_POST
def submit_community_vote(request, validation_id):
    """
    Submit an upvote or downvote for a report
    """
    import json
    
    validation = get_object_or_404(CommunityValidation, id=validation_id)
    
    # Check if validation is still active
    if not validation.is_validation_active or validation.is_expired:
        return JsonResponse({
            'success': False,
            'message': 'Validation window has closed'
        }, status=400)
    
    # Check if user already voted
    if validation.votes.filter(user=request.user).exists():
        return JsonResponse({
            'success': False,
            'message': 'You have already voted on this report'
        }, status=400)
    
    # Get vote data from JSON body
    try:
        data = json.loads(request.body)
        vote_type = data.get('vote_type')  # 'upvote' or 'downvote'
        user_lat = float(data.get('user_latitude'))
        user_lon = float(data.get('user_longitude'))
        comment = data.get('comment', '')
    except (json.JSONDecodeError, ValueError, TypeError) as e:
        return JsonResponse({
            'success': False,
            'message': f'Invalid request data: {str(e)}'
        }, status=400)
    
    # Validate vote type
    if vote_type not in ['upvote', 'downvote']:
        return JsonResponse({
            'success': False,
            'message': 'Invalid vote type. Must be "upvote" or "downvote"'
        }, status=400)
    
    # Calculate distance
    distance = CommunityVote.calculate_distance(
        user_lat, user_lon,
        validation.report.latitude,
        validation.report.longitude
    )
    
    # Check if user is within validation radius
    if distance > validation.validation_radius_km:
        return JsonResponse({
            'success': False,
            'message': f'You must be within {validation.validation_radius_km}km of the report to vote (you are {distance:.1f}km away)'
        }, status=400)
    
    # Create the vote
    vote = CommunityVote.objects.create(
        validation=validation,
        user=request.user,
        vote_type=vote_type,
        user_latitude=user_lat,
        user_longitude=user_lon,
        distance_from_report_km=distance,
        comment=comment,
        ip_address=get_client_ip(request)
    )
    
    return JsonResponse({
        'success': True,
        'message': 'Your vote has been recorded',
        'upvotes': validation.upvotes_count,
        'downvotes': validation.downvotes_count,
        'confidence_score': validation.confidence_score,
    })


@login_required
def validation_detail(request, validation_id):
    """
    Show detailed view of a community validation
    """
    validation = get_object_or_404(
        CommunityValidation.objects.select_related('report'),
        id=validation_id
    )
    
    # Auto-close if expired
    validation.check_and_auto_close()
    
    # Get all votes
    votes = validation.votes.select_related('user').order_by('-voted_at')
    
    # Check if current user voted
    user_vote = votes.filter(user=request.user).first() if request.user.is_authenticated else None
    
    # Get user location if available
    user_lat = request.GET.get('lat')
    user_lon = request.GET.get('lon')
    user_distance = None
    
    if user_lat and user_lon:
        user_distance = CommunityVote.calculate_distance(
            float(user_lat), float(user_lon),
            validation.report.latitude,
            validation.report.longitude
        )
    
    context = {
        'validation': validation,
        'report': validation.report,
        'recent_votes': votes[:10],  # Show last 10 votes
        'total_votes': validation.total_votes,
        'upvote_percentage': (validation.upvotes_count / validation.total_votes * 100) if validation.total_votes > 0 else 0,
        'user_voted': bool(user_vote),
        'user_vote_type': user_vote.vote_type if user_vote else None,
        'user_distance': round(user_distance, 2) if user_distance else None,
        'can_vote': (
            request.user.is_authenticated and
            not user_vote and
            validation.is_validation_active and
            not validation.is_expired and
            user_distance and
            user_distance <= validation.validation_radius_km
        ) if user_distance else False,
    }
    
    return render(request, 'reports/validation_detail.html', context)


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


# API Endpoints for AJAX/Mobile

@login_required
def api_nearby_validations(request):
    """
    API endpoint to get nearby validations as JSON
    """
    lat = request.GET.get('lat')
    lon = request.GET.get('lon')
    radius = float(request.GET.get('radius', 5.0))  # Default 5km
    
    if not lat or not lon:
        return JsonResponse({'error': 'Location required'}, status=400)
    
    lat, lon = float(lat), float(lon)
    
    active_validations = CommunityValidation.objects.filter(
        is_validation_active=True
    ).select_related('report')
    
    results = []
    for validation in active_validations:
        if validation.is_expired:
            validation.check_and_auto_close()
            continue
        
        distance = CommunityVote.calculate_distance(
            lat, lon,
            validation.report.latitude,
            validation.report.longitude
        )
        
        if distance <= radius:
            has_voted = validation.votes.filter(user=request.user).exists()
            
            results.append({
                'id': validation.id,
                'report_id': validation.report.id,
                'report_type': validation.report.report_type,
                'title': validation.report.title,
                'location': validation.report.location,
                'latitude': validation.report.latitude,
                'longitude': validation.report.longitude,
                'severity': validation.report.severity,
                'distance_km': round(distance, 2),
                'upvotes': validation.upvotes_count,
                'downvotes': validation.downvotes_count,
                'confidence_score': validation.confidence_score,
                'time_remaining_seconds': int(validation.time_remaining.total_seconds()),
                'has_voted': has_voted,
                'validation_radius_km': validation.validation_radius_km,
            })
    
    return JsonResponse({
        'validations': results,
        'count': len(results),
    })


@login_required
@require_POST
def api_submit_vote(request):
    """
    API endpoint to submit vote (for mobile apps)
    """
    import json
    
    try:
        data = json.loads(request.body)
        validation_id = data.get('validation_id')
        vote_type = data.get('vote_type')
        lat = float(data.get('latitude'))
        lon = float(data.get('longitude'))
        comment = data.get('comment', '')
        
        validation = get_object_or_404(CommunityValidation, id=validation_id)
        
        # Validation checks
        if not validation.is_validation_active or validation.is_expired:
            return JsonResponse({'error': 'Validation window closed'}, status=400)
        
        if validation.votes.filter(user=request.user).exists():
            return JsonResponse({'error': 'Already voted'}, status=400)
        
        distance = CommunityVote.calculate_distance(
            lat, lon,
            validation.report.latitude,
            validation.report.longitude
        )
        
        if distance > validation.validation_radius_km:
            return JsonResponse({
                'error': f'Too far from report location ({distance:.1f}km > {validation.validation_radius_km}km)'
            }, status=400)
        
        # Create vote
        vote = CommunityVote.objects.create(
            validation=validation,
            user=request.user,
            vote_type=vote_type,
            user_latitude=lat,
            user_longitude=lon,
            distance_from_report_km=distance,
            comment=comment,
            ip_address=get_client_ip(request)
        )
        
        return JsonResponse({
            'success': True,
            'upvotes': validation.upvotes_count,
            'downvotes': validation.downvotes_count,
            'confidence_score': validation.confidence_score,
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
