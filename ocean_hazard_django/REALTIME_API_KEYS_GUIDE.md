# 🔑 Real-Time Social Media & News API Keys Setup

## Overview
This guide shows you how to get **FREE API keys** for real-time social media scraping and news aggregation based on **location, hazard type, and description**.

---

## 🎯 What's Implemented

### ✅ Real-Time Data Sources:

1. **YouTube** - FREE scraping (no API key needed)
   - Uses: `scrapetube` library
   - Searches based on: location + hazard type + description keywords
   - Returns: Real videos with clickable URLs

2. **Reddit** - FREE with optional authentication
   - Uses: `praw` library (Python Reddit API Wrapper)
   - Searches based on: location + hazard type + description keywords
   - Returns: Real-time posts from multiple subreddits

3. **Twitter/X** - FREE tier available
   - Uses: Twitter API v2 (optional)
   - Searches based on: location + hazard type
   - Returns: Recent tweets (1,500/month free)

4. **News APIs** - Real-time news articles
   - NewsAPI.org - 100 requests/day FREE
   - GNews.io - 100 requests/day FREE
   - Searches based on: location + hazard type + description keywords

---

## 📋 Required API Keys

### 1. Reddit API (100% FREE - RECOMMENDED)

**Why Reddit?**
- Real-time community discussions about hazards
- Free unlimited access with authentication
- Better rate limits than unauthenticated access
- Access to multiple Indian subreddits: r/india, r/IndiaSpeaks, r/Climate

**How to Get:**

1. **Go to Reddit Apps:**
   ```
   https://www.reddit.com/prefs/apps
   ```

2. **Click "Create App" or "Create Another App"**

3. **Fill in details:**
   - Name: `SagarSetu Hazard Monitor`
   - App type: Select **"script"**
   - Description: `Ocean hazard monitoring system`
   - About URL: Leave blank
   - Redirect URI: `http://localhost:8000`

4. **Click "Create app"**

5. **Copy credentials:**
   - **client_id**: String under app name (e.g., `abc123XYZ`)
   - **client_secret**: String next to "secret" (e.g., `xyz789ABC-def456`)

6. **Add to `.env` file:**
   ```env
   REDDIT_CLIENT_ID=your_client_id_here
   REDDIT_CLIENT_SECRET=your_client_secret_here
   REDDIT_USER_AGENT=SagarSetu/1.0
   ```

**What You Get:**
- ✅ Real-time Reddit posts
- ✅ Unlimited searches (rate limited to 60/minute)
- ✅ Access to post scores, comments, timestamps
- ✅ Clickable URLs to Reddit threads
- ✅ Search across 8+ Indian subreddits

---

### 2. NewsAPI.org (FREE - 100 requests/day)

**Why NewsAPI?**
- Real-time news from 80,000+ sources worldwide
- Covers Indian news: Times of India, The Hindu, NDTV, etc.
- 100 requests/day FREE tier
- Searches based on location + hazard type + description

**How to Get:**

1. **Go to NewsAPI:**
   ```
   https://newsapi.org/register
   ```

2. **Sign up** with email

3. **Verify email** and login

4. **Copy API Key** from dashboard

5. **Add to `.env` file:**
   ```env
   NEWS_API_KEY=your_newsapi_key_here
   ```

**What You Get:**
- ✅ Real-time news articles (last 7 days)
- ✅ 100 requests/day (enough for location-based searches)
- ✅ News from Indian sources: TOI, Hindu, NDTV, etc.
- ✅ Article titles, descriptions, images, URLs
- ✅ Sorted by publish date (newest first)

---

### 3. GNews.io (FREE - 100 requests/day)

**Why GNews?**
- Alternative/backup to NewsAPI
- 100 requests/day FREE
- Focuses on Google News aggregation
- Good Indian news coverage

**How to Get:**

1. **Go to GNews:**
   ```
   https://gnews.io/
   ```

2. **Click "Get API Key"**

3. **Sign up** with email

4. **Copy API Key** from dashboard

5. **Add to `.env` file:**
   ```env
   GNEWS_API_KEY=your_gnews_key_here
   ```

**What You Get:**
- ✅ 100 requests/day FREE
- ✅ Real-time Google News aggregation
- ✅ Works as backup if NewsAPI quota exhausted
- ✅ Article metadata and images

---

### 4. Twitter API v2 (OPTIONAL - 1,500 tweets/month FREE)

