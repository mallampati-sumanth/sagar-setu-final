# WhatsApp Alerts System - Complete Guide

## Overview
The WhatsApp Alerts System sends real-time location-based hazard alerts to users via WhatsApp. When a critical ocean hazard is reported and verified, nearby users automatically receive WhatsApp notifications.

## Features
✅ Location-based alert filtering (sends only to users within alert radius)
✅ Severity-level indicators with emojis
✅ Automatic message formatting with hazard details
✅ Twilio integration for reliable delivery
✅ Alert tracking and retry mechanism
✅ Admin dashboard to manage alerts

## Setup Instructions

### 1. Install Required Package
The `geopy` package is needed for distance calculations:

```bash
pip install geopy
```

Add to `requirements.txt`:
```
geopy==2.4.0
```

### 2. Configure Twilio WhatsApp Settings

Add these to your `.env` file:

```
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886  # Twilio's WhatsApp sandbox number
```

For production, get your own WhatsApp Business Account number from Twilio.

### 3. Update Django Settings

In `ocean_hazard_platform/settings.py`:

```python
# Twilio Configuration
TWILIO_ACCOUNT_SID = config('TWILIO_ACCOUNT_SID', default='')
TWILIO_AUTH_TOKEN = config('TWILIO_AUTH_TOKEN', default='')
TWILIO_WHATSAPP_NUMBER = config('TWILIO_WHATSAPP_NUMBER', default='whatsapp:+14155238886')
```

### 4. Database Migration

The migration has already been applied. If needed, manually run:

```bash
python manage.py migrate messaging
```

## Usage

### Method 1: Manual Command Line

Send alerts for a specific report:
```bash
python manage.py send_whatsapp_alerts --report-id RPT-123ABC
```

Send alerts for reports from last 24 hours:
```bash
python manage.py send_whatsapp_alerts --recent-hours 24
```

Filter by hazard type and location:
```bash
python manage.py send_whatsapp_alerts --hazard-type oil_spill --location Mumbai --severity high
```

### Method 2: Automatic Triggers

Create a signal handler to automatically send alerts when a report is verified:

```python
# In reports/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from reports.models import Report
from messaging.whatsapp_alerts import send_hazard_alert_via_whatsapp

@receiver(post_save, sender=Report)
def send_alert_on_verification(sender, instance, created, update_fields, **kwargs):
    """Send WhatsApp alerts when report is verified"""
    if update_fields and 'verified' in update_fields and instance.verified:
        send_hazard_alert_via_whatsapp(instance)

# In reports/apps.py
from django.apps import AppConfig

class ReportsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'reports'
    
    def ready(self):
        import reports.signals  # Import signals when app is ready
```

### Method 3: Admin Action

In the Django admin panel:
1. Go to Reports section
2. Select one or more verified reports
3. Use the "Send WhatsApp Alerts" action (if added)

## Alert Message Format

Alerts are formatted like this:

```
🔴 OCEAN HAZARD ALERT

Hazard Type: Oil Spill
Severity: HIGH
Location: Mumbai, Maharashtra

Description:
Major oil spill detected near Colaba coast. Immediate action required.

Distance from you: ~15.5 km

⚠️ Stay safe and follow official warnings!
```

## Admin Dashboard

Access WhatsApp alerts management:
1. Go to Django Admin → Messaging → WhatsApp Alerts
2. View sent alerts with status indicators
3. Retry failed alerts with one click
4. Filter by status, severity, or date
5. Download alert reports

### Alert Statuses
- 🟠 **Pending**: Awaiting sending
- 🔵 **Sent**: Successfully sent via Twilio
- 🟢 **Delivered**: Confirmed delivery by Twilio
- 🔷 **Read**: User opened the message
- 🔴 **Failed**: Failed to send

## API Integration

### Send alerts programmatically:

```python
from messaging.whatsapp_alerts import WhatsAppAlertService
from decimal import Decimal

service = WhatsAppAlertService()

result = service.send_alerts_to_nearby_users(
    hazard_type='Cyclone',
    severity='critical',
    location='Chennai, Tamil Nadu',
    description='Category 5 cyclone approaching coast',
    hazard_lat=Decimal('13.0827'),
    hazard_lon=Decimal('80.2707'),
    alert_radius_km=100
)

print(f"Sent: {result['sent']}, Skipped: {result['failed']}")
```

## Location-Based Filtering

Currently, the system filters users by state (simple approach):

```python
user_state = user.location.split(',')[-1].strip().lower()
hazard_state = location.split(',')[-1].strip().lower()

# Alert sent only if states match
if user_state == hazard_state:
    send_alert(user)
```

**For Production**: Implement proper geocoding:

