# Telegram Chatbot Setup Guide

## Overview
The Ocean Hazard Monitoring Telegram Bot allows registered users to submit geotagged images of coastal hazards directly through Telegram. All submissions are processed and displayed in the admin analytics dashboard.

## Features
- 🤖 **User Registration**: Secure registration process with admin approval
- 📸 **Image Submissions**: Accept geotagged photos with descriptions
- 📍 **Location Processing**: Extract GPS data and reverse geocoding
- 🔍 **Image Analysis**: Basic hazard type detection and severity assessment
- 👨‍💼 **Admin Dashboard**: Comprehensive analytics with maps and charts
- 🔐 **Authentication**: Role-based access control
- 📊 **Analytics**: Real-time monitoring and reporting

## Prerequisites
1. Django project with PostgreSQL/SQLite database
2. Python 3.11+
3. Telegram Bot Token (from @BotFather)
4. Admin access to Django application

## Installation

### 1. Install Dependencies
```bash
cd ocean_hazard_django
pip install python-telegram-bot==20.6 pillow-heif==0.13.0 requests==2.31.0
```

### 2. Apply Database Migrations
```bash
python manage.py makemigrations chatbot
python manage.py migrate
```

### 3. Create Telegram Bot
1. Open Telegram and search for @BotFather
2. Send `/newbot` command
3. Follow instructions to create your bot
4. Save the bot token (format: `123456789:ABC-DEF1234ghIkl-zyx57W2v1u123ew11`)
5. Save the bot username (without @)

### 4. Configure Bot Settings
```bash
python manage.py setup_bot <BOT_TOKEN> <BOT_USERNAME> [--admin-chat-id CHAT_ID] [--daily-limit 10] [--max-size 10]
```

Example:
```bash
python manage.py setup_bot "123456789:ABC-DEF1234ghIkl-zyx57W2v1u123ew11" "ocean_hazard_bot" --admin-chat-id 123456789 --daily-limit 15 --max-size 20
```

### 5. Start the Bot
```bash
python manage.py run_telegram_bot
```

## Bot Configuration

### Settings (via Django Admin)
- **Registration Settings**: Control who can register
- **Submission Limits**: Daily limits per user
- **Image Requirements**: Size limits, location requirements
- **Auto-approval**: Automatic user approval
- **Notifications**: Admin notification settings

### User Management
1. Access Django admin: `/admin/`
2. Navigate to `Chatbot > Telegram Users`
3. Review and approve user registrations
4. Monitor user activity and submissions

## User Workflow

### For End Users:
1. **Registration**:
   - Start chat with bot: `/start`
   - Complete registration: `/register`
   - Select organization type
   - Wait for admin approval

2. **Submitting Reports**:
   - Ensure GPS is enabled on phone
   - Take photo of coastal hazard
   - Send photo to bot
   - Add description when prompted
   - Receive confirmation with submission ID

3. **Commands**:
   - `/start` - Welcome and status
   - `/help` - Detailed instructions
   - `/register` - Begin registration
   - `/status` - Check account status
   - `/mysubmissions` - View recent reports

### For Administrators:
1. **User Management**:
   - Review registrations in Django admin
   - Approve/reject user accounts
   - Monitor user activity

2. **Analytics Dashboard**:
   - Access: `/chatbot/analytics/`
   - View submission map
   - Monitor trends and statistics
   - Review flagged submissions

## Analytics Dashboard

### Features:
- 📊 **Real-time Statistics**: User counts, submissions, trends
- 🗺️ **Interactive Map**: View all submissions with location data
- 📈 **Timeline Charts**: Track submission patterns
- 🏷️ **Hazard Classification**: Distribution of hazard types
- 👥 **User Activity**: Most active contributors
- 🔍 **Detailed Views**: Individual submission analysis

### Access:
- URL: `http://localhost:8000/chatbot/analytics/`
- Requires: Staff user privileges
- Navigation: Available in top menu for staff users

## API Endpoints

### Analytics APIs:
- `GET /chatbot/api/submissions-map/` - Map data
- `GET /chatbot/api/submissions-timeline/` - Timeline data
- `GET /chatbot/api/user-activity/` - User activity stats

### Filters:
- `hazard_type`: Filter by hazard type
- `days`: Time range filter (7, 30, 90, 365)

## Security Features

### Authentication:
- User registration with admin approval
- Organization-based validation
- Phone number verification
- Session management

### Data Protection:
- Secure image storage
- GPS data encryption
- EXIF data sanitization
- Access control logs

### Validation:
- Image format validation
- Size limits enforcement
- Location data verification
- Content moderation flags

## Monitoring & Maintenance

### Bot Health:
- Monitor bot status via Django admin
- Check interaction logs
- Review error submissions
- Validate API connections

### Database Maintenance:
- Regular backup of submission data
- Clean up old interaction logs
- Monitor storage usage
- Archive processed submissions

### Performance:
- Monitor response times
- Track API usage
- Optimize image processing
- Scale based on user growth

## Troubleshooting

### Common Issues:

1. **Bot Not Responding**:
   - Check bot token validity
   - Verify network connectivity
   - Review Django logs
   - Restart bot process

2. **Image Upload Failures**:
   - Check file size limits
   - Verify MEDIA_ROOT settings
   - Test image processing pipeline
   - Review EXIF extraction

3. **Location Data Missing**:
   - Verify GPS requirements setting
   - Check user device settings
   - Test location extraction
   - Review reverse geocoding

4. **Analytics Not Loading**:
   - Check database connections
   - Verify API endpoints
   - Review JavaScript console
   - Test map initialization

### Log Files:
- Django logs: Check `logs/` directory
- Bot interactions: `ChatbotInteraction` model
- Error tracking: `ImageSubmission.processing_status = 'error'`

## Support

### Documentation:
- Django admin help text
- Bot command help (`/help`)
- API documentation (coming soon)
- Video tutorials (coming soon)

### Contact:
- Technical issues: Check Django admin logs
- User support: Bot `/help` command
- Feature requests: Create GitHub issues
- Security concerns: Contact administrators

## Development

### Adding Features:
1. Update models in `chatbot/models.py`
2. Create migrations: `python manage.py makemigrations chatbot`
3. Update bot handlers in `chatbot/bot.py`
4. Add admin interface in `chatbot/admin.py`
5. Update analytics views if needed

### Testing:
1. Create test bot with @BotFather
2. Use test token for development
3. Test with limited user group
4. Monitor analytics dashboard
5. Deploy to production after validation

---

**Note**: This bot handles sensitive location data and user information. Ensure proper security measures and compliance with local data protection regulations.