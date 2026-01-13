# 🧪 Testing Social Media API

## Quick Test Guide

### 1️⃣ Test Current API (Mock Data)

```powershell
# From ocean_hazard_django directory
curl "http://127.0.0.1:8000/api/social-media/location-data/?lat=17.385&lon=78.4867&location=Visakhapatnam&radius=50" | ConvertFrom-Json | ConvertTo-Json -Depth 5
```

**What You'll See (Mock Data):**
```json
{
  "scraped_social_media": {
    "youtube_videos": [
      {
        "platform": "youtube",
        "video_id": "sample1",
        "title": "Debris Alert in Visakhapatnam - Live Coverage",
        "url": "#",  ← MOCK URL (not clickable)
        "channel": "News Live India"
      }
    ],
    "reddit_posts": [...],
    "twitter_posts": [...]
  }
}
```

### 2️⃣ Test After Adding API Keys

**Add to `.env` file:**
```env
YOUTUBE_API_KEY=YOUR_ACTUAL_KEY_HERE
```

**Restart server and test again:**
```powershell
curl "http://127.0.0.1:8000/api/social-media/location-data/?lat=17.385&lon=78.4867&location=Visakhapatnam&radius=50" | ConvertFrom-Json | ConvertTo-Json -Depth 5
```

**What You'll See (Real Data):**
```json
{
  "scraped_social_media": {
    "youtube_videos": [
      {
        "platform": "youtube",
        "video_id": "XYZ123abc",
        "title": "Cyclone Fengal Updates | Visakhapatnam Live Coverage",
        "url": "https://www.youtube.com/watch?v=XYZ123abc",  ← REAL URL
        "channel": "NDTV India",
        "thumbnail": "https://i.ytimg.com/vi/XYZ123abc/mqdefault.jpg",
        "published_at": "2025-12-09T08:30:00"
      }
    ]
  }
}
```

---

## 🔍 Verify Modal Behavior

### Without API Keys (Current):
1. Click map marker → Modal opens
2. Social Media tab shows **mock posts**
3. Click "Watch Video" button → Goes to `#` (nowhere)
4. Click "View Discussion" → Goes to `#` (nowhere)

### With API Keys (After Setup):
1. Click map marker → Modal opens
2. Social Media tab shows **real YouTube videos**
3. Click "Watch Video" → **Opens actual YouTube video** in new tab
4. Click "View Discussion" → **Opens actual Reddit thread** in new tab
5. Click "View Tweet" → **Opens actual Twitter post** in new tab

---

## 📊 Data Flow Diagram

```
User Clicks Map Marker (lat, lng, location)
         ↓
showLocationDetails(lat, lng, "Visakhapatnam")
         ↓
Fetch: /api/social-media/location-data/?lat=17.385&lon=78.4867&location=Visakhapatnam
         ↓
Backend: location_api.py
         ├─ Find nearby reports (haversine distance)
         ├─ Scrape YouTube (multi_scraper.youtube.search_videos)
         ├─ Scrape Reddit (multi_scraper.reddit.search_posts)
         ├─ Scrape Twitter (multi_scraper.twitter.search_tweets)
         └─ Fetch News (news_client.fetch_location_news)
         ↓
Return JSON with:
  - reports: [...hazard reports...]
  - scraped_social_media:
      - youtube_videos: [{url: "https://youtube.com/watch?v=XYZ"}, ...]
      - reddit_posts: [{url: "https://reddit.com/r/india/comments/ABC"}, ...]
      - twitter_posts: [{url: "https://twitter.com/user/status/123"}, ...]
         ↓
Frontend: location_details.js
         ├─ Display YouTube cards with thumbnails
         ├─ Display Reddit cards with scores
         └─ Display Twitter cards with engagement
         ↓
User Clicks "Watch Video" → window.open(url, '_blank')
         ↓
Browser opens YouTube video in new tab
```

---

## 🎯 Key Fields in Response

### YouTube Video Object:
```json
{
  "platform": "youtube",
  "video_id": "XYZ123",
  "title": "Video Title",
  "description": "Video description...",
  "channel": "Channel Name",
  "published_at": "2025-12-09T10:00:00",
  "thumbnail": "https://i.ytimg.com/vi/XYZ123/mqdefault.jpg",
  "url": "https://www.youtube.com/watch?v=XYZ123",  ← Click this
  "source": "YouTube",
  "location": "Visakhapatnam",
  "hazard_type": "debris"
}
```

### Reddit Post Object:
```json
{
  "platform": "reddit",
  "post_id": "abc123",
  "title": "Post Title",
  "text": "Post content...",
  "author": "username",
  "subreddit": "india",
  "score": 245,
  "comments": 89,
  "created_at": "2025-12-09T08:00:00",
  "url": "https://reddit.com/r/india/comments/abc123",  ← Click this
  "source": "Reddit"
}
```

