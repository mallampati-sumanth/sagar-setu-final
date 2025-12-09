# PythonAnywhere Web App Configuration Checklist

## After running the Bash console commands, configure your Web App:

### 1. Create Web App
- Go to: **Web** tab in PythonAnywhere dashboard
- Click: **Add a new web app**
- Choose: **Manual configuration** (NOT "Django")
- Select: **Python 3.10**

---

### 2. Configure WSGI File

Click on the **WSGI configuration file** link (should be like `/var/www/yourusername_pythonanywhere_com_wsgi.py`)

**Delete everything** in that file and paste this (replace `yourusername` with your actual username):

```python
import os
import sys

# Replace 'yourusername' with your PythonAnywhere username
path = '/home/yourusername/sagar-setu-final/ocean_hazard_django'

if path not in sys.path:
    sys.path.insert(0, path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'ocean_hazard_platform.settings'

from pathlib import Path
env_path = Path(path) / '.env'
if env_path.exists():
    from dotenv import load_dotenv
    load_dotenv(env_path)

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Click **Save**

---

### 3. Set Virtual Environment Path

In the **Web** tab, find **Virtualenv** section:

Enter this path (replace `yourusername`):
```
/home/yourusername/sagar-setu-final/ocean_hazard_django/venv
```

---

### 4. Configure Static Files

In the **Web** tab, scroll to **Static files** section:

Click **Enter URL** and **Enter path** for each:

| URL | Directory |
|-----|-----------|
| `/static/` | `/home/yourusername/sagar-setu-final/ocean_hazard_django/staticfiles` |
| `/media/` | `/home/yourusername/sagar-setu-final/ocean_hazard_django/media` |

---

### 5. Create .env File

In the **Files** tab or Bash console:

```bash
cd ~/sagar-setu-final/ocean_hazard_django
nano .env
```

Paste this (replace with your actual values):

```env
SECRET_KEY=django-insecure-CHANGE-THIS-TO-RANDOM-STRING
DEBUG=False
ALLOWED_HOSTS=yourusername.pythonanywhere.com,localhost

GEMINI_API_KEY=your_gemini_api_key
HUGGINGFACE_TOKEN=your_huggingface_token
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_token
TWILIO_PHONE_NUMBER=your_twilio_number
```

Save: `Ctrl+X` → `Y` → `Enter`

---

### 6. Update settings.py ALLOWED_HOSTS

```bash
nano ocean_hazard_platform/settings.py
```

Find `ALLOWED_HOSTS` and update:
```python
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost').split(',')
```

Or simply add your domain:
```python
ALLOWED_HOSTS = ['yourusername.pythonanywhere.com', 'localhost', '127.0.0.1']
```

---

### 7. Set File Permissions

```bash
chmod -R 755 media/
chmod -R 755 staticfiles/
```

---

### 8. Install python-dotenv (if not already)

```bash
source venv/bin/activate
pip install python-dotenv
```

---

### 9. Reload Web App

In the **Web** tab:
- Click the big green **Reload** button

---

### 10. Test Your Site! 🎉

Visit: `https://yourusername.pythonanywhere.com`

Admin: `https://yourusername.pythonanywhere.com/admin`

---

## Troubleshooting

### If you see errors:

1. **Check error log**:
   - Web tab → Log files → error.log

2. **Common fixes**:
```bash
cd ~/sagar-setu-final/ocean_hazard_django
source venv/bin/activate
python manage.py migrate
python manage.py collectstatic --noinput
```

3. **Reload web app** after any changes

---

## Update Webhooks (After Site is Live)

### Telegram Bot:
```bash
curl -X POST "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook?url=https://yourusername.pythonanywhere.com/chatbot/webhook/"
```

### Twilio Voice:
- Go to Twilio Console → Phone Numbers
- Set webhook: `https://yourusername.pythonanywhere.com/reports/voice-callback/`

---

**Your site should now be live!** 🚀