```python
# Install: pip install geopy
from geopy.geocoders import Nominatim

def get_coordinates(location_name):
    """Get lat/lon from location name"""
    geolocator = Nominatim(user_agent="ocean_hazard")
    location = geolocator.geocode(location_name)
    return location.latitude, location.longitude

# Then use distance calculation:
distance_km = service.calculate_distance_km(
    hazard_lat, hazard_lon,
    user_lat, user_lon
)

if distance_km <= 50:  # Within 50 km
    send_alert(user)
```

## Database Schema

### WhatsAppAlert Model
```
- id (Primary Key)
- user (Foreign Key to User)
- phone_number (String)
- hazard_type (String)
- severity (Enum: low, medium, high, critical)
- location (String)
- description (Text)
- message (Text) - The actual WhatsApp message
- twilio_sid (String) - Unique ID from Twilio
- status (Enum: pending, sent, delivered, read, failed)
- sent_at (DateTime)
- delivered_at (DateTime, nullable)
- read_at (DateTime, nullable)
- error_message (Text, nullable)
- retry_count (Integer)
```

## Monitoring & Logging

Check logs for alert activity:

```bash
# View recent alerts
python manage.py shell
>>> from messaging.models import WhatsAppAlert
>>> WhatsAppAlert.objects.filter(status='sent').count()
>>> WhatsAppAlert.objects.filter(status='failed').recent(10)
```

## Error Handling

The system includes automatic retry logic:
- Failed alerts can be retried up to 3 times
- Error messages are logged for debugging
- Admin can manually retry via dashboard

## Webhook for Delivery Status (Optional)

Set up Twilio webhooks to track message delivery:

1. In Twilio Console: Messaging → Settings → Webhooks
2. Set Status Callback URL: `https://your-domain.com/webhooks/whatsapp/status/`
3. Create a webhook view in Django

```python
# In messaging/views.py
from django.views.decorators.http import csrf_exempt
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from messaging.models import WhatsAppAlert

@csrf_exempt
def whatsapp_status_callback(request):
    """Receive delivery status from Twilio"""
    message_sid = request.POST.get('MessageSid')
    status = request.POST.get('MessageStatus')  # delivered, read, failed
    
    try:
        alert = WhatsAppAlert.objects.get(twilio_sid=message_sid)
        
        if status == 'delivered':
            alert.mark_delivered()
        elif status == 'read':
            alert.mark_read()
        elif status == 'failed':
            alert.mark_failed(request.POST.get('ErrorMessage', ''))
    except WhatsAppAlert.DoesNotExist:
        pass
    
    return HttpResponse('OK')
```

## Testing

### Test with Twilio Sandbox

Twilio provides a free sandbox for testing. Join the sandbox:

1. Send WhatsApp message to Twilio number: **+1 415-523-8886**
2. Message: `join HELPFUL-SQUIRREL` (or sandbox code provided)
3. You'll receive a confirmation
4. Now test alerts by running the command

### Example Test Command

```bash
python manage.py send_whatsapp_alerts --hazard-type oil_spill --location Mumbai
```

## Production Checklist

- [ ] Get Twilio WhatsApp Business Account approval
- [ ] Update `TWILIO_WHATSAPP_NUMBER` in settings
- [ ] Implement proper geocoding for location-based filtering
- [ ] Set up webhook for delivery status tracking
- [ ] Configure alert radius (currently 50 km)
- [ ] Add email notifications as backup
- [ ] Test with real phone numbers
- [ ] Set up monitoring/alerts for failed messages
- [ ] Document user opt-in/opt-out process
- [ ] Legal compliance for messaging (GDPR, local laws)

## Troubleshooting

### No alerts sent?
1. Check Twilio credentials in `.env`
2. Verify users have phone numbers in correct format
3. Check user location format matches (City, State)
4. Review logs: `python manage.py send_whatsapp_alerts --recent-hours 1`

### Alerts marked as failed?
1. Check error_message field in admin
2. Verify phone numbers are in E.164 format (+91XXXXXXXXXX)
3. Confirm Twilio account has sufficient credits
4. Check rate limits (Twilio has request limits)

### Performance issues?
1. Use `--recent-hours` to limit alert scope
2. Implement batch processing for large numbers
3. Consider using Celery for async alerts
4. Add database indexes (already done)

## Future Enhancements

- [ ] SMS fallback if WhatsApp fails
- [ ] User preference management (opt-in/out)
- [ ] Frequency limiting to prevent alert fatigue
- [ ] Rich media alerts (with maps/images)
- [ ] Multi-language support
- [ ] Deep linking to report details
- [ ] Analytics dashboard for alert performance

## Support

For issues:
1. Check Django logs: `tail -f logs/django.log`
2. Check Twilio logs in admin
3. Review WhatsApp Alert records in admin
4. Contact Twilio support for platform issues