### Twitter Post Object:
```json
{
  "platform": "twitter",
  "tweet_id": "123456789",
  "text": "Tweet text...",
  "author": "username",
  "author_name": "Display Name",
  "followers": 125000,
  "likes": 340,
  "retweets": 156,
  "replies": 45,
  "created_at": "2025-12-09T11:00:00",
  "url": "https://twitter.com/username/status/123456789",  ← Click this
  "source": "Twitter/X"
}
```

---

## 🛠️ How Clicking Works (Frontend)

### YouTube Card HTML:
```html
<a href="https://www.youtube.com/watch?v=XYZ123" target="_blank" 
   style="display: block; margin-top: 10px; padding: 8px; 
          background: #FF0000; color: white; text-align: center; 
          border-radius: 6px; text-decoration: none; font-weight: 600;">
    <i class="fab fa-youtube"></i> Watch Video
</a>
```

**When clicked:** Opens YouTube video in new browser tab

### Reddit Card HTML:
```html
<a href="https://reddit.com/r/india/comments/abc123" target="_blank"
   style="display: block; margin-top: 10px; padding: 8px; 
          background: #FF4500; color: white; text-align: center; 
          border-radius: 6px; text-decoration: none; font-weight: 600;">
    <i class="fab fa-reddit"></i> View Discussion
</a>
```

**When clicked:** Opens Reddit thread in new browser tab

### Twitter Card HTML:
```html
<a href="https://twitter.com/user/status/123456789" target="_blank"
   style="display: block; margin-top: 10px; padding: 8px; 
          background: #1DA1F2; color: white; text-align: center; 
          border-radius: 6px; text-decoration: none; font-weight: 600;">
    <i class="fab fa-twitter"></i> View Tweet
</a>
```

**When clicked:** Opens Twitter post in new browser tab

---

## 🔧 Debugging Tips

### Check if URL is real or mock:
```javascript
// Open browser console (F12) on map page
// After clicking marker and viewing modal:

// Check YouTube URLs
console.log(data.scraped_social_media.youtube_videos.map(v => v.url));
// Mock: ["#", "#", "#"]
// Real: ["https://www.youtube.com/watch?v=XYZ", "https://www.youtube.com/watch?v=ABC", ...]

// Check Reddit URLs
console.log(data.scraped_social_media.reddit_posts.map(p => p.url));
// Mock: ["#", "#"]
// Real: ["https://reddit.com/r/india/comments/abc123", ...]

// Check Twitter URLs
console.log(data.scraped_social_media.twitter_posts.map(t => t.url));
// Mock: ["#", "#"]
// Real: ["https://twitter.com/user/status/123456789", ...]
```

### Test single scraper:
```python
# Django shell
python manage.py shell

>>> from social_media.scrapers import YouTubeScraper
>>> scraper = YouTubeScraper()
>>> videos = scraper.search_videos('Visakhapatnam', 'cyclone', max_results=5)
>>> print(videos[0]['url'])  # Should show YouTube URL or "#"
>>> print(videos[0]['title'])  # Should show video title
```

---

## ✅ Success Checklist

- [ ] API returns JSON with `scraped_social_media` field
- [ ] YouTube videos have `url` field
- [ ] Reddit posts have `url` field
- [ ] Twitter posts have `url` field
- [ ] Modal displays Social Media tab
- [ ] YouTube cards show thumbnails
- [ ] Reddit cards show scores/comments
- [ ] Twitter cards show likes/retweets
- [ ] Clicking "Watch Video" opens new tab
- [ ] Clicking "View Discussion" opens new tab
- [ ] Clicking "View Tweet" opens new tab

### Current Status (Without API Keys):
✅ API returns data
✅ Modal displays correctly
✅ Cards are formatted properly
⚠️ URLs are "#" (mock data)
❌ Clicking doesn't open real sources

### After Adding API Keys:
✅ API returns real scraped data
✅ URLs are actual YouTube/Reddit/Twitter links
✅ Clicking opens original source in new tab

---

## 🚀 Next Steps

1. **Get YouTube API Key** (free, 10,000 queries/day)
   - Go to: https://console.cloud.google.com/
   - Enable YouTube Data API v3
   - Create API key

2. **Add to `.env`:**
   ```env
   YOUTUBE_API_KEY=AIzaSyXXXXXXXXXXXXXXXXXXXXXXXXXXX
   ```

3. **Restart server:**
   ```powershell
   cd d:\projects\sagarsetu\ocean_hazard_django
   .\venv\Scripts\python.exe manage.py runserver
   ```

4. **Test API:**
   ```powershell
   curl "http://127.0.0.1:8000/api/social-media/location-data/?lat=17.385&lon=78.4867&location=Visakhapatnam&radius=50"
   ```

5. **Check response:** URLs should be `https://www.youtube.com/...` instead of `#`

6. **Test modal:** Click map marker → Social Media tab → Click "Watch Video"

7. **Should open:** Real YouTube video in new tab! 🎉

---

Need help? Check `SOCIAL_MEDIA_SCRAPING_SETUP.md` for complete setup guide!
