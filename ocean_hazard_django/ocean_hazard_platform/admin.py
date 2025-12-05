from django.contrib import admin
from django.contrib.admin import AdminSite
from django.shortcuts import render
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
import json


class SagarSetuAdminSite(AdminSite):
    site_header = "SagarSetu Administration"
    site_title = "SagarSetu Admin Portal"
    index_title = "Ocean Hazard Monitoring System"
    
    def index(self, request, extra_context=None):
        """
        Display custom admin index with dashboard statistics
        """
        from reports.models import Report
        from users.models import User
        from chatbot.models import ImageSubmission
        
        # Statistics
        pending_reports = Report.objects.filter(status='pending', verified=False).count()
        critical_reports = Report.objects.filter(severity='critical', status__in=['pending', 'active']).count()
        total_users = User.objects.filter(is_active=True).count()
        
        # Resolved today
        today = timezone.now().date()
        resolved_today = Report.objects.filter(
            status='resolved',
            date_resolved__date=today
        ).count()
        
        # Telegram submissions
        telegram_submissions = ImageSubmission.objects.filter(
            submission_time__gte=timezone.now() - timedelta(days=30)
        ).count()
        
        # Geotagged reports
        geotagged_reports = Report.objects.filter(
            latitude__isnull=False,
            longitude__isnull=False
        ).count()
        
        # Recent reports
        recent_reports = Report.objects.select_related('reported_by').order_by('-date_reported')[:10]
        
        # Reports by type for chart
        report_types = Report.objects.values('report_type').annotate(count=Count('id')).order_by('-count')
        report_types_labels = json.dumps([rt.get('report_type', 'Unknown') for rt in report_types])
        report_types_data = json.dumps([rt['count'] for rt in report_types])
        
        # Reports by severity for chart
        severity_counts = {
            'low': Report.objects.filter(severity='low').count(),
            'medium': Report.objects.filter(severity='medium').count(),
            'high': Report.objects.filter(severity='high').count(),
            'critical': Report.objects.filter(severity='critical').count(),
        }
        severity_data = json.dumps([
            severity_counts['low'],
            severity_counts['medium'],
            severity_counts['high'],
            severity_counts['critical']
        ])
        
        context = {
            'pending_reports': pending_reports,
            'critical_reports': critical_reports,
            'total_users': total_users,
            'resolved_today': resolved_today,
            'telegram_submissions': telegram_submissions,
            'geotagged_reports': geotagged_reports,
            'recent_reports': recent_reports,
            'report_types_labels': report_types_labels,
            'report_types_data': report_types_data,
            'severity_data': severity_data,
            **(extra_context or {})
        }
        
        request.current_app = self.name
        
        print("🌊 CUSTOM ADMIN SITE INDEX METHOD CALLED! 🌊")
        print(f"Template being used: admin/index_clean.html")
        print(f"Request path: {request.path}")
        
        return render(request, 'admin/index_clean.html', context)


# Create custom admin site instance
admin_site = SagarSetuAdminSite(name='sagarsetu_admin')

# Apply custom titles to the default admin site as a fallback
admin.site.site_header = "SagarSetu Administration"
admin.site.site_title = "SagarSetu Admin Portal"
admin.site.index_title = "Ocean Hazard Monitoring System"
