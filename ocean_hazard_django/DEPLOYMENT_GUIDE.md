# 🚀 Sagarsetu Deployment Guide - PythonAnywhere

## **Quick Start: Deploy in 30 Minutes**

### **Step 1: Create PythonAnywhere Account (5 min)**
1. Go to https://www.pythonanywhere.com/registration/register/beginner/
2. Create **FREE** account (Beginner plan - no credit card needed)
3. Verify your email
4. Login to your dashboard

---

### **Step 2: Upload Your Code (10 min)**

#### **Option A: Using Git (Recommended)**
1. Open **Bash Console** from PythonAnywhere dashboard
2. Run these commands:
```bash
git clone https://github.com/mallampati-sumanth/sagar-setu-final.git
cd sagar-setu-final
git checkout working-final-sagarsetu
cd ocean_hazard_django
```

#### **Option B: Manual Upload**
1. Click **"Files"** tab in PythonAnywhere dashboard
2. Create folder: `/home/yourusername/sagar-setu-final/ocean_hazard_django/`
3. Upload all files from `ocean_hazard_django/` folder
4. Upload `media/` and `static/` folders

---

### **Step 3: Setup Virtual Environment (5 min)**
In the **Bash Console**:
```bash
cd ~/sagar-setu-final/ocean_hazard_django
python3.10 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Note**: If `requirements.txt` fails, install one by one:
```bash
pip install Django==5.2.6 djangorestframework Pillow twilio python-telegram-bot google-generativeai deep-translator langdetect django-cors-headers python-decouple
```

---

### **Step 4: Configure Environment Variables (3 min)**

1. Create `.env` file in `/home/yourusername/sagar-setu-final/ocean_hazard_django/`:
```bash
nano .env
```

2. Add these settings (replace with your actual keys):
```env
SECRET_KEY=your-django-secret-key-here
DEBUG=False
ALLOWED_HOSTS=yourusername.pythonanywhere.com

# API Keys
GEMINI_API_KEY=your_gemini_api_key
HUGGINGFACE_TOKEN=your_huggingface_token
TELEGRAM_BOT_TOKEN=your_telegram_token
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_token
TWILIO_PHONE_NUMBER=your_twilio_number

# Database (SQLite - already configured)
DATABASE_URL=sqlite:///db.sqlite3
```

3. Save: `Ctrl+X` → `Y` → `Enter`

---

### **Step 5: Update Django Settings (2 min)**

In Bash Console:
```bash
nano ocean_hazard_platform/settings.py
```

Update `ALLOWED_HOSTS`:
```python
ALLOWED_HOSTS = ['yourusername.pythonanywhere.com', 'localhost', '127.0.0.1']

# Add this for static files
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
```

---

### **Step 6: Prepare Database & Static Files (3 min)**
```bash
source venv/bin/activate
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser  # Create admin account
```

---

### **Step 7: Configure Web App (5 min)**

1. Go to **"Web"** tab in PythonAnywhere dashboard
2. Click **"Add a new web app"**
3. Choose **"Manual configuration"** (not Django wizard)
4. Select **Python 3.10**

#### **Configure WSGI File:**
1. Click on **WSGI configuration file** link
2. Delete everything and paste:

```python
import os
import sys

# Add your project directory to the sys.path
path = '/home/yourusername/sagar-setu-final/ocean_hazard_django'
if path not in sys.path:
    sys.path.insert(0, path)

# Load environment variables
from dotenv import load_dotenv
project_folder = os.path.expanduser('~/sagar-setu-final/ocean_hazard_django')
load_dotenv(os.path.join(project_folder, '.env'))

# Set Django settings module
os.environ['DJANGO_SETTINGS_MODULE'] = 'ocean_hazard_platform.settings'

# Initialize Django WSGI application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

3. Replace `yourusername` with your actual PythonAnywhere username
4. Click **Save**

---

### **Step 8: Configure Static Files Mapping**

In the **Web** tab, scroll to **"Static files"** section:

