"""
Create verified hazard reports with coordinates for map testing
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from reports.models import Report
from decimal import Decimal
from datetime import datetime, timedelta

User = get_user_model()

class Command(BaseCommand):
    help = 'Create verified hazard reports with coordinates for map display'

    def handle(self, *args, **kwargs):
        # Get or create a user
        user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@sagarsetu.gov.in',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            user.set_password('admin')
            user.save()
            self.stdout.write(self.style.SUCCESS(f'Created admin user'))

        # Sample verified reports with coordinates
        verified_reports = [
            {
                'title': 'Severe Cyclone Warning - Mumbai Coast',
                'description': 'Strong cyclonic winds observed near Mumbai coastline. Wind speed approximately 80-90 km/h. Citizens advised to stay indoors.',
                'location': 'Mumbai, Maharashtra',
                'latitude': Decimal('19.0760'),
                'longitude': Decimal('72.8777'),
                'report_type': 'cyclone',
                'severity': 'critical',
            },
            {
                'title': 'Coastal Erosion Detected - Chennai Marina',
                'description': 'Significant coastal erosion observed at Marina Beach. Approximately 2-3 meters of beach lost in past week.',
                'location': 'Chennai, Tamil Nadu',
                'latitude': Decimal('13.0499'),
                'longitude': Decimal('80.2824'),
                'report_type': 'erosion',
                'severity': 'high',
            },
            {
                'title': 'Tsunami Alert - Andaman Islands',
                'description': 'Underwater seismic activity detected. Tsunami warning issued for Andaman and Nicobar Islands.',
                'location': 'Port Blair, Andaman',
                'latitude': Decimal('11.6234'),
                'longitude': Decimal('92.7265'),
                'report_type': 'tsunami',
                'severity': 'critical',
            },
            {
                'title': 'Storm Surge - Visakhapatnam',
                'description': 'High storm surge expected due to low pressure system. Coastal areas may experience flooding.',
                'location': 'Visakhapatnam, Andhra Pradesh',
                'latitude': Decimal('17.6868'),
                'longitude': Decimal('83.2185'),
                'report_type': 'storm',
                'severity': 'high',
            },
            {
                'title': 'Water Pollution Alert - Goa Beaches',
                'description': 'Oil spill detected near Goa coastline. Swimming and fishing activities suspended.',
                'location': 'Goa',
                'latitude': Decimal('15.2993'),
                'longitude': Decimal('74.1240'),
                'report_type': 'pollution',
                'severity': 'medium',
            },
            {
                'title': 'Cyclone Monitoring - Kochi Coast',
                'description': 'Developing cyclonic system being monitored off Kerala coast. May intensify in next 24 hours.',
                'location': 'Kochi, Kerala',
                'latitude': Decimal('9.9312'),
                'longitude': Decimal('76.2673'),
                'report_type': 'cyclone',
                'severity': 'medium',
            },
            {
                'title': 'High Tide Warning - Kolkata',
                'description': 'Unusually high tides expected in Hooghly River estuary. Low-lying areas may flood.',
                'location': 'Kolkata, West Bengal',
                'latitude': Decimal('22.5726'),
                'longitude': Decimal('88.3639'),
                'report_type': 'storm',
                'severity': 'high',
            },
            {
                'title': 'Coastal Erosion - Mangalore',
                'description': 'Beach erosion accelerating due to monsoon waves. Several coconut trees lost.',
                'location': 'Mangalore, Karnataka',
                'latitude': Decimal('12.9141'),
                'longitude': Decimal('74.8560'),
                'report_type': 'erosion',
                'severity': 'medium',
            },
        ]

        created_count = 0
        for report_data in verified_reports:
            # Check if similar report exists
            existing = Report.objects.filter(
                location=report_data['location'],
                report_type=report_data['report_type']
            ).first()

            if not existing:
                report = Report.objects.create(
                    **report_data,
                    reported_by=user,
                    verified=True,
                    status='verified',
                    date_reported=datetime.now() - timedelta(hours=created_count),
                    reporter_type='official'
                )
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Created: {report.title} at {report.location}'
                    )
                )
            else:
                # Update existing to be verified
                existing.verified = True
                existing.status = 'verified'
                existing.save()
                self.stdout.write(
                    self.style.WARNING(
                        f'⚠ Updated existing: {existing.title}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'\n✅ Done! Created/Updated {created_count} verified reports with coordinates'
            )
        )
        
        # Show summary
        total_verified = Report.objects.filter(verified=True, status='verified').count()
        with_coords = Report.objects.filter(
            verified=True, 
            status='verified',
            latitude__isnull=False,
            longitude__isnull=False
        ).count()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n📊 Summary:'
                f'\n   Total verified reports: {total_verified}'
                f'\n   Reports with coordinates: {with_coords}'
            )
        )
