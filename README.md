# Ocean Hazard Monitoring System

A comprehensive Django-based platform for monitoring coastal hazards with integrated Telegram bot for community reporting.

## Project Structure

```
ocean_hazard_django/
├── manage.py                    # Django management script
├── requirements.txt             # Python dependencies
├── .env                        # Environment variables (keep secure)
├── db.sqlite3                  # SQLite database
│
├── ocean_hazard_platform/      # Main Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── main/                       # Main application (homepage, dashboard)
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── migrations/
│
├── users/                      # User management
│   ├── models.py
│   ├── views.py
│   └── migrations/
│
├── sensors/                    # Sensor data management
│   ├── models.py
│   ├── views.py
│   └── migrations/
│
├── reports/                    # Hazard reports management
│   ├── models.py
│   ├── views.py
│   └── migrations/
│
├── analytics/                  # Analytics and dashboard
│   ├── models.py
│   ├── views.py
│   └── migrations/
│
├── chatbot/                    # Telegram bot integration
│   ├── models.py               # Bot users, image submissions
│   ├── views.py               # Analytics dashboard
│   ├── bot.py                 # Main bot logic
│   ├── utils.py               # Image processing utilities
│   ├── admin.py               # Django admin configuration
│   ├── management/commands/    # Bot management commands
│   │   ├── run_telegram_bot.py
│   │   └── setup_bot.py
│   └── migrations/
│
├── templates/                  # HTML templates
│   ├── main/
│   │   └── home.html          # Main dashboard with India map
│   └── chatbot/
│       └── analytics_dashboard.html
│
├── static/                     # Static files (CSS, JS, images)
│   ├── placeholder-logo.png
│   ├── placeholder-logo.svg
│   └── other static assets
│
├── media/                      # User uploaded files
│   └── telegram_images/        # Images from Telegram bot
│
├── logs/                       # Application logs
│   └── ocean_hazard.log
│
└── venv/                       # Python virtual environment
```

## Key Features

### 🌊 Ocean Hazard Dashboard
- Interactive India map with authentic geographical coordinates
- Real-time hazard monitoring and visualization
- Coastal zone analysis and reporting

### 🤖 Telegram Bot Integration
- User registration and approval system
- Geotagged image submissions from field users
- EXIF data extraction and GPS validation
- Admin analytics dashboard with maps and charts

### 📊 Analytics & Reporting
- Comprehensive admin dashboard
- Submission timeline and statistics
- Hazard type distribution analysis
- Geographic visualization of reports

### 🔐 Security & Access Control
- User authentication and authorization
- Admin approval workflow for bot users
- Secure API endpoints
- Role-based access control

## Quick Start

1. **Activate virtual environment:**
   ```bash
   cd ocean_hazard_django
   source venv/bin/activate  # Linux/Mac
   # or
   venv\Scripts\activate     # Windows
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run migrations:**
   ```bash
   python manage.py migrate
   ```

4. **Create superuser:**
   ```bash
   python manage.py createsuperuser
   ```

5. **Run development server:**
   ```bash
   python manage.py runserver 8001
   ```

6. **Access the application:**
   - Main Dashboard: http://127.0.0.1:8001/
   - Admin Panel: http://127.0.0.1:8001/admin/
   - Bot Analytics: http://127.0.0.1:8001/chatbot/analytics/

## Telegram Bot Setup

1. **Configure bot:**
   ```bash
   python manage.py setup_bot <BOT_TOKEN> <BOT_USERNAME>
   ```

2. **Run bot:**
   ```bash
   python manage.py run_telegram_bot
   ```

See `TELEGRAM_BOT_SETUP.md` for detailed setup instructions.

## Documentation

- `ADMIN_APPROVAL_GUIDE.md` - Admin workflow documentation
- `TELEGRAM_BOT_SETUP.md` - Comprehensive bot setup guide

## Technology Stack

- **Backend:** Django 5.2.6, Django REST Framework
- **Database:** SQLite (can be upgraded to PostgreSQL)
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap
- **Maps:** Leaflet.js with OpenStreetMap
- **Charts:** Chart.js
- **Telegram Bot:** python-telegram-bot
- **Image Processing:** Pillow, EXIF data extraction
- **Deployment:** Django WSGI compatible

## Clean Architecture

This project now contains only the essential files for the Ocean Hazard Monitoring System:
- ✅ All unnecessary Next.js/React files removed
- ✅ Node.js dependencies cleaned up
- ✅ Duplicate directories removed
- ✅ Python cache files cleaned
- ✅ Static assets properly organized
- ✅ Clean Django project structure maintained

## Next Steps

1. Configure environment variables in `.env`
2. Set up production database (PostgreSQL recommended)
3. Configure Telegram bot token
4. Deploy to production server
5. Set up monitoring and logging
6. Configure backup systems#
