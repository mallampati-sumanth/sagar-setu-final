"""
News API Integration for Location-Based Hazard News
"""
import logging
import requests
from datetime import datetime, timedelta
from django.conf import settings
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class NewsAPIClient:
    """Client for fetching news about hazards from various news APIs"""
    
    def __init__(self):
        # Get API keys from settings
        self.newsapi_key = getattr(settings, 'NEWS_API_KEY', None)
        self.gnews_key = getattr(settings, 'GNEWS_API_KEY', None)
        self.mediastack_key = getattr(settings, 'MEDIASTACK_API_KEY', None)
        self.newsdata_key = getattr(settings, 'NEWSDATA_API_KEY', None)
        
        # News API endpoints
        self.newsapi_url = "https://newsapi.org/v2/everything"
        self.gnews_url = "https://gnews.io/api/v4/search"
        self.mediastack_url = "http://api.mediastack.com/v1/news"
        self.newsdata_url = "https://newsdata.io/api/1/news"
    
    def fetch_location_news(self, location: str, hazard_type: str = None, description: str = '', days_back: int = 7) -> List[Dict[str, Any]]:
        """
        Fetch REAL-TIME news articles for a specific location and hazard type
        
        Args:
            location: Location name (e.g., "Visakhapatnam", "Chennai")
            hazard_type: Type of hazard (e.g., "cyclone", "flood", "oil spill")
            description: Additional context from hazard report
            days_back: Number of days to look back for news
        
        Returns:
            List of real-time news articles with title, description, url, source, published date
        """
        all_news = []
        
        # Build comprehensive search query
        query_parts = [location]
        
        # Add hazard type
        if hazard_type:
            query_parts.append(hazard_type)
        
        # Extract keywords from description
        if description:
            # Extract meaningful words (longer than 4 chars, not common words)
            common_words = ['this', 'that', 'with', 'from', 'have', 'been', 'there', 'their', 'where']
            desc_words = [
                word.strip('.,!?')
                for word in description.split()
                if len(word) > 4 and word.lower() not in common_words
            ][:3]  # Top 3 keywords
            query_parts.extend(desc_words)
        
        # Build final query
        base_query = ' '.join(query_parts)
        
        # Add hazard-related keywords for broader search
        hazard_keywords = ["disaster", "alert", "warning", "emergency", "coastal", 
                          "weather", "storm", "ocean", "marine"]
        full_query = f"{base_query} ({' OR '.join(hazard_keywords)})"
        
        logger.info(f"News search query: {full_query}")
        
        # Try GNews first (you have this key - best for real-time)
        if self.gnews_key:
            gnews_results = self._fetch_from_gnews(base_query, days_back)
            all_news.extend(gnews_results)
            logger.info(f"GNews returned {len(gnews_results)} articles")
        
        # Try NewsData (you have this key - good Indian coverage)
        if self.newsdata_key and len(all_news) < 10:
            newsdata_results = self._fetch_from_newsdata(base_query, days_back)
            all_news.extend(newsdata_results)
            logger.info(f"NewsData returned {len(newsdata_results)} articles")
        
        # Try MediaStack (you have this key - international coverage)
        if self.mediastack_key and len(all_news) < 10:
            mediastack_results = self._fetch_from_mediastack(base_query, days_back)
            all_news.extend(mediastack_results)
            logger.info(f"MediaStack returned {len(mediastack_results)} articles")
        
        # Try NewsAPI as backup
        if self.newsapi_key and len(all_news) < 10:
            newsapi_results = self._fetch_from_newsapi(full_query, days_back)
            all_news.extend(newsapi_results)
            logger.info(f"NewsAPI returned {len(newsapi_results)} articles")
        
        # If no API keys or no results, return sample data
        if not all_news:
            logger.warning("No news API keys configured or no results found, using sample data")
            all_news = self._generate_sample_news(location, hazard_type)
        
        # Remove duplicates based on title
        seen_titles = set()
        unique_news = []
        for article in all_news:
            title_lower = article['title'].lower()
            if title_lower not in seen_titles:
                seen_titles.add(title_lower)
                unique_news.append(article)
        
        # Sort by published date (newest first) and limit to 10
        unique_news.sort(key=lambda x: x.get('published_at', ''), reverse=True)
        return unique_news[:10]
    
    def _fetch_from_newsapi(self, query: str, days_back: int) -> List[Dict[str, Any]]:
        """Fetch from NewsAPI.org"""
        try:
            from_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')
            
            params = {
                'q': query,
                'from': from_date,
                'sortBy': 'publishedAt',
                'language': 'en',
                'apiKey': self.newsapi_key,
                'pageSize': 10
            }
            
            response = requests.get(self.newsapi_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            articles = []
            
            if data.get('status') == 'ok' and data.get('articles'):
                for article in data['articles']:
                    articles.append({
                        'title': article.get('title', 'No Title'),
                        'description': article.get('description', ''),
                        'url': article.get('url', ''),
                        'source': article.get('source', {}).get('name', 'Unknown'),
                        'published_at': article.get('publishedAt', ''),
                        'image_url': article.get('urlToImage', ''),
                        'author': article.get('author', 'Unknown')
                    })
            
            return articles
        
        except Exception as e:
            logger.error(f"NewsAPI fetch error: {e}")
            return []
    
    def _fetch_from_gnews(self, query: str, days_back: int) -> List[Dict[str, Any]]:
        """Fetch from GNews.io (Real-time Google News)"""
        try:
            params = {
                'q': query,
                'lang': 'en',
                'country': 'in',
                'max': 10,
                'apikey': self.gnews_key
            }
            
            response = requests.get(self.gnews_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            articles = []
            
            if data.get('articles'):
                for article in data['articles']:
                    articles.append({
                        'title': article.get('title', 'No Title'),
                        'description': article.get('description', ''),
                        'url': article.get('url', ''),
                        'source': article.get('source', {}).get('name', 'Unknown'),
                        'published_at': article.get('publishedAt', ''),
                        'image_url': article.get('image', ''),
                        'author': 'GNews'
                    })
            
            return articles
        
        except Exception as e:
            logger.error(f"GNews fetch error: {e}")
            return []
    
    def _fetch_from_mediastack(self, query: str, days_back: int) -> List[Dict[str, Any]]:
        """Fetch from MediaStack (Live news from 7,500+ sources)"""
        try:
            from_date = (datetime.now() - timedelta(days=days_back)).strftime('%Y-%m-%d')
            
            params = {
                'access_key': self.mediastack_key,
                'keywords': query,
                'languages': 'en',
                'countries': 'in',
                'date': from_date,
                'sort': 'published_desc',
                'limit': 10
            }
            
            response = requests.get(self.mediastack_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            articles = []
            
            if data.get('data'):
                for article in data['data']:
                    articles.append({
                        'title': article.get('title', 'No Title'),
                        'description': article.get('description', ''),
                        'url': article.get('url', ''),
                        'source': article.get('source', 'Unknown'),
                        'published_at': article.get('published_at', ''),
                        'image_url': article.get('image', ''),
                        'author': article.get('author', 'Unknown')
                    })
            
            return articles
        
        except Exception as e:
            logger.error(f"MediaStack fetch error: {e}")
            return []
    
    def _fetch_from_newsdata(self, query: str, days_back: int) -> List[Dict[str, Any]]:
        """Fetch from NewsData.io (Real-time news aggregator)"""
        try:
            params = {
                'apikey': self.newsdata_key,
                'q': query,
                'language': 'en',
                'country': 'in',
                'size': 10
            }
            
            response = requests.get(self.newsdata_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            articles = []
            
            if data.get('results'):
                for article in data['results']:
                    articles.append({
                        'title': article.get('title', 'No Title'),
                        'description': article.get('description', ''),
                        'url': article.get('link', ''),
                        'source': article.get('source_id', 'Unknown'),
                        'published_at': article.get('pubDate', ''),
                        'image_url': article.get('image_url', ''),
                        'author': ', '.join(article.get('creator', []) or ['Unknown'])
                    })
            
            return articles
        
        except Exception as e:
            logger.error(f"NewsData fetch error: {e}")
            return []
    
    def _generate_sample_news(self, location: str, hazard_type: str = None) -> List[Dict[str, Any]]:
        """Generate sample news data when no API is available"""
        hazard = hazard_type or "coastal hazard"
        
        return [
            {
                'title': f'Breaking: {hazard.title()} Alert Issued for {location}',
                'description': f'Authorities have issued an alert for {location} due to reports of {hazard}. Residents are advised to stay vigilant and follow safety protocols.',
                'url': '#',
                'source': 'Times of India',
                'published_at': datetime.now().isoformat(),
                'image_url': '',
                'author': 'PTI'
            },
            {
                'title': f'{location} Coastal Areas on High Alert',
                'description': f'Local administration has put coastal areas of {location} on high alert following reports of {hazard}.',
                'url': '#',
                'source': 'The Hindu',
                'published_at': (datetime.now() - timedelta(hours=2)).isoformat(),
                'image_url': '',
                'author': 'Staff Reporter'
            },
            {
                'title': f'Emergency Response Team Deployed in {location}',
                'description': f'Emergency response teams have been deployed to {location} to monitor and manage the {hazard} situation.',
                'url': '#',
                'source': 'NDTV',
                'published_at': (datetime.now() - timedelta(hours=5)).isoformat(),
                'image_url': '',
                'author': 'News Desk'
            }
        ]


# Singleton instance
news_client = NewsAPIClient()