**Why Twitter?**
- Real-time updates from authorities, news agencies
- IMD (India Meteorological Department) tweets
- NDRF, disaster management handles

**How to Get:**

1. **Go to Twitter Developer Portal:**
   ```
   https://developer.twitter.com/en/portal/petition/essential/basic-info
   ```

2. **Apply for Essential Access** (FREE tier)

3. **Fill application:**
   - Name: SagarSetu Hazard Monitor
   - Use case: Ocean hazard monitoring
   - Description: Monitor social media for ocean hazards

4. **Wait for approval** (usually instant)

5. **Create app and get Bearer Token**

6. **Add to `.env` file:**
   ```env
   TWITTER_BEARER_TOKEN=your_bearer_token_here
   ```

**What You Get:**
- ✅ 1,500 tweets/month (50/day average)
- ✅ Real-time tweet search
- ✅ Access to IMD, NDRF, news agency tweets
- ✅ Tweet metadata: likes, retweets, timestamp

**Note:** Twitter is OPTIONAL. If not configured, the system uses free scraping methods.

---

## 🚀 Complete `.env` File Example

Create file: `d:\projects\sagarsetu\ocean_hazard_django\.env`

```env
# ============================================
# SOCIAL MEDIA & NEWS API KEYS
# ============================================

# Reddit API (FREE - RECOMMENDED)
REDDIT_CLIENT_ID=abc123XYZ456
REDDIT_CLIENT_SECRET=xyz789ABC-def456GHI
REDDIT_USER_AGENT=SagarSetu/1.0

# NewsAPI.org (FREE - 100 requests/day)
NEWS_API_KEY=1234567890abcdef1234567890abcdef

# GNews.io (FREE - 100 requests/day)
GNEWS_API_KEY=abcdef1234567890abcdef1234567890

# Twitter API v2 (OPTIONAL - 1,500 tweets/month)
TWITTER_BEARER_TOKEN=AAAAAAAAAAAAAAAAAAAAAA%2FAAAAAAAAAAA

# ============================================
# EXISTING KEYS (Keep these)
# ============================================

# YouTube (Not needed - we use free scraping)
# YOUTUBE_API_KEY=not_required

# Database, Twilio, etc.
# ... your existing keys ...
```

---

## 📊 How Real-Time Search Works

### When User Clicks Map Marker:

```
User clicks marker at Visakhapatnam (lat, lng)
    ↓
Modal opens → API call to /api/social-media/location-data/
    ↓
Backend finds nearby reports:
  - Report 1: "Cyclone alert in Visakhapatnam, heavy rainfall expected"
  - Report 2: "Flooding near RK Beach, water entering shops"
    ↓
Extract search parameters:
  - Location: "Visakhapatnam"
  - Hazard Type: "cyclone" (from report type)
  - Description: "heavy rainfall expected water entering shops"
    ↓
Search YouTube:
  Query: "Visakhapatnam cyclone heavy rainfall"
  Results: Real videos about Cyclone Montha in Vizag
    ↓
Search Reddit (PRAW):
  Subreddits: r/india, r/IndiaSpeaks, r/Climate
  Query: "Visakhapatnam cyclone heavy rainfall"
  Results: Recent posts from last 7 days
    ↓
Search NewsAPI:
  Query: "Visakhapatnam cyclone heavy rainfall (disaster OR alert OR emergency)"
  Results: Latest news articles from Times of India, NDTV, etc.
    ↓
Return combined data to modal:
  - 5 YouTube videos with real URLs
  - 5 Reddit posts with real URLs
  - 10 News articles with real URLs
    ↓
User sees REAL-TIME data in modal!
```

---

## 🧪 Testing Real-Time Data

### Step 1: Add API Keys

```bash
# Navigate to project
cd d:\projects\sagarsetu\ocean_hazard_django

# Create .env file (if not exists)
notepad .env

# Add Reddit keys (minimum)
REDDIT_CLIENT_ID=your_id
REDDIT_CLIENT_SECRET=your_secret
REDDIT_USER_AGENT=SagarSetu/1.0

# Add News keys (recommended)
NEWS_API_KEY=your_newsapi_key
GNEWS_API_KEY=your_gnews_key
```

### Step 2: Restart Server

```bash
d:\projects\sagarsetu\ocean_hazard_django\venv\Scripts\python.exe manage.py runserver
```

### Step 3: Test API

