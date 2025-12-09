"""
Management command to add test coastal reports for user 2300040361
Creates reports in Chennai, Bapatla, Mumbai coastal regions
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from reports.models import Report
from users.models import User
from datetime import timedelta
import random

class Command(BaseCommand):
    help = 'Add test coastal reports for user 2300040361 in Chennai, Bapatla, Mumbai'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🌊 Creating coastal test reports...'))
        
        # Get or create user
        try:
            user = User.objects.get(username='2300040361')
            self.stdout.write(f'✅ Found user: {user.username}')
        except User.DoesNotExist:
            self.stdout.write(self.style.WARNING('⚠️ User 2300040361 not found. Creating user...'))
            user = User.objects.create_user(
                username='2300040361',
                password='coastal2024',
                first_name='Coastal',
                last_name='Reporter',
                user_type='citizen',
                phone_number='2300040361',
                location='Coastal Region, India'
            )
            self.stdout.write(self.style.SUCCESS(f'✅ Created user: {user.username}'))
        
        # Coastal locations in India
        locations = [
            # Chennai coastal areas
            {
                'name': 'Marina Beach, Chennai',
                'lat': 13.0499,
                'lng': 80.2824,
                'state': 'Tamil Nadu'
            },
            {
                'name': 'Besant Nagar Beach, Chennai',
                'lat': 13.0067,
                'lng': 80.2669,
                'state': 'Tamil Nadu'
            },
            {
                'name': 'Kovalam Beach, Chennai',
                'lat': 12.7927,
                'lng': 80.2511,
                'state': 'Tamil Nadu'
            },
            # Bapatla coastal areas (Andhra Pradesh)
            {
                'name': 'Bapatla Beach, Andhra Pradesh',
                'lat': 15.9041,
                'lng': 80.4676,
                'state': 'Andhra Pradesh'
            },
            {
                'name': 'Suryalanka Beach, Bapatla',
                'lat': 15.8667,
                'lng': 80.5333,
                'state': 'Andhra Pradesh'
            },
            # Mumbai coastal areas
            {
                'name': 'Juhu Beach, Mumbai',
                'lat': 19.0990,
                'lng': 72.8263,
                'state': 'Maharashtra'
            },
            {
                'name': 'Marine Drive, Mumbai',
                'lat': 18.9432,
                'lng': 72.8234,
                'state': 'Maharashtra'
            },
            {
                'name': 'Versova Beach, Mumbai',
                'lat': 19.1296,
                'lng': 72.8115,
                'state': 'Maharashtra'
            },
            {
                'name': 'Worli Sea Face, Mumbai',
                'lat': 19.0176,
                'lng': 72.8125,
                'state': 'Maharashtra'
            },
        ]
        
        # Report types for coastal hazards
        hazard_types = [
            {
                'type': 'plastic_debris',
                'title': 'Plastic Debris on Beach',
                'description': 'Large amount of plastic waste washed up on shore. Bottles, bags, and fishing nets visible.',
                'severity': 'medium'
            },
            {
                'type': 'coastal_erosion',
                'title': 'Coastal Erosion Observed',
                'description': 'Significant erosion of coastline noticed. Beach area reduced by several meters.',
                'severity': 'high'
            },
            {
                'type': 'oil_spill',
                'title': 'Oil Patches in Water',
                'description': 'Dark patches visible on water surface near coast. Possible oil contamination.',
                'severity': 'high'
            },
            {
                'type': 'algae_bloom',
                'title': 'Algae Bloom in Coastal Waters',
                'description': 'Unusual green discoloration in water. Possible algal bloom affecting marine life.',
                'severity': 'medium'
            },
            {
                'type': 'marine_life_distress',
                'title': 'Dead Fish Found on Shore',
                'description': 'Multiple dead fish washed ashore. Concerning sign of water quality issues.',
                'severity': 'high'
            },
            {
                'type': 'water_contamination',
                'title': 'Contaminated Water Near Coast',
                'description': 'Water appears polluted with unusual color and odor. Likely sewage contamination.',
                'severity': 'critical'
            },
            {
                'type': 'illegal_fishing',
                'title': 'Illegal Fishing Activity',
                'description': 'Fishing boats using banned nets observed in protected zone.',
                'severity': 'medium'
            },
        ]
        
        created_reports = []
        report_counter = 1
        
        # Create reports for each location
        for location in locations:
            # Create 1-2 reports per location
            num_reports = random.randint(1, 2)
            
            for i in range(num_reports):
                hazard = random.choice(hazard_types)
                
                # Generate unique report ID
                report_id = f"RPT-COASTAL{report_counter:04d}"
                
                # Random date within last 30 days
                days_ago = random.randint(0, 30)
                report_date = timezone.now() - timedelta(days=days_ago)
                
                # Create report
                report = Report.objects.create(
                    id=report_id,
                    report_type=hazard['type'],
                    title=f"{hazard['title']} - {location['name']}",
                    description=f"{hazard['description']} Location: {location['name']}, {location['state']}. Reported by coastal monitoring team.",
                    location=location['name'],
                    latitude=location['lat'] + random.uniform(-0.01, 0.01),  # Small variation
                    longitude=location['lng'] + random.uniform(-0.01, 0.01),
                    severity=hazard['severity'],
                    status='pending',
                    reported_by=user,
                    reporter_name=f"{user.first_name} {user.last_name}",
                    reporter_email=f"{user.username}@coastalwatch.in",
                    reporter_type='citizen',
                    date_reported=report_date,
                    verified=random.choice([True, False])  # Some verified, some pending
                )
                
                created_reports.append(report)
                report_counter += 1
                
                self.stdout.write(
                    f'  ✅ Created: {report.id} - {report.title} '
                    f'(Severity: {report.severity}, Status: {"✓ Verified" if report.verified else "⏳ Pending"})'
                )
        
        # Summary
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('📊 REPORT CREATION SUMMARY'))
        self.stdout.write('='*60)
        self.stdout.write(f'Total reports created: {len(created_reports)}')
        self.stdout.write(f'User: {user.username} ({user.first_name} {user.last_name})')
        self.stdout.write('\nBy Location:')
        for location in locations:
            count = sum(1 for r in created_reports if location['name'] in r.location)
            self.stdout.write(f'  • {location["name"]}: {count} reports')
        
        self.stdout.write('\nBy Severity:')
        for severity in ['low', 'medium', 'high', 'critical']:
            count = sum(1 for r in created_reports if r.severity == severity)
            if count > 0:
                self.stdout.write(f'  • {severity.upper()}: {count} reports')
        
        verified_count = sum(1 for r in created_reports if r.verified)
        self.stdout.write(f'\nVerified: {verified_count} | Pending: {len(created_reports) - verified_count}')
        
        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('✅ Coastal test reports created successfully!'))
        self.stdout.write('\n💡 Run the server and check:')
        self.stdout.write('   - Reports section: http://127.0.0.1:8000/admin/')
        self.stdout.write('   - Hazard map: http://127.0.0.1:8000/hazard-map/')
