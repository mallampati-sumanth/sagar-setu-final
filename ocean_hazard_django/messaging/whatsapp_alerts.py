"""
WhatsApp Alert System for Ocean Hazard Monitoring
Sends location-based alerts to users via WhatsApp
"""

from django.conf import settings
from django.utils import timezone
from twilio.rest import Client
from decimal import Decimal
import logging
from geopy.distance import distance
from .models import WhatsAppAlert

logger = logging.getLogger(__name__)


class WhatsAppAlertService:
    """Service for sending WhatsApp alerts to users based on location"""
    
    def __init__(self):
        """Initialize Twilio client"""
        if not hasattr(settings, 'TWILIO_ACCOUNT_SID') or not hasattr(settings, 'TWILIO_AUTH_TOKEN'):
            raise ValueError("Twilio credentials not configured in settings")
        
        self.client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        self.twilio_whatsapp_number = getattr(settings, 'TWILIO_WHATSAPP_NUMBER', 'whatsapp:+14155238886')
    
    def calculate_distance_km(self, lat1, lon1, lat2, lon2):
        """Calculate distance between two coordinates in kilometers"""
        try:
            coords_1 = (float(lat1), float(lon1))
            coords_2 = (float(lat2), float(lon2))
            return distance(coords_1, coords_2).km
        except Exception as e:
            logger.error(f"Error calculating distance: {e}")
            return None
    
    def is_location_within_radius(self, hazard_lat, hazard_lon, user_lat, user_lon, radius_km=50):
        """Check if user location is within alert radius of hazard"""
        dist = self.calculate_distance_km(hazard_lat, hazard_lon, user_lat, user_lon)
        if dist is None:
            return False
        return dist <= radius_km
    
    def format_alert_message(self, hazard_type, severity, location, description, distance_km=None):
        """Format alert message for WhatsApp"""
        severity_emoji = {
            'low': '🟢',
            'medium': '🟡',
            'high': '🔴',
            'critical': '🔴🔴'
        }
        
        emoji = severity_emoji.get(severity.lower(), '⚠️')
        
        message = f"""
{emoji} *OCEAN HAZARD ALERT*

*Hazard Type:* {hazard_type}
*Severity:* {severity.upper()}
*Location:* {location}

*Description:*
{description}
"""
        
        if distance_km is not None:
            message += f"\n*Distance from you:* ~{distance_km:.1f} km"
        
        message += "\n\n⚠️ Stay safe and follow official warnings!"
        
        return message.strip()
    
    def send_alert_to_user(self, user, hazard_type, severity, location, description, 
                          hazard_lat, hazard_lon, alert_radius_km=50):
        """Send WhatsApp alert to a single user if within alert radius"""
        try:
            # Check if user has phone number
            if not user.phone_number:
                logger.warning(f"User {user.username} has no phone number registered")
                return False
            
            # Check if user is within alert radius
            if not hasattr(user, 'location') or not user.location:
                logger.warning(f"User {user.username} has no location set")
                return False
            
            # Try to parse user location (format: "City, State")
            user_location_parts = user.location.split(',')
            if len(user_location_parts) < 2:
                logger.warning(f"Invalid location format for user {user.username}: {user.location}")
                return False
            
            # For now, we'll use a simplified approach - send to all users in the same state
            # In production, you'd want to geocode locations to get lat/lon
            user_state = user_location_parts[-1].strip().lower()
            hazard_state = location.split(',')[-1].strip().lower() if ',' in location else location.lower()
            
            # Check if user is in the same state (simple proximity check)
            if user_state != hazard_state:
                return False  # Skip users not in same state
            
            # Format phone number for WhatsApp (add country code if needed)
            phone = user.phone_number
            if not phone.startswith('+'):
                phone = '+91' + phone if phone.startswith('9') else '+91' + phone
            
            # Calculate distance if coordinates are available
            distance_km = None
            if hasattr(user, 'latitude') and hasattr(user, 'longitude'):
                distance_km = self.calculate_distance_km(
                    hazard_lat, hazard_lon,
                    user.latitude, user.longitude
                )
            
            # Format message
            message = self.format_alert_message(
                hazard_type, severity, location, description, distance_km
            )
            
            # Send WhatsApp message
            message_response = self.client.messages.create(
                from_=self.twilio_whatsapp_number,
                to=f'whatsapp:{phone}',
                body=message
            )
            
            # Log the alert
            WhatsAppAlert.objects.create(
                phone_number=phone,
                user=user,
                hazard_type=hazard_type,
                severity=severity,
                location=location,
                message=message,
                twilio_sid=message_response.sid,
                status='sent'
            )
            
            logger.info(f"✅ WhatsApp alert sent to {user.username} ({phone}) - SID: {message_response.sid}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error sending WhatsApp alert to {user.username}: {e}")
            
            # Log failed alert
            try:
                WhatsAppAlert.objects.create(
                    phone_number=user.phone_number,
                    user=user,
                    hazard_type=hazard_type,
                    severity=severity,
                    location=location,
                    message=str(e),
                    status='failed'
                )
            except:
                pass
            
            return False
    
    def send_alerts_to_nearby_users(self, hazard_type, severity, location, description,
                                   hazard_lat, hazard_lon, alert_radius_km=50):
        """Send alerts to all users near the hazard location"""
        from users.models import User
        
        sent_count = 0
        failed_count = 0
        
        # Get all active users
        users = User.objects.filter(is_active=True, status='active')
        
        logger.info(f"📢 Starting WhatsApp alert broadcast for {hazard_type} at {location}")
        logger.info(f"   Checking {users.count()} active users...")
        
        for user in users:
            try:
                if self.send_alert_to_user(
                    user, hazard_type, severity, location, description,
                    hazard_lat, hazard_lon, alert_radius_km
                ):
                    sent_count += 1
                else:
                    failed_count += 1
            except Exception as e:
                logger.error(f"Error processing user {user.username}: {e}")
                failed_count += 1
        
        logger.info(f"✅ Alert broadcast complete: {sent_count} sent, {failed_count} skipped")
        return {
            'sent': sent_count,
            'failed': failed_count,
            'total': users.count()
        }


def send_hazard_alert_via_whatsapp(report):
    """
    Trigger WhatsApp alerts when a hazard report is verified
    Call this from reports.signals or report approval view
    """
    try:
        alert_service = WhatsAppAlertService()
        
        result = alert_service.send_alerts_to_nearby_users(
            hazard_type=report.report_type,
            severity=report.severity,
            location=report.location,
            description=report.description,
            hazard_lat=Decimal(str(report.latitude)) if report.latitude else Decimal('0'),
            hazard_lon=Decimal(str(report.longitude)) if report.longitude else Decimal('0'),
            alert_radius_km=50
        )
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Error sending WhatsApp alerts for report {report.id}: {e}")
        return {
            'sent': 0,
            'failed': 0,
            'error': str(e)
        }
