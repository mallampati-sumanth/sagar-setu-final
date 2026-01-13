# 🌐 Social Media Scraping Setup Guide

## Overview
This guide shows you how to enable **REAL social media scraping** for location-based hazard detection (YouTube, Reddit, Twitter/X) instead of using mock/dummy data.

---

## 🔑 Required API Keys

### 1. YouTube Data API v3 (FREE - 10,000 queries/day)

**Get API Key:**
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project: "Ocean Hazard Monitor"
3. Enable **YouTube Data API v3**
4. Create credentials → API Key
5. Copy the key

**Add to `.env` file:**
```env
YOUTUBE_API_KEY=AIzaSyXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
```

**What it scrapes:**
- Recent videos about hazards in the clicked location
- Video titles, descriptions, thumbnails
- Channel names, publication dates
- **Direct YouTube links** to watch videos

---

### 2. Reddit API (FREE - Unlimited with rate limits)

**Get API Credentials:**
1. Go to [Reddit Apps](https://www.reddit.com/prefs/apps)
2. Create app → Script type
3. Copy **client_id** and **client_secret**

**Add to `.env` file:**
```env
REDDIT_CLIENT_ID=your_client_id_here
REDDIT_CLIENT_SECRET=your_client_secret_here
REDDIT_USER_AGENT=OceanHazardBot/1.0
```

**What it scrapes:**
- Posts from r/india, r/disaster, r/floods, etc.
- Post titles, content, scores
- Author names, comment counts
- **Direct Reddit links** to view posts

---

### 3. Twitter/X API (FREE Tier - 1,500 tweets/month)

**Get API Keys:**
1. Go to [Twitter Developer Portal](https://developer.twitter.com/)
2. Create new app
3. Get Bearer Token (or API Key + Secret)

**Add to `.env` file:**
```env
TWITTER_BEARER_TOKEN=your_bearer_token_here
# OR
TWITTER_API_KEY=your_api_key_here
TWITTER_API_SECRET=your_api_secret_here
```

**What it scrapes:**
- Tweets mentioning location + hazard keywords
- Tweet text, author info, engagement metrics
- Likes, retweets, replies counts
- **Direct Twitter links** to view tweets

---

## 📦 Installation

### Step 1: Install Required Packages
```bash
cd d:\projects\sagarsetu\ocean_hazard_django
.\venv\Scripts\activate
pip install google-api-python-client praw tweepy requests python-decouple
```

### Step 2: Create `.env` File
Create file: `d:\projects\sagarsetu\ocean_hazard_django\.env`

```env
# YouTube API
YOUTUBE_API_KEY=YOUR_YOUTUBE_API_KEY_HERE

# Reddit API
REDDIT_CLIENT_ID=YOUR_REDDIT_CLIENT_ID
REDDIT_CLIENT_SECRET=YOUR_REDDIT_CLIENT_SECRET
REDDIT_USER_AGENT=OceanHazardBot/1.0

# Twitter/X API
TWITTER_BEARER_TOKEN=YOUR_TWITTER_BEARER_TOKEN
# OR use API key method
TWITTER_API_KEY=YOUR_TWITTER_API_KEY
TWITTER_API_SECRET=YOUR_TWITTER_API_SECRET

# Optional: News API
NEWS_API_KEY=YOUR_NEWS_API_KEY  # From newsapi.org
```

### Step 3: Verify Settings
The settings are already configured in `ocean_hazard_platform/settings.py`:
```python
YOUTUBE_API_KEY = config('YOUTUBE_API_KEY', default=None)
REDDIT_CLIENT_ID = config('REDDIT_CLIENT_ID', default=None)
REDDIT_CLIENT_SECRET = config('REDDIT_CLIENT_SECRET', default=None)
TWITTER_API_KEY = config('TWITTER_API_KEY', default=None)
```

---

## 🎯 How It Works

### When User Clicks Map Location:

1. **Frontend** (`location_details.js`):
   ```javascript
   showLocationDetails(lat, lng, "Visakhapatnam")
   ```

2. **API Call** to `/api/social-media/location-data/`:
   ```
   GET /api/social-media/location-data/?lat=17.385&lon=78.4867&location=Visakhapatnam&radius=50
   ```

3. **Backend** (`social_media/location_api.py`):
   - Finds nearby hazard reports (within 50km radius)
   - **Scrapes YouTube** for recent videos about "Visakhapatnam flood cyclone"
   - **Scrapes Reddit** for posts in r/india, r/disasters about the location
   - **Scrapes Twitter** for tweets with location + hazard keywords
   - Fetches news articles from NewsAPI/GNews

4. **Response** (JSON):
   ```json
   {
     "reports": [...],
     "news_articles": [...],
     "scraped_social_media": {
       "youtube_videos": [
         {
           "title": "Cyclone Alert in Visakhapatnam",
           "url": "https://www.youtube.com/watch?v=XYZ123",
           "channel": "News18 India",
           "thumbnail": "https://i.ytimg.com/vi/XYZ123/default.jpg"
         }
       ],
       "reddit_posts": [
         {
           "title": "[URGENT] Flood situation in Visakhapatnam",
           "url": "https://reddit.com/r/india/comments/abc123",
           "score": 245,
           "comments": 89
         }
       ],
       "twitter_posts": [
         {
           "text": "Heavy rainfall in Visakhapatnam...",
           "url": "https://twitter.com/user/status/123456",
           "likes": 340,
           "retweets": 156
         }
       ]
     }
   }
   ```

5. **Modal Display**:
   - Shows all posts in categorized tabs
   - Each post has **clickable link** to original source
   - Click YouTube card → Opens YouTube video
   - Click Reddit post → Opens Reddit thread
   - Click Twitter post → Opens tweet

---

## 🔄 Current Behavior (Without API Keys)

**If API keys are NOT configured:**
- System generates **dummy/mock data** (what you're seeing now)
- Dummy posts have `url: "#"` (no real links)
- Data is static and doesn't reflect real social media

**Dummy Data Structure** (in `scrapers.py`):
```python
def _generate_sample_youtube(self, location, hazard_type):
    return [
        {
            'platform': 'youtube',
            'video_id': 'sample1',
            'title': f'{hazard_type} Alert in {location}',
            'url': '#',  # ← Dummy URL
            'thumbnail': 'https://via.placeholder.com/320x180',
            'source': 'YouTube'
        }
    ]
```

---

## ✅ Testing Real Scraping

### Step 1: Add API Keys to `.env`
Add at least YouTube API key:
```env
YOUTUBE_API_KEY=AIzaSyXXXXXXXXXXXXXXXXXX
```

### Step 2: Restart Django Server
```bash
cd d:\projects\sagarsetu\ocean_hazard_django
.\venv\Scripts\python.exe manage.py runserver
```

### Step 3: Test API Endpoint
```bash
curl "http://127.0.0.1:8000/api/social-media/location-data/?lat=17.385&lon=78.4867&location=Visakhapatnam&radius=50" | ConvertFrom-Json
```

**Check response:**
- `scraped_social_media.youtube_videos` should have **real YouTube URLs**
- `url` field should be `https://www.youtube.com/watch?v=XXXXX` (not `#`)

### Step 4: Click Map & Test Modal
1. Open home page: http://127.0.0.1:8000/
2. Click any hazard marker on map
3. Click "View Social Media, News & Reports"
4. **Social Media tab** should show real posts
5. **Click any YouTube card** → Should open YouTube video
6. **Click any Reddit post** → Should open Reddit thread

---

## 📊 Data Structure Reference

### YouTube Video Object:
```json
{
  "platform": "youtube",
  "video_id": "XYZ123",
  "title": "Cyclone Update Visakhapatnam",
  "description": "Latest updates on cyclone...",
  "channel": "News18 India",
  "published_at": "2025-12-09T10:30:00",
  "thumbnail": "https://i.ytimg.com/vi/XYZ123/mqdefault.jpg",
  "url": "https://www.youtube.com/watch?v=XYZ123",
  "source": "YouTube",
  "location": "Visakhapatnam",
  "hazard_type": "cyclone"
}
```

### Reddit Post Object:
```json
{
  "platform": "reddit",
  "post_id": "abc123",
  "title": "[URGENT] Flood situation worsening",
  "text": "Just witnessed severe flooding...",
  "author": "concerned_citizen",
  "subreddit": "india",
  "score": 245,
  "comments": 89,
  "created_at": "2025-12-09T08:15:00",
  "url": "https://reddit.com/r/india/comments/abc123",
  "source": "Reddit"
}
```

### Twitter/X Post Object:
```json
{
  "platform": "twitter",
  "tweet_id": "123456789",
  "text": "🚨 ALERT: Heavy rainfall in Visakhapatnam...",
  "author": "WeatherIndia",
  "author_name": "India Weather Updates",
  "followers": 125000,
  "likes": 340,
  "retweets": 156,
  "replies": 45,
  "created_at": "2025-12-09T11:20:00",
  "url": "https://twitter.com/WeatherIndia/status/123456789",
  "source": "Twitter/X"
}
```

---

## 🎨 Frontend Display (Modal)

Each platform has custom styling in `location_details.js`:

### YouTube Cards:
```html
<div class="social-media-card youtube-card" onclick="window.open('https://youtube.com/watch?v=XYZ', '_blank')">
  <img src="thumbnail.jpg" />
  <h4>Video Title</h4>
  <p>Channel Name</p>
  <span class="platform-badge youtube">YouTube</span>
</div>
```

### Reddit Cards:
```html
<div class="social-media-card reddit-card" onclick="window.open('https://reddit.com/...', '_blank')">
  <h4>Post Title</h4>
  <p>Text preview...</p>
  <div class="engagement">
    <span>👍 245</span>
    <span>💬 89</span>
  </div>
  <span class="platform-badge reddit">Reddit</span>
</div>
```

### Twitter Cards:
```html
<div class="social-media-card twitter-card" onclick="window.open('https://twitter.com/...', '_blank')">
  <p>Tweet text...</p>
  <div class="engagement">
    <span>❤️ 340</span>
    <span>🔁 156</span>
  </div>
  <span class="platform-badge twitter">Twitter/X</span>
</div>
```

---

## 🚀 Quick Start (Without API Keys)

If you want to test the modal **now** without setting up API keys:

### Current Behavior:
✅ Modal opens when clicking map markers
✅ Shows **mock/dummy data** (placeholder posts)
✅ Posts are not clickable (url: "#")
✅ Data is static and generic

### To Enable Real Scraping:
1. Get **free API keys** (YouTube, Reddit, Twitter)
2. Add keys to `.env` file
3. Restart server
4. **Real posts** will appear with **clickable links**

---

## 🔍 Debugging

### Check if API keys are loaded:
```python
# In Django shell
python manage.py shell

>>> from django.conf import settings
>>> print(settings.YOUTUBE_API_KEY)  # Should show your key
>>> print(settings.REDDIT_CLIENT_ID)  # Should show your ID
```

### Test scrapers manually:
```python
from social_media.scrapers import multi_scraper

# Test YouTube scraping
result = multi_scraper.scrape_all('Visakhapatnam', 'flood', max_per_platform=5)
print(result['youtube'])  # Should show real videos if API key is set
print(result['total_posts'])  # Should be > 0
```

### Check logs:
```bash
# Server logs will show:
# "YouTube API error: ..." if key is invalid
# "Reddit scraping failed: ..." if credentials are wrong
```

---

## 📝 Summary

| Feature | Without API Keys | With API Keys |
|---------|------------------|---------------|
| **Data Source** | Mock/dummy data | Real social media |
| **Post URLs** | `#` (not clickable) | Real YouTube/Reddit/Twitter links |
| **Content** | Generic placeholder text | Actual posts about hazards |
| **Updates** | Static | Dynamic (real-time scraping) |
| **Cost** | Free | Free (within limits) |

---

## 🎯 Next Steps

1. **Get YouTube API key** (easiest, most impact)
2. **Test modal** with real YouTube videos
3. **Add Reddit credentials** for community posts
4. **Configure Twitter API** for real-time tweets
5. **Test clicking posts** → Should open original sources

---

Need help getting API keys? Let me know which platform you want to set up first!
