import asyncio
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from chatbot.models import BotConfiguration


class Command(BaseCommand):
    help = 'Setup initial bot configuration'
    
    def add_arguments(self, parser):
        parser.add_argument('bot_token', type=str, help='Telegram Bot Token')
        parser.add_argument('bot_username', type=str, help='Bot Username (without @)')
        parser.add_argument(
            '--admin-chat-id',
            type=int,
            help='Admin chat ID for notifications'
        )
        parser.add_argument(
            '--daily-limit',
            type=int,
            default=10,
            help='Daily submission limit per user (default: 10)'
        )
        parser.add_argument(
            '--max-size',
            type=int,
            default=10,
            help='Maximum image size in MB (default: 10)'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Setting up bot configuration...'))
        
        try:
            # Deactivate existing configurations
            BotConfiguration.objects.filter(is_active=True).update(is_active=False)
            
            # Create new configuration
            config = BotConfiguration.objects.create(
                bot_token=options['bot_token'],
                bot_username=options['bot_username'],
                admin_notification_chat_id=options.get('admin_chat_id'),
                daily_submission_limit=options['daily_limit'],
                max_image_size_mb=options['max_size'],
                is_active=True
            )
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Bot configuration created successfully!\n'
                    f'Bot Username: @{config.bot_username}\n'
                    f'Daily Limit: {config.daily_submission_limit}\n'
                    f'Max Image Size: {config.max_image_size_mb}MB\n'
                    f'Registration Open: {config.registration_open}\n'
                    f'Auto Approval: {config.auto_approval}'
                )
            )
            
            self.stdout.write(
                self.style.WARNING(
                    'Important: Keep your bot token secure and never share it publicly!'
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error setting up bot configuration: {e}')
            )