| URL | Directory |
|-----|-----------|
| `/static/` | `/home/yourusername/sagar-setu-final/ocean_hazard_django/staticfiles/` |
| `/media/` | `/home/yourusername/sagar-setu-final/ocean_hazard_django/media/` |

---

### **Step 9: Set Virtual Environment Path**

In **Web** tab → **"Virtualenv"** section:
```
/home/yourusername/sagar-setu-final/ocean_hazard_django/venv
```

---

### **Step 10: Launch! 🎉**

1. Click **"Reload yourusername.pythonanywhere.com"** button (big green button)
2. Visit: `https://yourusername.pythonanywhere.com`
3. Admin panel: `https://yourusername.pythonanywhere.com/admin`

---

## **Post-Deployment Checklist**

### ✅ **Test These Features:**
- [ ] Homepage loads
- [ ] Admin login works (`/admin`)
- [ ] Voice reports upload
- [ ] Image classification
- [ ] Telegram bot webhooks (needs public URL)
- [ ] Twilio voice callbacks (needs public URL)

### 🔧 **Common Issues:**

#### **1. Static files not loading (CSS/JS missing)**
```bash
cd ~/sagar-setu-final/ocean_hazard_django
source venv/bin/activate
python manage.py collectstatic --noinput
```
Then reload web app.

#### **2. Database errors**
```bash
python manage.py migrate
```

#### **3. Permission errors on media files**
```bash
chmod -R 755 media/
```

#### **4. View error logs**
In PythonAnywhere dashboard:
- **Web** tab → **"Log files"** → `error.log`
- **Files** tab → `/var/log/yourusername.pythonanywhere.com.error.log`

---

## **Webhooks Configuration (Telegram + Twilio)**

After deployment, update webhook URLs:

### **Telegram Bot:**
```bash
curl -X POST "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook?url=https://yourusername.pythonanywhere.com/chatbot/webhook/"
```

### **Twilio Voice:**
1. Login to Twilio Console
2. Go to **Phone Numbers** → Your number
3. Set **Voice webhook**: `https://yourusername.pythonanywhere.com/reports/voice-callback/`

---

## **Upgrade Options**

### **Free Tier Limits:**
- 512MB storage
- 100MB database (SQLite)
- Daily quota: 100 seconds CPU time
- Good for testing & small projects

### **Paid Tiers (if needed later):**
- **Hacker Plan** ($5/month): More CPU, always-on tasks
- **Web Developer** ($12/month): Multiple apps, more bandwidth

---

## **Alternative: Railway.app (If PythonAnywhere doesn't work)**

### **Quick Railway Deployment:**
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Initialize
railway init

# Deploy
railway up
```

Railway automatically:
- Creates PostgreSQL database (need to update settings.py)
- Sets environment variables
- Provides HTTPS URL
- Auto-deploys on git push

---

## **Database Backup (Important!)**

### **Before deployment, backup your data:**
```bash
cd d:\projects\sagarsetu\ocean_hazard_django
python manage.py dumpdata > backup.json
```

### **After deployment, restore data:**
```bash
python manage.py loaddata backup.json
```

---

## **Need Help?**

**PythonAnywhere Help:** https://help.pythonanywhere.com/
**Django Deployment:** https://docs.djangoproject.com/en/5.2/howto/deployment/

**Your Project URLs (after deployment):**
- **Live Site**: https://yourusername.pythonanywhere.com
- **Admin Panel**: https://yourusername.pythonanywhere.com/admin
- **API Docs**: https://yourusername.pythonanywhere.com/api/

---

## **Security Checklist Before Going Live:**

1. ✅ Set `DEBUG = False` in `.env`
2. ✅ Use strong `SECRET_KEY`
3. ✅ Update `ALLOWED_HOSTS`
4. ✅ Enable HTTPS (automatic on PythonAnywhere)
5. ✅ Secure API keys in `.env` file
6. ✅ Don't commit `.env` to GitHub

---

**Good luck with deployment! 🚀**
