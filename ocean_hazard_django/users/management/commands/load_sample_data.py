from django.core.management.base import BaseCommand
from django.utils import timezone
from users.models import User
from sensors.models import Sensor, SensorReading
from reports.models import Report, ReportImage
from analytics.models import DashboardMetric, AlertSummary, WaterQualityTrend
import random
from datetime import datetime, timedelta


class Command(BaseCommand):
    help = 'Load sample data for Ocean Hazard Platform'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Loading sample data...'))
        
        # Create sample users
        self.create_users()
        
        # Create sample sensors
        self.create_sensors()
        
        # Create sample sensor readings
        self.create_sensor_readings()
        
        # Create sample reports
        self.create_reports()
        
        # Create sample analytics data
        self.create_analytics_data()
        
        self.stdout.write(self.style.SUCCESS('Sample data loaded successfully!'))
    
    def create_users(self):
        """Create sample users"""
        users_data = [
            {
                'username': 'rajesh_kumar',
                'email': 'rajesh.kumar@email.com',
                'first_name': 'Rajesh',
                'last_name': 'Kumar',
                'user_type': 'citizen',
                'location': 'Mumbai, Maharashtra',
                'verified': True,
                'status': 'active',
            },
            {
                'username': 'dr_priya_sharma',
                'email': 'priya.sharma@marine.org',
                'first_name': 'Dr. Priya',
                'last_name': 'Sharma',
                'user_type': 'researcher',
                'location': 'Chennai, Tamil Nadu',
                'verified': True,
                'status': 'active',
            },
            {
                'username': 'marine_official',
                'email': 'official@marine.gov.in',
                'first_name': 'Government',
                'last_name': 'Official',
                'user_type': 'official',
                'location': 'New Delhi',
                'verified': True,
                'status': 'active',
            }
        ]
        
        for user_data in users_data:
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults=user_data
            )
            if created:
                user.set_password('password123')
                user.save()
                self.stdout.write(f'Created user: {user.username}')
    
    def create_sensors(self):
        """Create sample sensors"""
        sensors_data = [
            {
                'id': 'SENSOR-001',
                'name': 'Mumbai Coast Monitor',
                'sensor_type': 'water_quality',
                'location': 'Mumbai Coast, Maharashtra',
                'latitude': 19.076,
                'longitude': 72.8777,
                'status': 'active',
                'battery_level': 87,
                'signal_strength': -65,
            },
            {
                'id': 'SENSOR-002',
                'name': 'Goa Beach Sensor',
                'sensor_type': 'pollution_detection',
                'location': 'Goa Beach, Goa',
                'latitude': 15.2993,
                'longitude': 74.124,
                'status': 'active',
                'battery_level': 92,
                'signal_strength': -58,
            },
            {
                'id': 'SENSOR-003',
                'name': 'Chennai Marina Tracker',
                'sensor_type': 'marine_life_monitor',
                'location': 'Chennai Marina, Tamil Nadu',
                'latitude': 13.0827,
                'longitude': 80.2707,
                'status': 'maintenance_required',
                'battery_level': 45,
                'signal_strength': -72,
            }
        ]
        
        for sensor_data in sensors_data:
            sensor, created = Sensor.objects.get_or_create(
                id=sensor_data['id'],
                defaults=sensor_data
            )
            if created:
                self.stdout.write(f'Created sensor: {sensor.name}')
    
    def create_sensor_readings(self):
        """Create sample sensor readings"""
        sensors = Sensor.objects.all()
        
        for sensor in sensors:
            # Create readings for the last 7 days
            for i in range(7):
                date = timezone.now() - timedelta(days=i)
                
                reading_data = {
                    'sensor': sensor,
                    'timestamp': date,
                    'temperature': round(random.uniform(25.0, 30.0), 1),
                    'ph': round(random.uniform(7.0, 8.5), 1),
                    'dissolved_oxygen': round(random.uniform(5.0, 8.0), 1),
                    'turbidity': round(random.uniform(10.0, 20.0), 1),
                    'salinity': round(random.uniform(30.0, 38.0), 1),
                }
                
                SensorReading.objects.create(**reading_data)
            
            # Update sensor's last reading
            sensor.last_reading = timezone.now()
            sensor.save()
            
            self.stdout.write(f'Created readings for sensor: {sensor.name}')
    
    def create_reports(self):
        """Create sample reports"""
        users = User.objects.filter(user_type__in=['citizen', 'researcher'])
        
        reports_data = [
            {
                'id': 'RPT-001',
                'report_type': 'oil_spill',
                'title': 'Large Oil Spill Near Mumbai Port',
                'description': 'Large oil spill observed near the shipping lane. Estimated area of 2 square kilometers.',
                'location': 'Mumbai Coast, Maharashtra',
                'latitude': 19.076,
                'longitude': 72.8777,
                'severity': 'critical',
                'status': 'under_review',
                'verified': False,
                'estimated_area': 2.0,
            },
            {
                'id': 'RPT-002',
                'report_type': 'plastic_debris',
                'title': 'Plastic Waste Accumulation',
                'description': 'Significant accumulation of plastic waste along 500m stretch of beach.',
                'location': 'Goa Beach, Goa',
                'latitude': 15.2993,
                'longitude': 74.124,
                'severity': 'medium',
                'status': 'verified',
                'verified': True,
                'estimated_area': 0.5,
            },
            {
                'id': 'RPT-003',
                'report_type': 'marine_life_distress',
                'title': 'Dead Fish Spotted',
                'description': 'Multiple dead fish found floating in the marina area.',
                'location': 'Chennai Marina, Tamil Nadu',
                'latitude': 13.0827,
                'longitude': 80.2707,
                'severity': 'high',
                'status': 'pending',
                'verified': False,
            }
        ]
        
        for report_data in reports_data:
            if users.exists():
                report_data['reported_by'] = random.choice(users)
                report_data['reporter_type'] = report_data['reported_by'].user_type
                report_data['reporter_name'] = report_data['reported_by'].full_name
                report_data['reporter_email'] = report_data['reported_by'].email
            
            report, created = Report.objects.get_or_create(
                id=report_data['id'],
                defaults=report_data
            )
            if created:
                # Update user's report count
                if report.reported_by:
                    report.reported_by.increment_reports_count()
                self.stdout.write(f'Created report: {report.title}')
    
    def create_analytics_data(self):
        """Create sample analytics data"""
        today = timezone.now().date()
        
        # Dashboard Metrics
        metrics_data = [
            {'metric_type': 'total_reports', 'value': 45, 'unit': 'count'},
            {'metric_type': 'active_sensors', 'value': 12, 'unit': 'count'},
            {'metric_type': 'critical_alerts', 'value': 3, 'unit': 'count'},
            {'metric_type': 'resolved_issues', 'value': 23, 'unit': 'count'},
        ]
        
        for metric_data in metrics_data:
            metric_data['date'] = today
            DashboardMetric.objects.get_or_create(
                metric_type=metric_data['metric_type'],
                date=metric_data['date'],
                defaults=metric_data
            )
        
        # Alert Summaries
        alert_data = [
            {
                'region': 'Mumbai Coast',
                'alert_level': 'critical',
                'hazard_count': 5,
                'critical_incidents': 2,
                'oil_spills': 1,
                'plastic_debris': 2,
                'chemical_pollution': 1,
                'marine_distress': 1,
            },
            {
                'region': 'Chennai Marina',
                'alert_level': 'medium',
                'hazard_count': 3,
                'critical_incidents': 0,
                'oil_spills': 0,
                'plastic_debris': 1,
                'chemical_pollution': 0,
                'marine_distress': 2,
            }
        ]
        
        for alert in alert_data:
            alert['date'] = today
            AlertSummary.objects.get_or_create(
                region=alert['region'],
                date=alert['date'],
                defaults=alert
            )
        
        # Water Quality Trends
        locations = ['Mumbai Coast', 'Goa Beach', 'Chennai Marina']
        for location in locations:
            for i in range(7):
                date = today - timedelta(days=i)
                trend_data = {
                    'location': location,
                    'date': date,
                    'avg_temperature': round(random.uniform(26.0, 29.0), 1),
                    'avg_ph': round(random.uniform(7.2, 8.2), 1),
                    'avg_dissolved_oxygen': round(random.uniform(5.5, 7.5), 1),
                    'avg_turbidity': round(random.uniform(12.0, 18.0), 1),
                    'avg_salinity': round(random.uniform(32.0, 36.0), 1),
                    'quality_index': round(random.uniform(60.0, 85.0), 1),
                    'quality_status': random.choice(['good', 'fair', 'excellent']),
                    'sample_count': random.randint(5, 15),
                }
                
                WaterQualityTrend.objects.get_or_create(
                    location=location,
                    date=date,
                    defaults=trend_data
                )
        
        self.stdout.write('Created analytics data')