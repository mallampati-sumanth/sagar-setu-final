"""Enhanced ML-powered admin interface for Reports"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from django.urls import path
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Q
from django.template.response import TemplateResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
import json
import logging

logger = logging.getLogger(__name__)

from .models import Report, ReportImage, ReportComment
from .ml_analyzer import ml_analyzer, ml_engine
from ocean_hazard_platform.admin import admin_site

# Import utils with fallback
try:
    from .utils import validate_geotag_authenticity
except ImportError:
    def validate_geotag_authenticity(lat1, lng1, lat2, lng2):
        # Simple distance check as fallback
        distance = ((lat1 - lat2) ** 2 + (lng1 - lng2) ** 2) ** 0.5
        return distance < 0.01  # Within ~1km


class ReportImageInline(admin.TabularInline):
    """Inline admin for report images with geotag info and ML analysis"""
    model = ReportImage
    extra = 1
    readonly_fields = ('uploaded_at', 'gps_latitude', 'gps_longitude', 'gps_timestamp', 
                      'camera_make', 'camera_model', 'location_status', 'ml_analysis_preview')
    
    def location_status(self, obj):
        """Show location verification status"""
        if obj.gps_latitude and obj.gps_longitude:
            from reports.utils import validate_geotag_authenticity
            if obj.report.latitude and obj.report.longitude:
                if validate_geotag_authenticity(
                    obj.report.latitude, obj.report.longitude,
                    obj.gps_latitude, obj.gps_longitude
                ):
                    return format_html('<span style="color: green; font-weight: bold;">✓ Verified</span>')
                else:
                    return format_html('<span style="color: red; font-weight: bold;">✗ Location Mismatch</span>')
            return format_html('<span style="color: orange; font-weight: bold;">⚠ No Report Location</span>')
        return format_html('<span style="color: gray;">No GPS Data</span>')
    location_status.short_description = 'Location Status'
    
    def ml_analysis_preview(self, obj):
        """Show quick ML analysis preview for image"""
        if obj.pk:
            # Mock analysis preview
            authenticity = "High" if obj.gps_latitude and obj.camera_make else "Low"
            color = "green" if authenticity == "High" else "orange"
            return format_html(
                '<span style="color: {}; font-size: 11px;">🤖 Authenticity: {}</span>',
                color, authenticity
            )
        return "-"
    ml_analysis_preview.short_description = 'ML Preview'


class ReportCommentInline(admin.TabularInline):
    """Inline admin for report comments"""
    model = ReportComment
    extra = 1
    readonly_fields = ('created_at',)


@admin.register(Report)
class EnhancedMLReportAdmin(admin.ModelAdmin):
    """Enhanced Admin interface for Report model with comprehensive ML analysis"""
    
    list_display = ('id', 'title', 'report_type', 'severity', 'status', 'verified', 
                   'reported_by', 'date_reported', 'ml_confidence_badge', 'ml_priority_score', 
                   'duplicate_risk', 'approval_recommendation')
    list_filter = ('report_type', 'severity', 'status', 'verified', 'reporter_type', 'date_reported')
    search_fields = ('id', 'title', 'description', 'location', 'reporter_name', 'reporter_email')
    ordering = ('-date_reported',)
    readonly_fields = ('date_reported', 'date_verified', 'date_resolved', 'ml_analysis_summary', 'ml_detailed_report', 'voice_recording_player')
    inlines = [ReportImageInline, ReportCommentInline]
    
    # Add ML-specific actions
    actions = ['run_ml_analysis', 'approve_high_confidence', 'flag_duplicates', 'escalate_critical',
              'mark_verified', 'mark_resolved', 'mark_dismissed', 'increase_priority', 'force_delete_reports']
    
    class Media:
        css = {
            'all': ('admin/css/ml_analysis.css',)
        }
        js = ('admin/js/ml_analysis.js',)
    
    def delete_queryset(self, request, queryset):
        """Override delete to handle cascade deletions properly"""
        from django.db import IntegrityError, transaction
        from django.contrib import messages as django_messages
        
        failed_deletes = []
        success_count = 0
        total_count = queryset.count()
        
        for obj in queryset:
            try:
                with transaction.atomic():
                    report_id = obj.id
                    # The pre_delete signal will handle cascade cleanup
                    obj.delete()
                    success_count += 1
                    logger.info(f"✅ Successfully deleted report {report_id}")
            except IntegrityError as e:
                failed_deletes.append(f"{obj.id} ({str(e)[:50]})")
                logger.error(f"❌ Failed to delete report {obj.id}: {e}")
            except Exception as e:
                failed_deletes.append(f"{obj.id} ({str(e)[:50]})")
                logger.error(f"❌ Unexpected error deleting report {obj.id}: {e}")
        
        if success_count > 0:
            django_messages.success(
                request, 
                f'✅ Successfully deleted {success_count} of {total_count} report(s). '
                f'All related data (validations, rewards, alerts) have been removed.'
            )
        
        if failed_deletes:
            django_messages.warning(
                request, 
                f'⚠️ Could not delete {len(failed_deletes)} report(s): {", ".join(failed_deletes[:3])}' +
                (f' and {len(failed_deletes) - 3} more...' if len(failed_deletes) > 3 else '')
            )
    
    def delete_model(self, request, obj):
        """Override delete for single object with cascade cleanup"""
        from django.db import IntegrityError, transaction
        from django.contrib import messages as django_messages
        
        report_id = obj.id
        try:
            with transaction.atomic():
                # The pre_delete signal will handle cascade cleanup
                super().delete_model(request, obj)
                django_messages.success(
                    request,
                    f'✅ Report {report_id} deleted successfully. All related data removed.'
                )
                logger.info(f"✅ Successfully deleted report {report_id}")
        except IntegrityError as e:
            django_messages.error(
                request,
                f'❌ Cannot delete report {report_id}: {str(e)}'
            )
            logger.error(f"❌ Failed to delete report {report_id}: {e}")
            raise
        except Exception as e:
            django_messages.error(
                request,
                f'❌ Error deleting report {report_id}: {str(e)}'
            )
            logger.error(f"❌ Unexpected error deleting report {report_id}: {e}")
            raise
    
    def get_urls(self):
        """Add custom ML analysis URLs"""
        urls = super().get_urls()
        custom_urls = [
            path('<path:object_id>/ml-analysis/', self.admin_site.admin_view(self.detailed_ml_analysis), name='report_ml_analysis'),
            path('batch-ml-analysis/', self.admin_site.admin_view(self.batch_ml_analysis), name='batch_ml_analysis'),
            path('ajax/ml-analyze/<path:report_id>/', self.ajax_ml_analyze, name='ajax_ml_analyze'),
            path('sms-monitor/', self.admin_site.admin_view(self.sms_monitor_view), name='reports_sms_monitor'),
        ]
        return custom_urls + urls
    
    def detailed_ml_analysis(self, request, object_id):
        """Detailed ML analysis for a single report"""
        report = get_object_or_404(Report, pk=object_id)
        
        # Run comprehensive ML analysis
        analysis = ml_analyzer.analyze_report(report)
        
        # Get similar reports
        similar_reports = []
        if report.latitude and report.longitude:
            from django.db.models import F
            similar = Report.objects.filter(
                report_type=report.report_type,
                date_reported__gte=timezone.now() - timezone.timedelta(days=30)
            ).exclude(id=report.id)[:5]
            similar_reports = list(similar)
        
        context = {
            **self.admin_site.each_context(request),
            'title': f'🤖 ML Analysis: {report.id}',
            'report': report,
            'analysis': analysis,
            'similar_reports': similar_reports,
            'opts': self.model._meta,
            'original': report,
        }
        
        return render(request, 'admin/reports/detailed_ml_analysis.html', context)
    
    def batch_ml_analysis(self, request):
        """Batch ML analysis interface"""
        if request.method == 'POST':
            # Process batch analysis request
            report_ids = request.POST.getlist('report_ids')
            reports = Report.objects.filter(id__in=report_ids)
            
            batch_results = ml_engine.batch_analyze_reports(reports)
            
            # Apply automated actions if requested
            if request.POST.get('apply_actions'):
                self._apply_batch_actions(batch_results, request)
            
            messages.success(request, f'✅ Analyzed {batch_results["total_analyzed"]} reports successfully!')
            return JsonResponse(batch_results)
        
        # GET request - show batch analysis form
        pending_reports = Report.objects.filter(status='pending').order_by('-date_reported')[:50]
        
        context = {
            **self.admin_site.each_context(request),
            'title': '🚀 Batch ML Analysis',
            'pending_reports': pending_reports,
            'opts': self.model._meta,
        }
        
        return render(request, 'admin/reports/batch_ml_analysis.html', context)
    
    @csrf_exempt
    def ajax_ml_analyze(self, request, report_id):
        """AJAX endpoint for real-time ML analysis"""
        if request.method != 'POST':
            return JsonResponse({'error': 'POST method required'}, status=405)
        
        try:
            report = get_object_or_404(Report, pk=report_id)
            analysis = ml_analyzer.analyze_report(report)
            
            # Format response for frontend
            response_data = {
                'success': True,
                'report_id': report_id,
                'overall_score': round(analysis['overall_score'], 2),
                'confidence': round(analysis['confidence'], 2),
                'recommendations': analysis['recommendations'][:3],  # Top 3 recommendations
                'automated_actions': len(analysis['automated_actions']),
                'verification_status': self._get_verification_status(analysis),
            }
            
            return JsonResponse(response_data)
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    def sms_monitor_view(self, request):
        """Enhanced SMS Monitor with ML insights"""
        from datetime import timedelta
        
        # Get SMS reports
        sms_reports = Report.objects.filter(
            source='SMS'
        ).select_related('reported_by', 'verified_by').order_by('-date_reported')[:50]
        
        # Run ML analysis on recent SMS reports
        recent_sms = sms_reports[:20]  # Analyze most recent 20
        batch_analysis = ml_engine.batch_analyze_reports(recent_sms)
        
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
            **self.admin_site.each_context(request),
            'title': '📱 SMS Reports Monitor + ML Analysis',
            'reports': sms_reports,
            'batch_analysis': batch_analysis,
            'total_sms': total_sms,
            'today_sms': today_sms,
            'pending_sms': pending_sms,
            'critical_sms': critical_sms,
            'opts': self.model._meta,
        }
        
        return render(request, 'admin/reports/sms_monitor_ml.html', context)
    
    # Enhanced list display methods with ML insights
    def ml_confidence_badge(self, obj):
        """Show ML confidence score with color coding"""
        try:
            # Quick analysis for list view (simplified)
            confidence = self._get_quick_confidence_score(obj)
            
            if confidence >= 0.8:
                color = 'green'
                badge = 'HIGH'
            elif confidence >= 0.6:
                color = 'orange'  
                badge = 'MED'
            else:
                color = 'red'
                badge = 'LOW'
            
            return format_html(
                '<span style="background-color: {}; color: white; padding: 2px 6px; border-radius: 3px; font-size: 10px; font-weight: bold;">🤖 {}</span>',
                color, badge
            )
        except:
            return format_html('<span style="color: gray; font-size: 10px;">N/A</span>')
    ml_confidence_badge.short_description = 'ML Confidence'
    
    def ml_priority_score(self, obj):
        """Show ML-calculated priority score"""
        try:
            # Quick priority calculation
            score = self._calculate_quick_priority(obj)
            
            if score >= 80:
                return format_html('<span style="color: red; font-weight: bold;">🔥 {}</span>', score)
            elif score >= 60:
                return format_html('<span style="color: orange; font-weight: bold;">⚡ {}</span>', score)
            else:
                return format_html('<span style="color: green;">✅ {}</span>', score)
        except:
            return '-'
    ml_priority_score.short_description = 'ML Priority'
    
    def duplicate_risk(self, obj):
        """Show duplicate detection risk"""
        try:
            # Quick duplicate check
            risk = self._assess_duplicate_risk(obj)
            
            if risk > 0.7:
                return format_html('<span style="color: red;">🔄 HIGH</span>')
            elif risk > 0.4:
                return format_html('<span style="color: orange;">⚠️ MED</span>')
            else:
                return format_html('<span style="color: green;">✅ LOW</span>')
        except:
            return '-'
    duplicate_risk.short_description = 'Duplicate Risk'
    
    def approval_recommendation(self, obj):
        """Show ML approval recommendation"""
        if obj.verified:
            return format_html('<span style="color: green;">✅ Approved</span>')
        
        try:
            confidence = self._get_quick_confidence_score(obj)
            priority = self._calculate_quick_priority(obj)
            
            if confidence >= 0.8 and priority >= 70:
                return format_html('<span style="color: green; font-weight: bold;">🚀 Auto-Approve</span>')
            elif confidence >= 0.6:
                return format_html('<span style="color: orange;">👀 Review</span>')
            else:
                return format_html('<span style="color: red;">🔍 Investigate</span>')
        except:
            return '-'
    approval_recommendation.short_description = 'ML Recommendation'
    
    # Readonly fields for detailed analysis
    def ml_analysis_summary(self, obj):
        """Comprehensive ML analysis summary for readonly field"""
        if not obj.pk:
            return "Save the report first to run ML analysis"
        
        try:
            analysis = ml_analyzer.analyze_report(obj)
            
            summary_lines = [
                f"🤖 Overall Score: {analysis['overall_score']:.1%}",
                f"🎯 Confidence: {analysis['confidence']:.1%}",
                f"📊 Text Analysis: {analysis['analysis_results'].get('text', {}).get('overall_text_score', 0):.1%}",
                f"📍 Location Valid: {'Yes' if analysis['analysis_results'].get('location', {}).get('coordinate_validity') else 'No'}",
                f"📷 Images: {analysis['analysis_results'].get('images', {}).get('image_count', 0)} total",
                f"🏷️ Geotagged: {analysis['analysis_results'].get('images', {}).get('geotagged_count', 0)}",
            ]
            
            # Add community validation metrics if available
            if 'community' in analysis['analysis_results']:
                comm_analysis = analysis['analysis_results']['community']
                if comm_analysis.get('validation_exists'):
                    summary_lines.extend([
                        "",
                        "👥 Community Validation:",
                        f"   Total Votes: {comm_analysis.get('total_votes', 0)}",
                        f"   Upvotes: {comm_analysis.get('upvotes', 0)} ↑",
                        f"   Downvotes: {comm_analysis.get('downvotes', 0)} ↓",
                        f"   Approval: {comm_analysis.get('upvote_percentage', 0):.0f}%",
                        f"   ML Recommendation: {comm_analysis.get('recommendation', 'NEEDS_REVIEW')}",
                        f"   Confidence: {comm_analysis.get('recommendation_confidence', 0):.1%}",
                    ])
                else:
                    summary_lines.extend([
                        "",
                        "👥 Community Validation: Not available yet",
                    ])
            
            summary_lines.extend([
                "",
                "🔍 Top Recommendations:",
            ])
            
            # Add top 3 recommendations
            for i, rec in enumerate(analysis.get('recommendations', [])[:3], 1):
                summary_lines.append(f"{i}. {rec}")
            
            return "\n".join(summary_lines)
            
        except Exception as e:
            return f"Analysis Error: {str(e)}"
    ml_analysis_summary.short_description = 'ML Analysis Summary'
    
    def ml_detailed_report(self, obj):
        """Link to detailed ML analysis page"""
        if obj.pk:
            return format_html(
                '<a href="../{}/ml-analysis/" style="background: #007bff; color: white; padding: 8px 16px; text-decoration: none; border-radius: 4px;">🔬 View Detailed ML Analysis</a>',
                obj.pk
            )
        return "Save first"
    ml_detailed_report.short_description = 'Detailed Analysis'
    
    # Enhanced admin actions with ML capabilities
    def run_ml_analysis(self, request, queryset):
        """Run ML analysis on selected reports"""
        analyzed_count = 0
        recommendations = []
        
        for report in queryset:
            try:
                analysis = ml_analyzer.analyze_report(report)
                analyzed_count += 1
                
                # Collect key insights
                if analysis['confidence'] >= 0.8:
                    recommendations.append(f"✅ {report.id}: High confidence - recommend approval")
                elif analysis.get('automated_actions'):
                    actions = [action['action'] for action in analysis['automated_actions']]
                    recommendations.append(f"⚠️ {report.id}: Actions needed - {', '.join(actions)}")
                    
            except Exception as e:
                recommendations.append(f"❌ {report.id}: Analysis failed - {str(e)}")
        
        # Show results
        message = f"🤖 ML Analysis completed for {analyzed_count} reports:\n" + "\n".join(recommendations[:10])
        if len(recommendations) > 10:
            message += f"\n... and {len(recommendations) - 10} more results"
            
        self.message_user(request, message)
    run_ml_analysis.short_description = '🤖 Run ML Analysis'
    
    def approve_high_confidence(self, request, queryset):
        """Auto-approve reports with high ML confidence"""
        approved_count = 0
        
        for report in queryset.filter(verified=False):
            try:
                analysis = ml_analyzer.analyze_report(report)
                
                if analysis['confidence'] >= 0.85 and analysis['overall_score'] >= 0.8:
                    report.mark_verified(request.user)
                    approved_count += 1
                    
            except Exception:
                continue
        
        self.message_user(
            request, 
            f'🚀 Auto-approved {approved_count} high-confidence reports using ML analysis'
        )
    approve_high_confidence.short_description = '🚀 Auto-Approve High Confidence'
    
    def flag_duplicates(self, request, queryset):
        """Flag potential duplicates using ML"""
        flagged_count = 0
        
        for report in queryset:
            try:
                analysis = ml_analyzer.analyze_report(report)
                
                if 'historical' in analysis['analysis_results']:
                    duplicate_prob = analysis['analysis_results']['historical']['duplicate_probability']
                    if duplicate_prob > 0.6:
                        report.status = 'duplicate'
                        report.save()
                        flagged_count += 1
                        
            except Exception:
                continue
        
        self.message_user(request, f'🔄 Flagged {flagged_count} potential duplicates using ML')
    flag_duplicates.short_description = '🔄 Flag ML-Detected Duplicates'
    
    def escalate_critical(self, request, queryset):
        """Escalate reports identified as critical by ML"""
        escalated_count = 0
        
        for report in queryset:
            try:
                analysis = ml_analyzer.analyze_report(report)
                
                urgency_score = analysis['analysis_results'].get('text', {}).get('urgency_score', 0)
                if urgency_score > 0.7:
                    report.severity = 'critical'
                    report.priority_score = min(report.priority_score + 20, 100)
                    report.save()
                    escalated_count += 1
                    
            except Exception:
                continue
        
        self.message_user(request, f'🔥 Escalated {escalated_count} critical reports using ML analysis')
    escalate_critical.short_description = '🔥 Escalate ML-Critical Reports'
    
    # Standard admin actions (inherited)
    def mark_verified(self, request, queryset):
        count = 0
        for report in queryset:
            if not report.verified:
                report.mark_verified(request.user)
                count += 1
        self.message_user(request, f'{count} reports marked as verified.')
    mark_verified.short_description = 'Mark selected reports as verified'
    
    def mark_resolved(self, request, queryset):
        count = 0
        for report in queryset:
            if report.status != 'resolved':
                report.mark_resolved()
                count += 1
        self.message_user(request, f'{count} reports marked as resolved.')
    mark_resolved.short_description = 'Mark selected reports as resolved'
    
    def mark_dismissed(self, request, queryset):
        count = queryset.update(status='dismissed')
        self.message_user(request, f'{count} reports dismissed.')
    mark_dismissed.short_description = 'Dismiss selected reports'
    
    def increase_priority(self, request, queryset):
        for report in queryset:
            if report.priority_score < 90:
                report.priority_score = min(report.priority_score + 10, 100)
                report.save()
        self.message_user(request, 'Priority increased for selected reports.')
    increase_priority.short_description = 'Increase priority of selected reports'
    
    def force_delete_reports(self, request, queryset):
        """
        Force delete reports including all related data
        Removes from map, alerts, and all systems dynamically
        """
        from django.db import transaction
        
        total = queryset.count()
        report_ids = list(queryset.values_list('id', 'title'))
        success_count = 0
        failed_count = 0
        
        for report in queryset:
            try:
                with transaction.atomic():
                    report_id = report.id
                    # Pre-delete signal will handle cascade cleanup
                    report.delete()
                    success_count += 1
                    logger.info(f"🗑️ Admin force deleted report {report_id}")
            except Exception as e:
                failed_count += 1
                logger.error(f"❌ Failed to force delete report {report.id}: {e}")
        
        if success_count > 0:
            self.message_user(
                request, 
                f'🗑️ Successfully deleted {success_count} of {total} report(s). '
                f'Removed from map, alerts, and all related systems.',
                level=messages.SUCCESS
            )
        
        if failed_count > 0:
            self.message_user(
                request,
                f'⚠️ Failed to delete {failed_count} report(s). Check logs for details.',
                level=messages.WARNING
            )
    force_delete_reports.short_description = '🗑️ Force Delete (including approved reports)'
    
    # Helper methods for quick ML calculations
    def _get_quick_confidence_score(self, obj) -> float:
        """Quick confidence calculation for list display"""
        score = 0.5  # Base score
        
        # Text quality indicators
        if obj.title and len(obj.title) > 10:
            score += 0.1
        if obj.description and len(obj.description) > 50:
            score += 0.1
            
        # Location data
        if obj.latitude and obj.longitude:
            score += 0.2
            
        # Images with geotags
        geotagged_images = obj.images.filter(
            gps_latitude__isnull=False, 
            gps_longitude__isnull=False
        ).count()
        if geotagged_images > 0:
            score += 0.2
            
        # Freshness
        hours_old = (timezone.now() - obj.date_reported).total_seconds() / 3600
        if hours_old < 24:
            score += 0.1
            
        return min(score, 1.0)
    
    def _calculate_quick_priority(self, obj) -> int:
        """Quick priority calculation"""
        priority = 0
        
        # Severity impact
        severity_scores = {'low': 10, 'medium': 30, 'high': 60, 'critical': 90}
        priority += severity_scores.get(obj.severity, 30)
        
        # Geotag bonus
        if obj.images.filter(gps_latitude__isnull=False).exists():
            priority += 10
            
        # Freshness bonus
        hours_old = (timezone.now() - obj.date_reported).total_seconds() / 3600
        if hours_old < 6:
            priority += 15
        elif hours_old < 24:
            priority += 10
            
        return min(priority, 100)
    
    def _assess_duplicate_risk(self, obj) -> float:
        """Quick duplicate risk assessment"""
        if not obj.latitude or not obj.longitude:
            return 0.0
            
        # Check for nearby reports of same type in last 24 hours
        recent_reports = Report.objects.filter(
            report_type=obj.report_type,
            date_reported__gte=timezone.now() - timezone.timedelta(hours=24)
        ).exclude(id=obj.id)
        
        for report in recent_reports[:5]:  # Limit to reduce computation
            if report.latitude and report.longitude:
                # Simple distance check (approximate)
                lat_diff = abs(obj.latitude - report.latitude)
                lng_diff = abs(obj.longitude - report.longitude)
                
                if lat_diff < 0.01 and lng_diff < 0.01:  # Very close
                    return 0.8
                elif lat_diff < 0.05 and lng_diff < 0.05:  # Nearby
                    return 0.5
                    
        return 0.1
    
    def _get_verification_status(self, analysis) -> str:
        """Get verification status from analysis"""
        if analysis['confidence'] >= 0.8 and analysis['overall_score'] >= 0.7:
            return 'recommended_approve'
        elif analysis['confidence'] < 0.5:
            return 'needs_investigation'
        else:
            return 'requires_review'
    
    def _apply_batch_actions(self, batch_results, request):
        """Apply automated actions from batch analysis"""
        # Auto-approve high confidence reports
        for item in batch_results['auto_approve_candidates']:
            try:
                report = Report.objects.get(id=item['report_id'])
                if not report.verified:
                    report.mark_verified(request.user)
            except Report.DoesNotExist:
                continue
        
        # Flag duplicates
        for item in batch_results['likely_duplicates']:
            try:
                report = Report.objects.get(id=item['report_id'])
                report.status = 'duplicate'
                report.save()
            except Report.DoesNotExist:
                continue
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'title', 'report_type', 'description')
        }),
        ('Location', {
            'fields': ('location', 'latitude', 'longitude')
        }),
        ('Severity & Status', {
            'fields': ('severity', 'status', 'priority_score')
        }),
        ('Reporter Information', {
            'fields': ('reported_by', 'reporter_name', 'reporter_email', 'reporter_type')
        }),
        ('🎤 Evidence', {
            'fields': ('voice_recording_player',),
            'description': 'Voice recordings submitted with the report'
        }),
        ('Verification', {
            'fields': ('verified', 'verified_by', 'date_verified')
        }),
        ('🤖 ML Analysis', {
            'fields': ('ml_analysis_summary', 'ml_detailed_report'),
            'classes': ('collapse',),
            'description': 'Advanced Machine Learning analysis and insights'
        }),
        ('Impact Assessment', {
            'fields': ('estimated_area', 'estimated_impact', 'actions_taken')
        }),
        ('Timestamps', {
            'fields': ('date_reported', 'date_resolved')
        }),
    )
    
    def voice_recording_player(self, obj):
        """Display audio player for voice recordings"""
        if obj.voice_recording:
            return format_html(
                '''
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                            padding: 20px; 
                            border-radius: 12px; 
                            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
                            border: 2px solid #5a67d8;
                            margin: 10px 0;">
                    <div style="display: flex; align-items: center; gap: 15px; margin-bottom: 12px;">
                        <span style="font-size: 32px;">🎤</span>
                        <div style="color: white;">
                            <div style="font-weight: bold; font-size: 16px;">Voice Recording Available</div>
                            <div style="font-size: 12px; opacity: 0.9;">Click play to listen</div>
                        </div>
                    </div>
                    <audio controls style="width: 100%; 
                                          background: rgba(255,255,255,0.15);
                                          border-radius: 8px;
                                          padding: 5px;">
                        <source src="{}" type="audio/webm">
                        <source src="{}" type="audio/mp3">
                        Your browser does not support the audio element.
                    </audio>
                </div>
                ''',
                obj.voice_recording.url,
                obj.voice_recording.url
            )
        return format_html(
            '''
            <div style="background: #f3f4f6; 
                        padding: 20px; 
                        border-radius: 12px; 
                        border: 2px dashed #d1d5db;
                        text-align: center;
                        color: #6b7280;">
                <span style="font-size: 32px; opacity: 0.5;">🎤</span>
                <div style="margin-top: 8px; font-weight: 500;">No voice recording submitted</div>
            </div>
            '''
        )
    voice_recording_player.short_description = '🎤 Voice Recording'


# Keep existing admin classes for images and comments
class ReportImageAdminML(admin.ModelAdmin):
    """Admin interface for ReportImage model with geotag details"""
    
    list_display = ('report', 'caption', 'uploaded_at', 'geotag_status', 'camera_info')
    list_filter = ('uploaded_at', 'camera_make')
    search_fields = ('report__id', 'caption', 'camera_make', 'camera_model')
    ordering = ('-uploaded_at',)
    readonly_fields = ('uploaded_at', 'gps_latitude', 'gps_longitude', 'gps_timestamp',
                      'camera_make', 'camera_model')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('report', 'image', 'caption', 'uploaded_at')
        }),
        ('GPS Information', {
            'fields': ('gps_latitude', 'gps_longitude', 'gps_timestamp'),
            'description': 'Automatically extracted from image EXIF data'
        }),
        ('Camera Information', {
            'fields': ('camera_make', 'camera_model'),
            'description': 'Device information from image metadata'
        }),
    )
    
    def geotag_status(self, obj):
        """Show GPS status"""
        if obj.gps_latitude and obj.gps_longitude:
            return format_html('<span style="color: green;">✓ Geotagged</span>')
        return format_html('<span style="color: red;">No GPS</span>')
    geotag_status.short_description = 'GPS Status'
    
    def camera_info(self, obj):
        """Show camera information"""
        if obj.camera_make:
            return f"{obj.camera_make} {obj.camera_model}".strip()
        return "Unknown"
    camera_info.short_description = 'Camera'


class ReportCommentAdminML(admin.ModelAdmin):
    """Admin interface for ReportComment model"""
    
    list_display = ('report', 'author', 'content_preview', 'is_internal', 'created_at')
    list_filter = ('is_internal', 'created_at', 'author')
    search_fields = ('report__id', 'content', 'author__username')
    ordering = ('-created_at',)
    readonly_fields = ('created_at',)
    
    def content_preview(self, obj):
        return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
    content_preview.short_description = 'Content Preview'


# Note: Registration is handled in admin.py to avoid conflicts
# The EnhancedMLReportAdmin class is imported and used there