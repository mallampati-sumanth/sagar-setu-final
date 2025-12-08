"""
Management command to send WhatsApp alerts for ocean hazards
Usage: python manage.py send_whatsapp_alerts --report-id <id>
       python manage.py send_whatsapp_alerts --hazard-type oil_spill --location Mumbai
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from reports.models import Report
from messaging.whatsapp_alerts import send_hazard_alert_via_whatsapp


class Command(BaseCommand):
    help = 'Send WhatsApp alerts for ocean hazards to nearby users'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--report-id',
            type=str,
            help='Send alerts for a specific report ID'
        )
        parser.add_argument(
            '--hazard-type',
            type=str,
            help='Send alerts for specific hazard type'
        )
        parser.add_argument(
            '--location',
            type=str,
            help='Send alerts for specific location'
        )
        parser.add_argument(
            '--severity',
            type=str,
            choices=['low', 'medium', 'high', 'critical'],
            help='Filter by severity'
        )
        parser.add_argument(
            '--recent-hours',
            type=int,
            default=24,
            help='Send alerts for reports from last N hours (default: 24)'
        )
    
    def handle(self, *args, **options):
        """Handle the command"""
        
        # Get reports based on filters
        if options['report_id']:
            # Specific report
            try:
                reports = Report.objects.filter(id=options['report_id'], verified=True)
                if not reports.exists():
                    self.stdout.write(
                        self.style.ERROR(f'Report {options["report_id"]} not found or not verified')
                    )
                    return
            except Report.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Report {options["report_id"]} not found'))
                return
        else:
            # Filter by hazard type, location, etc.
            reports = Report.objects.filter(verified=True)
            
            if options['hazard_type']:
                reports = reports.filter(report_type=options['hazard_type'])
            
            if options['location']:
                reports = reports.filter(location__icontains=options['location'])
            
            if options['severity']:
                reports = reports.filter(severity=options['severity'])
            
            # Recent reports
            if options['recent_hours']:
                from datetime import timedelta
                cutoff_time = timezone.now() - timedelta(hours=options['recent_hours'])
                reports = reports.filter(date_reported__gte=cutoff_time)
        
        if not reports.exists():
            self.stdout.write(self.style.WARNING('No reports found matching criteria'))
            return
        
        self.stdout.write(
            self.style.SUCCESS(f'📢 Found {reports.count()} report(s) to send alerts for')
        )
        
        # Send alerts for each report
        total_sent = 0
        total_failed = 0
        
        for report in reports:
            self.stdout.write(
                f'\n📨 Sending alerts for {report.report_type.upper()} at {report.location}...'
            )
            
            try:
                result = send_hazard_alert_via_whatsapp(report)
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✅ Alerts sent: {result["sent"]}, Skipped: {result["failed"]}'
                    )
                )
                
                total_sent += result['sent']
                total_failed += result['failed']
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'❌ Error sending alerts: {e}')
                )
                total_failed += 1
        
        # Summary
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS(f'📊 ALERT SUMMARY'))
        self.stdout.write(f'   Total alerts sent: {total_sent}')
        self.stdout.write(f'   Total skipped: {total_failed}')
        self.stdout.write('='*60)
