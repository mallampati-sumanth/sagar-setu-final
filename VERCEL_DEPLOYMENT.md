# Deploying SagarSetu to Vercel

## Prerequisites
- GitHub account with the repository pushed
- Vercel account (free tier works)
- All environment variables ready

## Step 1: Push Code to GitHub
✅ **COMPLETED** - Your code is now at: https://github.com/mallampati-sumanth/sagar-setu-final

## Step 2: Import Project to Vercel

1. Go to [Vercel](https://vercel.com)
2. Sign in with your GitHub account
3. Click **"Add New..."** → **"Project"**
4. Select **"mallampati-sumanth/sagar-setu-final"** from your GitHub repositories
5. Click **"Import"**

## Step 3: Configure Project Settings

### Framework Preset
- Select: **Other**

### Root Directory
- Set to: `ocean_hazard_django` (or leave as `.` if needed)

### Build Settings
- Build Command: `chmod +x build_files.sh && ./build_files.sh`
- Output Directory: Leave empty
- Install Command: `pip install -r requirements.txt`

## Step 4: Environment Variables

Add these environment variables in Vercel dashboard:

```
SECRET_KEY=your-django-secret-key
DEBUG=False
DATABASE_URL=your-database-url (if using external DB)
GOOGLE_GEMINI_API_KEY=your-gemini-api-key
HUGGINGFACE_API_KEY=your-huggingface-key
TELEGRAM_BOT_TOKEN=your-telegram-token
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-auth-token
```

## Step 5: Update Django Settings for Production

The settings need to be configured for Vercel deployment. The following changes are recommended:

1. **ALLOWED_HOSTS**: Add `.vercel.app` domains
2. **DATABASES**: Configure for serverless (use Vercel Postgres or external DB)
3. **STATIC_FILES**: Already configured with collectstatic
4. **MEDIA_FILES**: Use external storage (AWS S3, Cloudinary, etc.)

## Step 6: Deploy

1. Click **"Deploy"**
2. Wait for the build to complete
3. Your app will be live at: `https://your-project-name.vercel.app`

## Important Notes

⚠️ **Database Limitations**:
- SQLite doesn't work on Vercel (filesystem is read-only)
- You need to use:
  - Vercel Postgres (recommended)
  - External PostgreSQL (ElephantSQL, Supabase)
  - External MySQL

⚠️ **Media Files**:
- Local media storage doesn't work on Vercel
- Use external storage services:
  - AWS S3
  - Cloudinary
  - Vercel Blob Storage

⚠️ **Background Tasks**:
- Long-running processes won't work
- Use Vercel Cron Jobs or external task queues

## Alternative: Use Vercel for Frontend Only

Since this Django app has complex features (database, media files, background tasks), consider:

1. **Deploy Django Backend** to:
   - Railway.app (recommended)
   - Render.com
   - PythonAnywhere
   - DigitalOcean App Platform

2. **Deploy Static Frontend** to Vercel (if you separate the frontend)

## Next Steps After This Documentation

Would you like me to:
1. Help configure for Railway or Render instead? (Better for Django)
2. Continue with Vercel setup for a simplified version?
3. Set up external database and storage for Vercel?
