"""
Twitter/X Scraper for Ocean Hazard Keywords
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
from django.conf import settings

try:
    import tweepy
    TWEEPY_AVAILABLE = True
except ImportError:
    TWEEPY_AVAILABLE = False

from .models import SocialMediaPost
from .sentiment_analyzer import sentiment_analyzer

logger = logging.getLogger(__name__)


class TwitterScraper:
    """Scrape Twitter for ocean hazard related posts"""
    
    # Search keywords for ocean hazards
    SEARCH_KEYWORDS = [
        'tsunami', 'cyclone', 'coastal flooding', 'storm surge',
        'high waves', 'swell surge', 'ocean hazard', 'marine disaster',
        'oil spill ocean', 'coastal erosion', 'tidal wave',
        '#tsunami', '#cyclone', '#coastalflooding', '#oceanhazard'
    ]
    
    def __init__(self, api_key=None, api_secret=None, bearer_token=None):
        """Initialize Twitter scraper"""
        self.api_key = api_key or getattr(settings, 'TWITTER_API_KEY', None)
        self.api_secret = api_secret or getattr(settings, 'TWITTER_API_SECRET', None)
        self.bearer_token = bearer_token or getattr(settings, 'TWITTER_BEARER_TOKEN', None)
        
        self.client = None
        if TWEEPY_AVAILABLE and self.bearer_token:
            try:
                self.client = tweepy.Client(bearer_token=self.bearer_token)
            except Exception as e:
                logger.error(f"Failed to initialize Twitter client: {e}")
    
    def scrape_recent_tweets(self, hours_back: int = 24, max_results: int = 100) -> List[SocialMediaPost]:
        """Scrape recent tweets about ocean hazards"""
        if not self.client:
            logger.warning("Twitter client not initialized")
            return self._generate_sample_data()
        
        scraped_posts = []
        
        try:
            # Calculate time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=hours_back)
            
            # Search for each keyword
            for keyword in self.SEARCH_KEYWORDS:
                try:
                    tweets = self.client.search_recent_tweets(
                        query=f"{keyword} -is:retweet lang:en",
                        start_time=start_time,
                        end_time=end_time,
                        max_results=min(max_results, 100),
                        tweet_fields=['created_at', 'public_metrics', 'author_id', 'geo'],
                        user_fields=['username', 'name', 'public_metrics'],
                        expansions=['author_id']
                    )
                    
                    if tweets.data:
                        for tweet in tweets.data:
                            # Get author info
                            author = None
                            if tweets.includes and 'users' in tweets.includes:
                                author = next((u for u in tweets.includes['users'] 
                                             if u.id == tweet.author_id), None)
                            
                            # Process tweet
                            post = self._process_tweet(tweet, author)
                            if post:
                                scraped_posts.append(post)
                
                except Exception as e:
                    logger.error(f"Error scraping keyword '{keyword}': {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error in Twitter scraping: {e}")
        
        return scraped_posts
    
    def _process_tweet(self, tweet, author) -> SocialMediaPost:
        """Process a single tweet"""
        try:
            # Analyze sentiment
            analysis = sentiment_analyzer.analyze(tweet.text)
            
            # Detect fake news
            fake_news = sentiment_analyzer.detect_fake_news(
                tweet.text,
                author.public_metrics['followers_count'] if author else 0
            )
            
            # Create or update post
            post, created = SocialMediaPost.objects.update_or_create(
                platform='twitter',
                post_id=str(tweet.id),
                defaults={
                    'post_url': f"https://twitter.com/i/status/{tweet.id}",
                    'text_content': tweet.text,
                    'author_name': author.name if author else 'Unknown',
                    'author_username': author.username if author else 'unknown',
                    'author_followers': author.public_metrics['followers_count'] if author else 0,
                    'posted_at': tweet.created_at,
                    'likes_count': tweet.public_metrics['like_count'],
                    'shares_count': tweet.public_metrics['retweet_count'],
                    'comments_count': tweet.public_metrics['reply_count'],
                    'sentiment': analysis['sentiment'],
                    'sentiment_score': analysis['sentiment_score'],
                    'is_urgent': analysis['is_urgent'],
                    'detected_hazard_type': analysis['detected_hazard'],
                    'hazard_confidence': analysis['hazard_confidence'],
                    'extracted_keywords': analysis['keywords'],
                    'hashtags': analysis['hashtags'],
                    'mentions': analysis['mentions'],
                    'is_fake_news': fake_news['is_fake_news'],
                    'fake_news_confidence': fake_news['confidence'],
                    'is_processed': True,
                    'processed_at': datetime.now()
                }
            )
            
            return post
        
        except Exception as e:
            logger.error(f"Error processing tweet: {e}")
            return None
    
    def _generate_sample_data(self, count: int = 50) -> List[SocialMediaPost]:
        """Generate sample social media data for demo"""
        import random
        
        sample_templates = [
            {
                'text': '🚨 URGENT: Tsunami warning issued for coastal areas near {location}. Please evacuate immediately! #Tsunami #{tag} #Emergency',
                'author': 'CoastalWatch',
                'followers': 5000,
                'locations': ['Chennai', 'Mumbai', 'Visakhapatnam', 'Kochi', 'Puri']
            },
            {
                'text': 'High waves observed at {location} beach today. Stay safe everyone! 🌊 #Weather #OceanSafety',
                'author': 'LocalReporter',
                'followers': 2500,
                'locations': ['Mumbai', 'Goa', 'Chennai', 'Kerala', 'Odisha']
            },
            {
                'text': 'Oil spill detected near {location} coast. Environmental disaster unfolding. #OilSpill #Pollution',
                'author': 'EnviroActivist',
                'followers': 8000,
                'locations': ['Kerala', 'Mumbai', 'Chennai', 'Gujarat']
            },
            {
                'text': 'Cyclone approaching {location} coast. Fishermen advised not to venture into sea. #CycloneAlert',
                'author': 'WeatherIndia',
                'followers': 15000,
                'locations': ['Odisha', 'Andhra Pradesh', 'Tamil Nadu', 'West Bengal']
            },
            {
                'text': 'Beautiful sunset at {location} Beach today 🌅 #Beach #Travel',
                'author': 'TravelPhotog',
                'followers': 1200,
                'locations': ['Marina', 'Juhu', 'Calangute', 'Kovalam']
            },
            {
                'text': 'Plastic pollution severe at {location} beach. We need to act now! ♻️ #SaveOceans',
                'author': 'CleanSeasIndia',
                'followers': 3500,
                'locations': ['Versova', 'Elliot', 'Puri', 'Digha']
            },
            {
                'text': 'Fishermen rescued after boat capsizes near {location}. All safe! 🙏 #Rescue',
                'author': 'CoastGuardIndia',
                'followers': 12000,
                'locations': ['Goa', 'Kerala', 'Karnataka', 'Maharashtra']
            },
            {
                'text': 'Red alert for coastal areas of {location}! Heavy rainfall expected. #WeatherAlert',
                'author': 'IMDWeather',
                'followers': 50000,
                'locations': ['Kerala', 'Karnataka', 'Goa', 'Maharashtra']
            },
            {
                'text': 'Marine life sighting: Dolphins spotted near {location} coast! 🐬 #Wildlife',
                'author': 'MarineBiologist',
                'followers': 4200,
                'locations': ['Goa', 'Lakshadweep', 'Andaman', 'Mumbai']
            },
            {
                'text': 'FAKE NEWS ALERT: There is NO tsunami threat to {location}. Ignore rumors! #FactCheck',
                'author': 'NewsVerify',
                'followers': 8500,
                'locations': ['Chennai', 'Mumbai', 'Kolkata', 'Visakhapatnam']
            }
        ]
        
        platforms = ['twitter', 'facebook', 'instagram']
        
        created_posts = []
        for i in range(count):
            template = random.choice(sample_templates)
            location = random.choice(template['locations'])
            tag = location.replace(' ', '')
            
            text = template['text'].format(location=location, tag=tag)
            platform = random.choice(platforms)
            
            analysis = sentiment_analyzer.analyze(text)
            fake_news = sentiment_analyzer.detect_fake_news(text, template['followers'])
            
            # Generate random coordinates (Indian coastal areas)
            lat = random.uniform(8.0, 22.0)  # Latitude range for Indian coast
            lon = random.uniform(68.0, 88.0)  # Longitude range for Indian coast
            
            post, _ = SocialMediaPost.objects.get_or_create(
                platform=platform,
                post_id=f'sample_{platform}_{i}_{datetime.now().timestamp()}',
                defaults={
                    'post_url': f'https://{platform}.com/sample/{i}',
                    'text_content': text,
                    'author_name': template['author'],
                    'author_username': template['author'].lower().replace(' ', '_'),
                    'author_followers': template['followers'],
                    'posted_at': datetime.now() - timedelta(hours=random.randint(1, 72)),
                    'likes_count': random.randint(5, 500),
                    'shares_count': random.randint(1, 100),
                    'comments_count': random.randint(0, 50),
                    'sentiment': analysis['sentiment'],
                    'sentiment_score': analysis['sentiment_score'],
                    'is_urgent': analysis['is_urgent'],
                    'detected_hazard_type': analysis['detected_hazard'],
                    'hazard_confidence': analysis['hazard_confidence'],
                    'extracted_keywords': analysis['keywords'],
                    'hashtags': analysis['hashtags'],
                    'mentions': analysis['mentions'],
                    'location_mentioned': location,
                    'latitude': lat,
                    'longitude': lon,
                    'is_fake_news': fake_news['is_fake_news'],
                    'fake_news_confidence': fake_news['confidence'],
                    'is_processed': True,
                    'processed_at': datetime.now()
                }
            )
            created_posts.append(post)
        
        return created_posts


# Singleton instance
twitter_scraper = TwitterScraper()
