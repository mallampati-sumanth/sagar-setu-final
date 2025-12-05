"""
Sentiment Analysis and NLP for Social Media Posts
"""
import re
from typing import Dict, List, Any
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    VADER_AVAILABLE = True
except ImportError:
    VADER_AVAILABLE = False

try:
    from textblob import TextBlob
    TEXTBLOB_AVAILABLE = True
except ImportError:
    TEXTBLOB_AVAILABLE = False


class SentimentAnalyzer:
    """Analyze sentiment of social media posts"""
    
    # Urgency keywords for ocean hazards
    URGENCY_KEYWORDS = [
        'tsunami', 'cyclone', 'flood', 'flooding', 'help', 'emergency',
        'urgent', 'danger', 'evacuation', 'evacuate', 'warning', 'alert',
        'disaster', 'crisis', '救命', 'मदद', 'உதவி'  # Help in different languages
    ]
    
    # Hazard keywords
    HAZARD_KEYWORDS = {
        'tsunami': ['tsunami', 'tidal wave', 'seismic sea wave'],
        'cyclone': ['cyclone', 'hurricane', 'storm', 'typhoon'],
        'flood': ['flood', 'flooding', 'inundation', 'waterlogging'],
        'oil_spill': ['oil spill', 'oil leak', 'petroleum', 'crude oil'],
        'pollution': ['pollution', 'contamination', 'waste', 'sewage'],
        'erosion': ['erosion', 'coastal erosion', 'beach erosion'],
        'algae_bloom': ['algae', 'algal bloom', 'red tide'],
    }
    
    def __init__(self):
        if VADER_AVAILABLE:
            self.vader = SentimentIntensityAnalyzer()
        else:
            self.vader = None
    
    def analyze(self, text: str) -> Dict[str, Any]:
        """Comprehensive analysis of text"""
        # Clean text
        clean_text = self._clean_text(text)
        
        # Sentiment analysis
        sentiment_result = self._analyze_sentiment(clean_text)
        
        # Urgency detection
        is_urgent = self._detect_urgency(clean_text)
        
        # Hazard detection
        hazard_info = self._detect_hazard_type(clean_text)
        
        # Extract keywords
        keywords = self._extract_keywords(clean_text)
        
        # Extract hashtags and mentions
        hashtags = re.findall(r'#(\w+)', text)
        mentions = re.findall(r'@(\w+)', text)
        
        return {
            'sentiment': sentiment_result['sentiment'],
            'sentiment_score': sentiment_result['score'],
            'is_urgent': is_urgent,
            'detected_hazard': hazard_info['hazard_type'],
            'hazard_confidence': hazard_info['confidence'],
            'keywords': keywords,
            'hashtags': hashtags,
            'mentions': mentions,
            'vader_breakdown': sentiment_result.get('breakdown', {})
        }
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove URLs
        text = re.sub(r'http\S+', '', text)
        text = re.sub(r'www\S+', '', text)
        
        # Remove mentions (but keep for separate extraction)
        # text = re.sub(r'@\w+', '', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text
    
    def _analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment using VADER"""
        if self.vader:
            scores = self.vader.polarity_scores(text)
            
            # Classify sentiment
            if scores['compound'] >= 0.05:
                sentiment = 'positive'
            elif scores['compound'] <= -0.05:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'
            
            return {
                'sentiment': sentiment,
                'score': scores['compound'],
                'breakdown': scores
            }
        else:
            # Fallback to simple keyword-based analysis
            return self._simple_sentiment(text)
    
    def _simple_sentiment(self, text: str) -> Dict[str, Any]:
        """Simple keyword-based sentiment (fallback)"""
        text_lower = text.lower()
        
        positive_words = ['safe', 'clear', 'calm', 'rescued', 'help', 'recovered']
        negative_words = ['danger', 'crisis', 'disaster', 'damage', 'destroyed', 'death']
        
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)
        
        if neg_count > pos_count:
            return {'sentiment': 'negative', 'score': -0.5, 'breakdown': {}}
        elif pos_count > neg_count:
            return {'sentiment': 'positive', 'score': 0.5, 'breakdown': {}}
        else:
            return {'sentiment': 'neutral', 'score': 0.0, 'breakdown': {}}
    
    def _detect_urgency(self, text: str) -> bool:
        """Detect if post is urgent"""
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in self.URGENCY_KEYWORDS)
    
    def _detect_hazard_type(self, text: str) -> Dict[str, Any]:
        """Detect type of hazard mentioned"""
        text_lower = text.lower()
        
        detected_hazards = []
        for hazard_type, keywords in self.HAZARD_KEYWORDS.items():
            matches = sum(1 for keyword in keywords if keyword in text_lower)
            if matches > 0:
                detected_hazards.append({
                    'type': hazard_type,
                    'matches': matches
                })
        
        if detected_hazards:
            # Return hazard with most matches
            best_match = max(detected_hazards, key=lambda x: x['matches'])
            confidence = min(best_match['matches'] * 0.3, 1.0)  # Cap at 1.0
            return {
                'hazard_type': best_match['type'],
                'confidence': confidence
            }
        
        return {'hazard_type': None, 'confidence': 0.0}
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract important keywords"""
        # Simple keyword extraction (can be improved with TF-IDF or RAKE)
        words = text.lower().split()
        
        # Filter out common words
        stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'is', 'are', 'was', 'were', 'be', 'been'}
        keywords = [word for word in words if len(word) > 3 and word not in stopwords]
        
        return list(set(keywords))[:10]  # Return top 10 unique keywords
    
    def detect_fake_news(self, text: str, author_followers: int = 0) -> Dict[str, Any]:
        """Simple fake news detection"""
        text_lower = text.lower()
        
        # Fake news indicators
        clickbait_words = ['shocking', 'unbelievable', 'you won\'t believe', 'breaking', 'exclusive']
        sensational_count = sum(1 for word in clickbait_words if word in text_lower)
        
        # Excessive punctuation
        excessive_punct = text.count('!') > 3 or text.count('?') > 3
        
        # All caps words
        caps_words = len([w for w in text.split() if w.isupper() and len(w) > 3])
        
        # Calculate fake news score
        score = 0
        if sensational_count > 2:
            score += 0.3
        if excessive_punct:
            score += 0.2
        if caps_words > 5:
            score += 0.2
        if author_followers < 100:
            score += 0.1
        if len(text) < 50:  # Very short posts
            score += 0.1
        
        is_fake = score > 0.5
        
        return {
            'is_fake_news': is_fake,
            'confidence': min(score, 1.0),
            'indicators': {
                'sensational_words': sensational_count,
                'excessive_punctuation': excessive_punct,
                'excessive_caps': caps_words > 5,
                'low_followers': author_followers < 100
            }
        }


# Singleton instance
sentiment_analyzer = SentimentAnalyzer()