```bash
curl "http://127.0.0.1:8000/api/social-media/location-data/?lat=17.6868&lon=83.2185&location=VISAKHAPATNAM&radius=50"
```

### Step 4: Check Logs

Look for these messages in server console:

```
✅ Reddit PRAW initialized successfully
✅ Found 5 real Reddit posts for Visakhapatnam cyclone
✅ NewsAPI returned 8 articles
✅ Scraped 5 YouTube videos for Visakhapatnam cyclone
```

### Step 5: Test on Map

1. Open: http://127.0.0.1:8000/
2. Click hazard marker
3. Click "View Social Media, News & Reports"
4. Check Social Media tab:
   - YouTube videos should have REAL thumbnails
   - Reddit posts should show real usernames and scores
   - Click "View Discussion" → Opens real Reddit thread!
5. Check News tab:
   - Should show real news from Times of India, NDTV, etc.
   - Published dates should be recent (last 7 days)
   - Click "Read Full Article" → Opens real news article!

---

## 📈 Data Quality Comparison

| Feature | Without API Keys | With API Keys |
|---------|------------------|---------------|
| **YouTube** | Real videos (scrapetube) | Real videos (scrapetube) |
| **Reddit** | Limited (JSON API, rate limited) | ✅ **Real-time (PRAW, unlimited)** |
| **News** | Mock data | ✅ **Real news from 80K+ sources** |
| **Twitter** | Mock data | ✅ **Real tweets (1,500/month)** |
| **Search Quality** | Basic (location + hazard) | ✅ **Advanced (+ description keywords)** |
| **Update Frequency** | Static | ✅ **Real-time (live API calls)** |

---

## 🎯 Recommended Setup (Priority Order)

### Minimum (FREE):
1. ✅ **Reddit** - Most important for community discussions
   - Takes 5 minutes to set up
   - 100% free, unlimited

### Recommended (FREE):
1. ✅ **Reddit** - Community posts
2. ✅ **NewsAPI** - Real news (100/day)
3. ✅ **GNews** - Backup news (100/day)

### Complete (FREE):
1. ✅ **Reddit** - Community posts
2. ✅ **NewsAPI** - Real news
3. ✅ **GNews** - Backup news
4. ✅ **Twitter** - Real-time tweets (1,500/month)

---

## 🔍 Example Real-Time Search Results

### User clicks: Visakhapatnam marker
### Nearby report: "Cyclone Montha causing heavy rainfall"

**YouTube Results:**
```json
[
  {
    "title": "Cyclone Montha LIVE: 32 Flights Cancelled at Vizag",
    "url": "https://www.youtube.com/watch?v=wLfHte8Z978",
    "channel": "WION"
  }
]
```

**Reddit Results (with PRAW):**
```json
[
  {
    "title": "[URGENT] Cyclone Montha update - Vizag residents evacuating",
    "url": "https://reddit.com/r/india/comments/abc123",
    "subreddit": "india",
    "score": 542,
    "comments": 127,
    "author": "vizag_local"
  }
]
```

**News Results (with NewsAPI):**
```json
[
  {
    "title": "Cyclone Montha: Red Alert in Andhra Pradesh",
    "url": "https://timesofindia.indiatimes.com/...",
    "source": "Times of India",
    "published_at": "2025-12-09T10:30:00Z"
  }
]
```

---

## 🎊 Summary

### Without API Keys:
- ❌ Reddit: Limited (rate limited, fewer results)
- ❌ News: Mock/sample data
- ❌ Twitter: Mock/sample data
- ✅ YouTube: Real (free scraping)

### With API Keys:
- ✅ **Reddit: Real-time community posts**
- ✅ **News: Real articles from 80K+ sources**
- ✅ **Twitter: Real tweets from authorities**
- ✅ **YouTube: Real videos**
- ✅ **All searches use location + hazard + description**
- ✅ **100% real-time data**

---

## 🚀 Quick Start

```bash
# 1. Get Reddit API keys (5 minutes)
https://www.reddit.com/prefs/apps

# 2. Get NewsAPI key (2 minutes)
https://newsapi.org/register

# 3. Add to .env
REDDIT_CLIENT_ID=your_id
REDDIT_CLIENT_SECRET=your_secret
NEWS_API_KEY=your_key

# 4. Restart server
python manage.py runserver

# 5. Test on map - see REAL DATA! 🎉
```

---

Need help getting any API key? Let me know which one you want to set up first!
