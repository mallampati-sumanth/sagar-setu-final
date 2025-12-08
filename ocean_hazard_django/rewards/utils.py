from django.utils import timezone
from .models import UserProfile, RewardTransaction

# Point values for different report severities
SEVERITY_POINTS = {
    'low': 10,
    'medium': 20,
    'high': 30,
    'critical': 50,
}

def award_points_for_verified_report(report):
    """
    Awards points to the user who submitted a verified report.
    Creates a UserProfile if one does not exist.
    Logs the transaction.
    """
    if not report.reported_by:
        return None, "Report has no associated user."

    user = report.reported_by
    
    # Get or create a user profile
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    # Check if points have already been awarded for this report
    if RewardTransaction.objects.filter(related_report=report, user=user).exists():
        return None, f"Points already awarded for report {report.id}."

    points_to_award = SEVERITY_POINTS.get(report.severity, 0)
    
    if points_to_award > 0:
        # Update user profile points
        profile.total_points += points_to_award
        profile.available_points += points_to_award
        profile.verified_reports += 1
        profile.last_report_date = timezone.now().date()
        profile.save()
        
        # Create a transaction record
        transaction = RewardTransaction.objects.create(
            user=user,
            transaction_type='earn',
            points=points_to_award,
            reason=f"Verified report submission: {report.get_report_type_display()}",
            description=f"Awarded for report ID: {report.id}",
            related_report=report
        )
        
        return transaction, f"Awarded {points_to_award} points to {user.username}."
        
    return None, "No points awarded for this report's severity."

