import asyncio
import logging
from django.core.management.base import BaseCommand
from chatbot.bot import ocean_bot

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Run the Ocean Hazard Telegram Bot'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--reload-config',
            action='store_true',
            help='Reload bot configuration from database'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting Ocean Hazard Telegram Bot...'))
        
        try:
            if options['reload_config']:
                self.stdout.write('Reloading bot configuration...')
                ocean_bot.load_config()
            
            # Run the bot
            asyncio.run(ocean_bot.run_bot())
            
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING('Bot stopped by user'))
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error running bot: {e}')
            )
            logger.error(f"Bot execution error: {e}")
        finally:
            self.stdout.write(self.style.SUCCESS('Bot shutdown complete'))