"""
Admin interface for Community Validation System
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models_community_validation import CommunityValidation, CommunityVote
from ocean_hazard_platform.admin import admin_site


@admin.register(CommunityValidation, site=admin_site)
class CommunityValidationAdmin(admin.ModelAdmin):
    list_display = [
        'report_link', 
        'validation_status_badge',
        'votes_display',
        'confidence_badge',
        'time_remaining_display',
        'admin_decision_badge',
        'created_at'
    ]
    list_filter = [
        'is_validation_active',
        'admin_reviewed',
        'admin_decision',
        'validation_duration_hours',
    ]
    search_fields = [
        'report__id',
        'report__title',
        'report__location',
    ]
    readonly_fields = [
        'report',
        'validation_start_time',
        'validation_end_time_display',
        'time_remaining_display',
        'upvotes_count',
        'downvotes_count',
        'total_votes',
        'confidence_score',
        'votes_chart',
        'recent_votes_list',
    ]
    
    fieldsets = (
        ('Report Information', {
            'fields': ('report', 'validation_start_time', 'validation_end_time_display', 'time_remaining_display')
        }),
        ('Validation Settings', {
            'fields': ('validation_duration_hours', 'validation_radius_km', 'is_validation_active', 'validation_closed_at')
        }),
        ('Voting Results', {
            'fields': ('upvotes_count', 'downvotes_count', 'total_votes', 'confidence_score', 'votes_chart', 'recent_votes_list')
        }),
        ('Admin Decision', {
            'fields': ('admin_reviewed', 'admin_decision', 'admin_notes'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['close_validation', 'approve_reports', 'reject_reports', 'mark_needs_investigation']
    
    def report_link(self, obj):
        url = reverse('admin:reports_report_change', args=[obj.report.id])
        return format_html('<a href="{}">{}</a>', url, obj.report.id)
    report_link.short_description = 'Report'
    
    def validation_status_badge(self, obj):
        if not obj.is_validation_active:
            return format_html('<span style="background:#6c757d;color:white;padding:3px 8px;border-radius:3px;">Closed</span>')
        elif obj.is_expired:
            return format_html('<span style="background:#ffc107;color:black;padding:3px 8px;border-radius:3px;">⏱️ Expired</span>')
        else:
            return format_html('<span style="background:#28a745;color:white;padding:3px 8px;border-radius:3px;">✓ Active</span>')
    validation_status_badge.short_description = 'Status'
    
    def votes_display(self, obj):
        return format_html(
            '<span style="color:#28a745;font-weight:bold;">👍 {}</span> / '
            '<span style="color:#dc3545;font-weight:bold;">👎 {}</span>',
            obj.upvotes_count,
            obj.downvotes_count
        )
    votes_display.short_description = 'Votes (Up/Down)'
    
    def confidence_badge(self, obj):
        score = obj.confidence_score
        if score >= 75:
            color = '#28a745'
            label = 'High'
        elif score >= 50:
            color = '#ffc107'
            label = 'Medium'
        else:
            color = '#dc3545'
            label = 'Low'
        
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;border-radius:3px;font-weight:bold;">{}% {}</span>',
            color, f'{score:.1f}', label
        )
    confidence_badge.short_description = 'Confidence'
    
    def time_remaining_display(self, obj):
        if not obj.is_validation_active:
            return format_html('<span style="color:#6c757d;">Closed</span>')
        
        remaining = obj.time_remaining
        if remaining.total_seconds() <= 0:
            return format_html('<span style="color:#dc3545;font-weight:bold;">Expired</span>')
        
        hours = int(remaining.total_seconds() // 3600)
        minutes = int((remaining.total_seconds() % 3600) // 60)
        
        return format_html(
            '<span style="color:#007bff;font-weight:bold;">{}h {}m</span>',
            hours, minutes
        )
    time_remaining_display.short_description = 'Time Remaining'
    
    def validation_end_time_display(self, obj):
        return obj.validation_end_time.strftime('%Y-%m-%d %H:%M:%S')
    validation_end_time_display.short_description = 'Validation Ends At'
    
    def admin_decision_badge(self, obj):
        if not obj.admin_reviewed:
            return format_html('<span style="background:#6c757d;color:white;padding:3px 8px;border-radius:3px;">Pending</span>')
        
        badges = {
            'approved': ('<span style="background:#28a745;color:white;padding:3px 8px;border-radius:3px;">✓ Approved</span>'),
            'rejected': ('<span style="background:#dc3545;color:white;padding:3px 8px;border-radius:3px;">✗ Rejected</span>'),
            'needs_investigation': ('<span style="background:#ffc107;color:black;padding:3px 8px;border-radius:3px;">🔍 Investigation</span>'),
        }
        
        return format_html(badges.get(obj.admin_decision, obj.admin_decision))
    admin_decision_badge.short_description = 'Admin Decision'
    
    def votes_chart(self, obj):
        """Visual representation of votes"""
        total = obj.total_votes or 1
        upvote_percent = (obj.upvotes_count / total) * 100
        downvote_percent = (obj.downvotes_count / total) * 100
        
        return format_html(
            '<div style="background:#f0f0f0;border-radius:5px;overflow:hidden;height:30px;display:flex;">'
            '<div style="background:#28a745;width:{}%;display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;">{}</div>'
            '<div style="background:#dc3545;width:{}%;display:flex;align-items:center;justify-content:center;color:white;font-weight:bold;">{}</div>'
            '</div>'
            '<div style="margin-top:5px;font-size:11px;color:#666;">Total votes: {}</div>',
            upvote_percent, obj.upvotes_count,
            downvote_percent, obj.downvotes_count,
            total
        )
    votes_chart.short_description = 'Vote Distribution'
    
    def recent_votes_list(self, obj):
        """Show recent votes"""
        votes = obj.votes.select_related('user').order_by('-voted_at')[:10]
        
        if not votes:
            return format_html('<p style="color:#999;">No votes yet</p>')
        
        html = '<table style="width:100%;border-collapse:collapse;font-size:12px;">'
        html += '<tr style="background:#f0f0f0;"><th>User</th><th>Vote</th><th>Distance</th><th>Time</th><th>Comment</th></tr>'
        
        for vote in votes:
            vote_icon = '👍' if vote.vote_type == 'upvote' else '👎'
            vote_color = '#28a745' if vote.vote_type == 'upvote' else '#dc3545'
            
            html += f'''
            <tr style="border-bottom:1px solid #ddd;">
                <td style="padding:5px;">{vote.user.username}</td>
                <td style="padding:5px;color:{vote_color};font-weight:bold;">{vote_icon}</td>
                <td style="padding:5px;">{vote.distance_from_report_km:.2f} km</td>
                <td style="padding:5px;color:#666;">{vote.voted_at.strftime("%H:%M:%S")}</td>
                <td style="padding:5px;">{vote.comment[:50] if vote.comment else "-"}</td>
            </tr>
            '''
        
        html += '</table>'
        return format_html(html)
    recent_votes_list.short_description = 'Recent Votes'
    
    def close_validation(self, request, queryset):
        """Close selected validations"""
        count = 0
        for validation in queryset:
            if validation.is_validation_active:
                validation.close_validation()
                count += 1
        
        self.message_user(request, f'Closed {count} validation(s).')
    close_validation.short_description = '🔒 Close validation window'
    
    def approve_reports(self, request, queryset):
        """Approve reports based on community votes"""
        for validation in queryset:
            validation.admin_reviewed = True
            validation.admin_decision = 'approved'
            validation.save()
            
            # Update report status
            validation.report.status = 'verified'
            validation.report.verified = True
            validation.report.save()
        
        self.message_user(request, f'Approved {queryset.count()} report(s).')
    approve_reports.short_description = '✓ Approve reports'
    
    def reject_reports(self, request, queryset):
        """Reject reports based on community votes"""
        for validation in queryset:
            validation.admin_reviewed = True
            validation.admin_decision = 'rejected'
            validation.save()
            
            # Update report status
            validation.report.status = 'dismissed'
            validation.report.save()
        
        self.message_user(request, f'Rejected {queryset.count()} report(s).')
    reject_reports.short_description = '✗ Reject reports'
    
    def mark_needs_investigation(self, request, queryset):
        """Mark reports as needing investigation"""
        queryset.update(
            admin_reviewed=True,
            admin_decision='needs_investigation'
        )
        
        self.message_user(request, f'Marked {queryset.count()} report(s) for investigation.')
    mark_needs_investigation.short_description = '🔍 Mark needs investigation'


@admin.register(CommunityVote, site=admin_site)
class CommunityVoteAdmin(admin.ModelAdmin):
    list_display = [
        'vote_icon',
        'user',
        'report_link',
        'distance_badge',
        'voted_at',
        'comment_preview'
    ]
    list_filter = [
        'vote_type',
        'voted_at',
    ]
    search_fields = [
        'user__username',
        'validation__report__id',
        'comment',
    ]
    readonly_fields = [
        'validation',
        'user',
        'vote_type',
        'user_latitude',
        'user_longitude',
        'distance_from_report_km',
        'voted_at',
        'ip_address',
    ]
    
    def vote_icon(self, obj):
        if obj.vote_type == 'upvote':
            return format_html('<span style="font-size:20px;color:#28a745;">👍</span>')
        else:
            return format_html('<span style="font-size:20px;color:#dc3545;">👎</span>')
    vote_icon.short_description = 'Vote'
    
    def report_link(self, obj):
        url = reverse('admin:reports_report_change', args=[obj.validation.report.id])
        return format_html('<a href="{}">{}</a>', url, obj.validation.report.id)
    report_link.short_description = 'Report'
    
    def distance_badge(self, obj):
        return format_html(
            '<span style="background:#007bff;color:white;padding:3px 8px;border-radius:3px;">{} km</span>',
            f'{obj.distance_from_report_km:.2f}'
        )
    distance_badge.short_description = 'Distance'
    
    def comment_preview(self, obj):
        if obj.comment:
            preview = obj.comment[:100] + ('...' if len(obj.comment) > 100 else '')
            return format_html('<span style="color:#666;">{}</span>', preview)
        return format_html('<span style="color:#ccc;">No comment</span>')
    comment_preview.short_description = 'Comment'
