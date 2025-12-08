"""
Django signals for Community Validation and Report Management
Auto-creates validation when new report is submitted
Handles cascade deletions and real-time updates
"""

from django.db.models.signals import post_save, post_delete, pre_delete
from django.dispatch import receiver
from .models import Report, ReportImage
from .models_community_validation import CommunityValidation
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Report)
def create_community_validation(sender, instance, created, **kwargs):
    """
    Automatically create CommunityValidation when a new report is created
    Only for citizen-submitted reports (not sensor or official reports)
    """
    if created and instance.reporter_type == 'citizen':
        # Create validation with 1-hour window and 5km radius
        CommunityValidation.objects.create(
            report=instance,
            validation_duration_hours=1,
            validation_radius_km=5.0,
            is_validation_active=True
        )


@receiver(pre_delete, sender=Report)
def report_pre_delete(sender, instance, **kwargs):
    """
    Clean up related data before report deletion
    This ensures cascade deletion even if on_delete is SET_NULL
    """
    report_id = instance.id
    logger.info(f"🗑️ Pre-delete cleanup for Report {report_id}")
    
    try:
        # Delete related community validations
        if hasattr(instance, 'community_validation'):
            try:
                validation = instance.community_validation
                logger.info(f"Deleting community validation for report {report_id}")
                validation.delete()
            except Exception as e:
                logger.warning(f"Could not delete community validation: {e}")
        
        # Delete related rewards/transactions
        try:
            from rewards.models import RewardTransaction
            transactions = RewardTransaction.objects.filter(report=instance)
            count = transactions.count()
            if count > 0:
                logger.info(f"Deleting {count} reward transaction(s) for report {report_id}")
                transactions.delete()
        except Exception as e:
            logger.warning(f"Could not delete reward transactions: {e}")
        
        # Delete related messages/alerts
        try:
            from messaging.models import Message
            messages = Message.objects.filter(report=instance)
            count = messages.count()
            if count > 0:
                logger.info(f"Deleting {count} message(s) for report {report_id}")
                messages.delete()
        except Exception as e:
            logger.warning(f"Could not delete messages: {e}")
        
        # Delete gamification records
        try:
            from gamification.models import UserBadge
            badges = UserBadge.objects.filter(related_report=instance)
            count = badges.count()
            if count > 0:
                logger.info(f"Removing {count} badge(s) related to report {report_id}")
                badges.delete()
        except Exception as e:
            logger.warning(f"Could not delete badges: {e}")
        
        logger.info(f"✅ Pre-delete cleanup completed for Report {report_id}")
        
    except Exception as e:
        logger.error(f"❌ Error during pre-delete cleanup: {e}")


@receiver(post_delete, sender=Report)
def report_post_delete(sender, instance, **kwargs):
    """
    Handle post-deletion tasks
    This signals to broadcast deletion to connected clients
    """
    report_id = instance.id
    logger.info(f"📡 Broadcasting deletion of Report {report_id}")
    
    try:
        # Broadcast deletion event for real-time map updates
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync
        
        channel_layer = get_channel_layer()
        if channel_layer:
            # Broadcast to all connected websocket clients
            async_to_sync(channel_layer.group_send)(
                "map_updates",
                {
                    "type": "report_deleted",
                    "report_id": report_id,
                    "message": f"Report {report_id} has been deleted"
                }
            )
            logger.info(f"✅ Broadcast sent for deleted report {report_id}")
    except ImportError:
        # Channels not installed, skip websocket broadcast
        logger.warning("Channels not available, skipping websocket broadcast")
    except Exception as e:
        logger.error(f"Error broadcasting deletion: {e}")
    
    logger.info(f"🗑️ Report {report_id} successfully deleted from system")


@receiver(pre_delete, sender=ReportImage)
def cleanup_image_file(sender, instance, **kwargs):
    """
    Delete physical image files when ReportImage is deleted
    """
    try:
        if instance.image and instance.image.name:
            import os
            from django.conf import settings
            
            file_path = os.path.join(settings.MEDIA_ROOT, instance.image.name)
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"🗑️ Deleted image file: {instance.image.name}")
    except Exception as e:
        logger.warning(f"Could not delete image file: {e}")
