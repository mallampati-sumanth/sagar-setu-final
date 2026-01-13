# 🔑 Social Media Integration - Free API Keys Setup

## Overview
The system now scrapes **REAL social media posts** from YouTube, Reddit, and Twitter for each hazard location. All APIs have **FREE tiers**!

---

## 🎥 YouTube Data API v3 (FREE)

**Free Tier:** 10,000 units/day (100 searches/day)

### How to Get API Key:
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable "YouTube Data API v3"
4. Go to "Credentials" → "Create Credentials" → "API Key"
5. Copy the API key

### Add to `.env`:
```env
YOUTUBE_API_KEY=AIzaSyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
```

**Cost:** 100% FREE (10,000 units/day = ~100 searches)

---

## 🔴 Reddit API (100% FREE - No API Key Needed!)

**Free Tier:** Unlimited (using public JSON API)

### How it Works:
- Uses Reddit's public JSON API (`/r/subreddit/search.json`)
- No authentication needed for public posts
- No rate limits for reasonable use

**Setup:** Nothing needed! Works out of the box.

---

## 🐦 Twitter/X API v2 (FREE)

**Free Tier:** 1,500 tweets/month (Essential access)

### How to Get Bearer Token:
1. Go to [Twitter Developer Portal](https://developer.twitter.com/)
2. Sign up for "Free" tier
3. Create a new App
4. Go to "Keys and Tokens"
5. Generate "Bearer Token"

### Add to `.env`:
```env
TWITTER_BEARER_TOKEN=AAAAAAAAAAAAAAAAAAAAXXXXXXXXXXXXXXXXX
```

**Cost:** 100% FREE (1,500 tweets/month)

---

## 📰 News APIs (Optional)

### NewsAPI.org (FREE)
- **Free Tier:** 100 requests/day, 1-month old articles
- **Get Key:** [newsapi.org/register](https://newsapi.org/register)

```env
NEWS_API_KEY=your_newsapi_key_here
```

### GNews.io (FREE)
- **Free Tier:** 100 requests/day
- **Get Key:** [gnews.io](https://gnews.io/)

```env
GNEWS_API_KEY=your_gnews_key_here
```

---

## 🚀 Quick Setup

### 1. Create `.env` file in project root:

```env
# YouTube (FREE - 10,000 units/day)
YOUTUBE_API_KEY=AIzaSyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX

# Twitter (FREE - 1,500 tweets/month)
TWITTER_BEARER_TOKEN=AAAAAAAAAAAAAAAAAAAAXXXXXXXXXXXXXXXXX

# News APIs (Optional)
NEWS_API_KEY=your_newsapi_key
GNEWS_API_KEY=your_gnews_key

# Reddit - NO API KEY NEEDED! ✅
```

### 2. System Works WITHOUT API Keys!
- If no API keys provided, system shows **sample data**
- All features work in demo mode
- Add real API keys anytime to get live data

---

## 📊 What Gets Scraped

When user clicks a hazard location (e.g., "Mumbai flood"):

### YouTube:
- Recent videos about the hazard
- Video titles, descriptions, thumbnails
- Channel names, view counts
- Direct links to watch

### Reddit:
- Posts from r/india, r/worldnews, r/Climate
- Post titles, content, scores
- Author names, comment counts
- Direct links to discussions

### Twitter/X:
- Recent tweets mentioning location + hazard
- Tweet text, likes, retweets
- Author info, follower counts
- Direct links to tweets

### News:
- Latest news articles
- Headlines, descriptions
- Source publications
- Links to full articles

---

## 💰 Cost Breakdown

| Platform | Free Tier | Cost |
|----------|-----------|------|
| **YouTube** | 10,000 units/day | FREE |
| **Reddit** | Unlimited | FREE |
| **Twitter** | 1,500 tweets/month | FREE |
| **NewsAPI** | 100 requests/day | FREE |
| **GNews** | 100 requests/day | FREE |

**Total Cost: $0/month** 🎉

---

## 🎯 Features

✅ **Location-specific scraping** - Only shows posts about clicked location  
✅ **Hazard-type filtering** - Shows floods for flood reports, cyclones for cyclone reports  
✅ **Real-time data** - Fetches latest posts/videos  
✅ **Source attribution** - Shows where each post came from  
✅ **Direct links** - Click to view original content  
✅ **Beautiful UI** - Color-coded cards for each platform  
✅ **Fallback mode** - Works without API keys (sample data)  

---

## 🔧 Testing

1. **Without API keys:** System shows sample data
2. **Add YouTube key:** Get real YouTube videos
3. **Add Twitter key:** Get real tweets
4. **Reddit works always:** No key needed!

---

## 📝 Notes

- All APIs are from official sources
- No scraping violations (using official APIs)
- Respects rate limits automatically
- Caches results to minimize API calls
- Graceful fallback if API fails

---

## 🆘 Troubleshooting

### "No YouTube videos found"
- Check if YOUTUBE_API_KEY is set correctly
- Verify API key is enabled for YouTube Data API v3
- Check quota limits (10,000 units/day)

### "No Twitter posts"
- Verify TWITTER_BEARER_TOKEN is correct
- Check free tier limits (1,500/month)
- Ensure Essential access is activated

### "Reddit not working"
- Reddit should work without any setup
- If fails, check internet connection
- Reddit's JSON API is public (no auth needed)

---

## 🎉 Ready to Use!

The system is now fully integrated and ready to scrape real social media content. Just add the free API keys to your `.env` file and start seeing real YouTube videos, Reddit posts, and tweets about hazards in each location!
