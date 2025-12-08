from django.core.management.base import BaseCommand
from social_media.twitter_scraper import TwitterScraper


class Command(BaseCommand):
    help = 'Generate sample social media posts for demo purposes'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=50,
            help='Number of sample posts to generate (default: 50)'
        )

    def handle(self, *args, **options):
        count = options['count']
        
        self.stdout.write(self.style.WARNING(f'Generating {count} sample social media posts...'))
        
        try:
            scraper = TwitterScraper()
            posts = scraper._generate_sample_data(count=count)
            
            self.stdout.write(self.style.SUCCESS(f'\n✅ Successfully generated {len(posts)} sample posts!'))
            self.stdout.write(self.style.SUCCESS(f'\n📊 Summary:'))
            
            # Count by platform
            from collections import Counter
            from social_media.models import SocialMediaPost
            
            platform_counts = Counter(post.platform for post in posts)
            for platform, count in platform_counts.items():
                self.stdout.write(f'  - {platform}: {count} posts')
            
            # Count by sentiment
            sentiment_counts = Counter(post.sentiment for post in posts)
            self.stdout.write(f'\n😊 Sentiment Distribution:')
            for sentiment, count in sentiment_counts.items():
                self.stdout.write(f'  - {sentiment}: {count} posts')
            
            # Count urgent posts
            urgent_count = SocialMediaPost.objects.filter(is_urgent=True).count()
            self.stdout.write(f'\n🚨 Urgent Posts: {urgent_count}')
            
            # Count fake news
            fake_news_count = SocialMediaPost.objects.filter(is_fake_news=True).count()
            self.stdout.write(f'⚠️  Fake News Detected: {fake_news_count}')
            
            # Count hazard detections
            hazard_count = SocialMediaPost.objects.exclude(detected_hazard_type__isnull=True).count()
            self.stdout.write(f'🌊 Hazards Detected: {hazard_count}')
            
            self.stdout.write(self.style.SUCCESS(f'\n✨ View your data at: http://127.0.0.1:8000/api/social-media-posts/'))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'\n❌ Error: {str(e)}'))
            raise
