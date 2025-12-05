from django.core.management.base import BaseCommand
from django.utils import timezone
from chatbot.models import TelegramUser, ImageSubmission
from django.contrib.auth.models import User
import random


class Command(BaseCommand):
    help = 'Create sample Telegram users and submissions for testing'
    
    def handle(self, *args, **options):
        self.stdout.write('Creating sample Telegram data...')
        
        # Sample user data
        sample_users = [
            {
                'telegram_id': 123456789,
                'telegram_username': 'coastal_monitor1',
                'first_name': 'Rajesh',
                'last_name': 'Kumar',
                'organization': 'Indian Coast Guard',
                'designation': 'Officer',
                'location': 'Mumbai, Maharashtra',
                'status': 'pending'
            },
            {
                'telegram_id': 234567890,
                'telegram_username': 'marine_observer',
                'first_name': 'Priya',
                'last_name': 'Sharma',
                'organization': 'Marine Research Institute',
                'designation': 'Research Associate',
                'location': 'Chennai, Tamil Nadu',
                'status': 'pending'
            },
            {
                'telegram_id': 345678901,
                'telegram_username': 'fisherman_joe',
                'first_name': 'Joseph',
                'last_name': 'D\'Souza',
                'organization': 'Fishermen Association',
                'designation': 'Local Fisherman',
                'location': 'Goa',
                'status': 'approved'
            },
            {
                'telegram_id': 456789012,
                'telegram_username': 'coastal_researcher',
                'first_name': 'Anita',
                'last_name': 'Nair',
                'organization': 'INCOIS',
                'designation': 'Senior Scientist',
                'location': 'Hyderabad, Telangana',
                'status': 'approved'
            },
            {
                'telegram_id': 567890123,
                'telegram_username': 'beach_patrol',
                'first_name': 'Suresh',
                'last_name': 'Patel',
                'organization': 'Gujarat Maritime Board',
                'designation': 'Beach Patrol Officer',
                'location': 'Surat, Gujarat',
                'status': 'pending'
            }
        ]
        
        created_users = []
        
        for user_data in sample_users:
            telegram_user, created = TelegramUser.objects.get_or_create(
                telegram_id=user_data['telegram_id'],
                defaults={
                    'telegram_username': user_data['telegram_username'],
                    'first_name': user_data['first_name'],
                    'last_name': user_data['last_name'],
                    'organization': user_data['organization'],
                    'designation': user_data['designation'],
                    'location': user_data['location'],
                    'registration_status': user_data['status']
                }
            )
            
            if created:
                created_users.append(telegram_user)
                self.stdout.write(f'Created user: {telegram_user.get_full_name()}')
            else:
                self.stdout.write(f'User already exists: {telegram_user.get_full_name()}')
        
        # Create sample image submissions for approved users
        approved_users = TelegramUser.objects.filter(registration_status='approved')
        
        sample_submissions = [
            {
                'user_prompt': 'Coastal erosion observed near the beach. Sand dunes are being washed away rapidly.',
                'hazard_type': 'erosion',
                'severity_level': 'medium',
                'latitude': 19.0760,
                'longitude': 72.8777  # Mumbai coordinates
            },
            {
                'user_prompt': 'Oil spill spotted near the fishing harbor. Multiple fishing boats affected.',
                'hazard_type': 'oil_spill',
                'severity_level': 'high',
                'latitude': 15.2993,
                'longitude': 74.1240  # Goa coordinates
            },
            {
                'user_prompt': 'Algae bloom in coastal waters. Water appears greenish and fish are dying.',
                'hazard_type': 'algae_bloom',
                'severity_level': 'medium',
                'latitude': 13.0827,
                'longitude': 80.2707  # Chennai coordinates
            },
            {
                'user_prompt': 'High waves and strong currents observed. Potential tsunami threat.',
                'hazard_type': 'tsunami',
                'severity_level': 'critical',
                'latitude': 11.9416,
                'longitude': 79.8083  # Pondicherry coordinates
            }
        ]
        
        for i, submission_data in enumerate(sample_submissions):
            if approved_users.exists():
                user = approved_users[i % approved_users.count()]
                
                submission, created = ImageSubmission.objects.get_or_create(
                    telegram_user=user,
                    user_prompt=submission_data['user_prompt'],
                    defaults={
                        'hazard_type': submission_data['hazard_type'],
                        'severity_level': submission_data['severity_level'],
                        'latitude': submission_data['latitude'],
                        'longitude': submission_data['longitude'],
                        'processing_status': 'received',
                        'telegram_message_id': 1000 + i
                    }
                )
                
                if created:
                    # Update user's submission count
                    user.total_images_submitted += 1
                    user.last_activity = timezone.now()
                    user.save()
                    
                    self.stdout.write(f'Created submission: {submission.submission_id}')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Sample data created successfully!\n'
                f'- Created {len(created_users)} new users\n'
                f'- Total pending users: {TelegramUser.objects.filter(registration_status="pending").count()}\n'
                f'- Total approved users: {TelegramUser.objects.filter(registration_status="approved").count()}\n'
                f'- Total submissions: {ImageSubmission.objects.count()}'
            )
        )