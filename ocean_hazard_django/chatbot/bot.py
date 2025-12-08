import logging
import os
import asyncio
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from io import BytesIO
import requests
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import json
import sys

# Add utils directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from utils.multilingual import get_translation

from telegram import Update, Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackQueryHandler, ContextTypes
from telegram.error import TelegramError

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone
from django.core.files.storage import default_storage

from .models import TelegramUser, ImageSubmission, ChatbotInteraction, BotConfiguration
from .utils import extract_exif_data, reverse_geocode, validate_image


logger = logging.getLogger(__name__)


class OceanHazardBot:
    """Main Telegram bot class for Ocean Hazard Monitoring"""
    
    def __init__(self):
        self.bot_config = None
        self.application = None
        self.bot = None
        self.load_config()
    
    def get_user_language(self, telegram_user):
        """Get user's preferred language, default to English"""
        if telegram_user and hasattr(telegram_user, 'preferred_language'):
            return telegram_user.preferred_language or 'en'
        return 'en'
    
    def t(self, key, lang='en'):
        """Translate a key to the specified language"""
        return get_translation(key, lang)
    
    def load_config(self):
        """Load bot configuration from database"""
        try:
            self.bot_config = BotConfiguration.objects.filter(is_active=True).first()
            if not self.bot_config:
                logger.error("No active bot configuration found")
                return False
            
            self.application = Application.builder().token(self.bot_config.bot_token).build()
            self.bot = self.application.bot
            self.setup_handlers()
            return True
        except Exception as e:
            logger.error(f"Failed to load bot configuration: {e}")
            return False
    
    def setup_handlers(self):
        """Setup bot command and message handlers"""
        # Command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("status", self.status_command))
        self.application.add_handler(CommandHandler("mysubmissions", self.my_submissions_command))
        self.application.add_handler(CommandHandler("language", self.language_command))
        
        # Message handlers - Document/File handler BEFORE Photo handler
        self.application.add_handler(MessageHandler(filters.Document.IMAGE, self.handle_photo))
        self.application.add_handler(MessageHandler(filters.PHOTO, self.handle_photo))
        self.application.add_handler(MessageHandler(filters.LOCATION, self.handle_location))
        self.application.add_handler(MessageHandler(filters.CONTACT, self.handle_contact))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text))
        
        # Callback query handler
        self.application.add_handler(CallbackQueryHandler(self.handle_callback_query))
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user = update.effective_user
        chat_id = update.effective_chat.id
        
        # Auto-create and approve user for immediate reporting
        telegram_user, created = await self.get_or_create_telegram_user(user)
        
        # Auto-approve new users for urgent reporting
        if created or telegram_user.registration_status != 'approved':
            from asgiref.sync import sync_to_async
            
            @sync_to_async
            def approve_user():
                telegram_user.registration_status = 'approved'
                telegram_user.is_approved = True
                telegram_user.organization = 'Public Reporter'
                telegram_user.save()
            
            await approve_user()
        
        daily_count = await self.get_daily_submissions_count(telegram_user)
        welcome_msg = (
            "🌊 Welcome to Ocean Hazard Monitoring Bot!\n\n"
            f"Hello {user.first_name}! Report coastal hazards instantly.\n\n"
            "🚨 URGENT REPORTING - NO REGISTRATION NEEDED!\n\n"
            "📸 How to Report:\n"
            "1. Take a photo of the hazard\n"
            "2. Send it to this bot\n"
            "3. Add location (GPS) and description\n"
            "4. Your report will be sent to authorities immediately!\n\n"
            f"Today's submissions: {daily_count}/{self.bot_config.daily_submission_limit}\n\n"
            "Type /help for more information."
        )
        
        await update.message.reply_text(welcome_msg)
        
        # Log interaction
        await self.log_interaction(telegram_user, 'registration', update.message.text, welcome_msg, update.message.message_id)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        user = update.effective_user
        telegram_user = await self.get_telegram_user(user)
        
        help_msg = (
            "🆘 Ocean Hazard Monitoring Bot Help\n\n"
            "🚨 URGENT REPORTING SYSTEM\n"
            "Report ocean hazards instantly - No registration required!\n\n"
            "📸 How to Report Hazards:\n"
            "1. Take a clear photo of the coastal hazard\n"
            "2. IMPORTANT: Send photo as FILE/DOCUMENT (not as photo)\n"
            "   - Tap 📎 attachment icon\n"
            "   - Select 'File' or 'Document'\n"
            "   - Choose your photo\n"
            "   This preserves GPS location data!\n"
            "3. OR send photo normally + tap 📍 to share location\n"
            "4. Add a brief description of what you see\n\n"
            "📋 Photo Requirements:\n"
            f"• Include GPS location data or share location\n"
            f"• Maximum size: {self.bot_config.max_image_size_mb}MB\n"
            "• Clear and relevant to coastal hazards\n\n"
            "⚡ Available Commands:\n"
            "• /start - Start reporting hazards\n"
            "• /status - Check your submission status\n"
            "• /mysubmissions - View your recent reports\n"
            "• /help - Show this help message\n\n"
            f"⏱ Daily Limit: {self.bot_config.daily_submission_limit} submissions\n\n"
            "🌊 Report Types:\n"
            "Cyclones • Tsunamis • Flooding • Erosion\n"
            "Pollution • Oil Spills • Algae Blooms\n\n"
            "Your reports help save lives! 🛟"
        )
        
        await update.message.reply_text(help_msg)
        
        if telegram_user:
            await self.log_interaction(telegram_user, 'help', update.message.text, help_msg, update.message.message_id)
    
    async def register_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /register command"""
        user = update.effective_user
        telegram_user = await self.get_telegram_user(user.id)
        
        if not self.bot_config.registration_open:
            await update.message.reply_text("❌ Registration is currently closed. Please try again later.")
            return
        
        if telegram_user and telegram_user.registration_status == 'approved':
            await update.message.reply_text("✅ You are already registered and approved!")
            return
        
        # Start registration process
        keyboard = [
            [InlineKeyboardButton("🏢 Government Organization", callback_data="reg_org_govt")],
            [InlineKeyboardButton("🏫 Research Institution", callback_data="reg_org_research")],
            [InlineKeyboardButton("🌊 NGO/Environmental Group", callback_data="reg_org_ngo")],
            [InlineKeyboardButton("👤 Individual Researcher", callback_data="reg_org_individual")],
            [InlineKeyboardButton("🚫 Cancel", callback_data="reg_cancel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        reg_msg = (
            f"📝 *Registration Process*\n\n"
            f"Welcome {user.first_name}! To register for Ocean Hazard Monitoring, please select your organization type:\n\n"
            f"This helps us verify your credentials and provide appropriate access levels."
        )
        
        await update.message.reply_text(reg_msg, reply_markup=reply_markup, parse_mode='Markdown')
        
        # Create or update user record
        if not telegram_user:
            telegram_user, _ = await self.get_or_create_telegram_user(user)
        
        await self.log_interaction(telegram_user, 'registration', update.message.text, reg_msg, update.message.message_id)
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command"""
        user = update.effective_user
        telegram_user = await self.get_telegram_user(user.id)
        
        if not telegram_user:
            # Auto-create user
            telegram_user, _ = await self.get_or_create_telegram_user(user)
            from asgiref.sync import sync_to_async
            
            @sync_to_async
            def approve_user():
                telegram_user.registration_status = 'approved'
                telegram_user.is_approved = True
                telegram_user.organization = 'Public Reporter'
                telegram_user.save()
            
            await approve_user()
        
        daily_count = await self.get_daily_submissions_count(telegram_user)
        
        status_msg = (
            "📊 Your Reporting Status\n\n"
            f"Name: {user.first_name} {user.last_name or ''}\n"
            f"Status: ✅ Active Reporter\n"
            f"Total Reports Submitted: {telegram_user.total_images_submitted}\n"
            f"Today's Submissions: {daily_count}/{self.bot_config.daily_submission_limit}\n"
        )
        
        if telegram_user.last_activity:
            status_msg += f"Last Activity: {telegram_user.last_activity.strftime('%Y-%m-%d %H:%M')}\n"
        
        status_msg += "\n🚨 You can report hazards immediately - no approval needed!"
        
        await update.message.reply_text(status_msg)
        await self.log_interaction(telegram_user, 'query', update.message.text, status_msg, update.message.message_id)
    
    async def my_submissions_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /mysubmissions command - show user's recent submissions"""
        user = update.effective_user
        telegram_user = await self.get_telegram_user(user.id)
        
        if not telegram_user:
            await update.message.reply_text("❌ You are not registered. Use /register to begin registration.")
            return
        
        # Get recent submissions
        try:
            from asgiref.sync import sync_to_async
            
            @sync_to_async
            def get_submissions():
                return list(ImageSubmission.objects.filter(
                    telegram_user=telegram_user
                ).order_by('-submission_time')[:10])
            
            submissions = await get_submissions()
            
            if not submissions:
                await update.message.reply_text(
                    "📭 You haven't submitted any reports yet.\n\n"
                    "Send a photo with location to create your first report!"
                )
                return
            
            msg = f"📊 Your Recent Submissions (Last {len(submissions)})\n\n"
            
            for i, sub in enumerate(submissions, 1):
                status_emoji = {
                    'received': '📥',
                    'processing': '⏳',
                    'completed': '✅',
                    'error': '❌'
                }.get(sub.processing_status, '❓')
                
                msg += f"{i}. {status_emoji} ID: {sub.id}\n"
                msg += f"   📅 {sub.submission_time.strftime('%Y-%m-%d %H:%M')}\n"
                
                if sub.user_prompt:
                    prompt = sub.user_prompt[:50] + "..." if len(sub.user_prompt) > 50 else sub.user_prompt
                    msg += f"   💬 {prompt}\n"
                
                if sub.latitude and sub.longitude:
                    msg += f"   📍 {sub.latitude:.4f}, {sub.longitude:.4f}\n"
                
                msg += f"   📊 Status: {sub.processing_status}\n\n"
            
            msg += f"Total submissions: {telegram_user.total_images_submitted}"
            
            await update.message.reply_text(msg)
            await self.log_interaction(telegram_user, 'query', update.message.text, msg, update.message.message_id)
            
        except Exception as e:
            logger.error(f"Error fetching submissions: {e}")
            await update.message.reply_text("❌ Error fetching your submissions. Please try again later.")
    
    async def language_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /language command - allow user to select preferred language"""
        user = update.effective_user
        telegram_user = await self.get_telegram_user(user.id)
        
        # Auto-create user if not exists
        if not telegram_user:
            telegram_user, _ = await self.get_or_create_telegram_user(user)
        
        # Create language selection keyboard
        keyboard = [
            [
                InlineKeyboardButton("English", callback_data="lang_en"),
                InlineKeyboardButton("हिंदी (Hindi)", callback_data="lang_hi"),
            ],
            [
                InlineKeyboardButton("తెలుగు (Telugu)", callback_data="lang_te"),
                InlineKeyboardButton("தமிழ் (Tamil)", callback_data="lang_ta"),
            ],
            [
                InlineKeyboardButton("বাংলা (Bengali)", callback_data="lang_bn"),
                InlineKeyboardButton("मराठी (Marathi)", callback_data="lang_mr"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        current_lang = self.get_user_language(telegram_user)
        lang_names = {
            'en': 'English',
            'hi': 'हिंदी',
            'te': 'తెలుగు',
            'ta': 'தமிழ்',
            'bn': 'বাংলা',
            'mr': 'मराठी',
        }
        
        msg = (
            "🌐 Select Your Language / अपनी भाषा चुनें\n\n"
            f"Current Language: {lang_names.get(current_lang, 'English')}\n\n"
            "Choose your preferred language for bot messages:"
        )
        
        await update.message.reply_text(msg, reply_markup=reply_markup)
    
    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle photo submissions"""
        user = update.effective_user
        telegram_user = await self.get_telegram_user(user.id)
        
        # Auto-create and approve user if not exists
        if not telegram_user:
            telegram_user, _ = await self.get_or_create_telegram_user(user)
            from asgiref.sync import sync_to_async
            
            @sync_to_async
            def approve_user():
                telegram_user.registration_status = 'approved'
                telegram_user.is_approved = True
                telegram_user.organization = 'Public Reporter'
                telegram_user.save()
            
            await approve_user()
        
        # Check daily limit
        daily_count = await self.get_daily_submissions_count(telegram_user)
        if daily_count >= self.bot_config.daily_submission_limit:
            await update.message.reply_text(f"❌ Daily submission limit reached ({self.bot_config.daily_submission_limit}). Try again tomorrow.")
            return
        
        # Process the photo
        try:
            # Try to get document (original file) first, fallback to photo (compressed)
            photo_bytes = None
            if update.message.document:
                logger.info("Receiving photo as document (original)")
                doc = update.message.document
                doc_file = await doc.get_file()
                photo_bytes = await doc_file.download_as_bytearray()
            else:
                logger.info("Receiving photo (compressed by Telegram)")
                photo = update.message.photo[-1]  # Get highest resolution
                photo_file = await photo.get_file()
                photo_bytes = await photo_file.download_as_bytearray()
            
            caption = update.message.caption or ""
            
            # Validate image
            if not await self.validate_image_submission(photo_bytes):
                await update.message.reply_text("❌ Invalid image. Please ensure image is clear and relevant to coastal hazards.")
                return
            
            # Extract location and EXIF data
            logger.info("Attempting to extract GPS data from image...")
            location_data = await self.extract_location_from_image(photo_bytes)
            exif_data = await self.extract_exif_data(photo_bytes)
            
            # Encourage location but don't require it for urgent reporting
            if not location_data:
                logger.warning("No GPS data found in image")
                await update.message.reply_text(
                    "⚠️ No GPS location detected in photo.\n\n"
                    "📍 SEND AS FILE: To preserve GPS data, send photo as 'File/Document' instead of 'Photo'\n\n"
                    "OR tap 📍 below to share your current location.\n\n"

                    "Continuing with submission..."
                )
            
            # Save image submission
            submission = await self.save_image_submission(
                telegram_user=telegram_user,
                photo_bytes=photo_bytes,
                caption=caption,
                location_data=location_data,
                exif_data=exif_data,
                message_id=update.message.message_id
            )
            
            # Success response
            success_msg = (
                "✅ Image Submitted Successfully!\n\n"
                f"📋 Submission ID: {submission.submission_id}\n"
                f"📅 Submitted: {submission.submission_time.strftime('%Y-%m-%d %H:%M')}\n"
            )
            
            if location_data:
                success_msg += f"📍 Location: {location_data.get('latitude'):.6f}, {location_data.get('longitude'):.6f}\n"
            
            success_msg += (
                f"📝 Description: {caption[:100]}{'...' if len(caption) > 100 else ''}\n\n"
                "🔄 Your submission is being processed and will be reviewed by our team.\n"
                f"📊 Today's submissions: {daily_count + 1}/{self.bot_config.daily_submission_limit}"
            )
            
            await update.message.reply_text(success_msg)
            
            # Update user activity
            telegram_user.last_activity = timezone.now()
            telegram_user.total_images_submitted += 1
            await telegram_user.asave()
            
            # Notify admins if configured
            if self.bot_config.admin_notification_chat_id:
                await self.notify_admin_new_submission(submission)
            
            await self.log_interaction(telegram_user, 'image_submission', f"Photo: {caption}", success_msg, update.message.message_id)
            
        except Exception as e:
            logger.error(f"Error processing photo submission: {e}")
            await update.message.reply_text("❌ Error processing your image. Please try again later.")
    
    async def handle_location(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle location messages"""
        user = update.effective_user
        telegram_user = await self.get_telegram_user(user.id)
        
        # Auto-create and approve user if not exists
        if not telegram_user:
            telegram_user, _ = await self.get_or_create_telegram_user(user)
            from asgiref.sync import sync_to_async
            
            @sync_to_async
            def approve_user():
                telegram_user.registration_status = 'approved'
                telegram_user.is_approved = True
                telegram_user.organization = 'Public Reporter'
                telegram_user.save()
            
            await approve_user()
        
        location = update.message.location
        msg = (
            "📍 Location Received\n\n"
            f"Latitude: {location.latitude:.6f}\n"
            f"Longitude: {location.longitude:.6f}\n\n"
            "📸 Send a photo with this location to create a hazard report!"
        )
        
        await update.message.reply_text(msg)
        await self.log_interaction(telegram_user, 'location', f"{location.latitude},{location.longitude}", msg, update.message.message_id)
    
    async def handle_contact(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle contact messages"""
        user = update.effective_user
        telegram_user = await self.get_telegram_user(user.id)
        
        # Auto-create user if not exists
        if not telegram_user:
            telegram_user, _ = await self.get_or_create_telegram_user(user)
        
        contact = update.message.contact
        msg = f"📞 Contact information received for {contact.first_name}. Thank you!"
        
        await update.message.reply_text(msg)
        await self.log_interaction(telegram_user, 'contact', contact.phone_number or 'N/A', msg, update.message.message_id)
    
    async def handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages with AI chatbot"""
        user = update.effective_user
        telegram_user = await self.get_telegram_user(user.id)
        
        # Auto-create user if not exists
        if not telegram_user:
            telegram_user, _ = await self.get_or_create_telegram_user(user)
        
        text = update.message.text
        
        # Get user's preferred language
        user_language = self.get_user_language(telegram_user)
        
        try:
            # Import AI chatbot
            from utils.ai_chatbot import get_chatbot_response
            from asgiref.sync import sync_to_async
            
            # Show typing indicator
            await update.message.chat.send_action(action="typing")
            
            # Get AI response asynchronously
            @sync_to_async
            def get_ai_response():
                return get_chatbot_response(text, language=user_language)
            
            ai_response = await get_ai_response()
            
            # Send AI response
            await update.message.reply_text(f"🤖 AI:\n\n{ai_response}")
            await self.log_interaction(telegram_user, 'text', text, ai_response, update.message.message_id)
            
        except Exception as e:
            logger.error(f"Error getting AI response: {e}")
            # Fallback message
            fallback_msg = (
                "💬 Message received!\n\n"
                "🚨 To report an ocean hazard urgently:\n"
                "📸 Send a photo with GPS location\n"
                "📍 Share your current location\n\n"
                "Type /help to see all available commands."
            )
            await update.message.reply_text(fallback_msg)
            await self.log_interaction(telegram_user, 'text', text, fallback_msg, update.message.message_id)
    
    async def handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        query = update.callback_query
        await query.answer()
        
        user = query.from_user
        data = query.data
        
        # Handle language selection
        if data.startswith("lang_"):
            lang_code = data.replace("lang_", "")
            telegram_user = await self.get_telegram_user(user.id)
            
            if telegram_user:
                from asgiref.sync import sync_to_async
                
                @sync_to_async
                def update_language():
                    telegram_user.preferred_language = lang_code
                    telegram_user.save()
                
                await update_language()
                
                lang_names = {
                    'en': 'English',
                    'hi': 'हिंदी',
                    'te': 'తెలుగు',
                    'ta': 'தமிழ்',
                    'bn': 'বাংলা',
                    'mr': 'मराठी',
                }
                
                success_messages = {
                    'en': f"✅ Language updated to {lang_names[lang_code]}!",
                    'hi': f"✅ भाषा {lang_names[lang_code]} में बदल गई!",
                    'te': f"✅ భాష {lang_names[lang_code]}కు మార్చబడింది!",
                    'ta': f"✅ மொழி {lang_names[lang_code]} ஆக மாற்றப்பட்டது!",
                    'bn': f"✅ ভাষা {lang_names[lang_code]} এ পরিবর্তিত হয়েছে!",
                    'mr': f"✅ भाषा {lang_names[lang_code]} मध्ये बदलली!",
                }
                
                await query.edit_message_text(success_messages.get(lang_code, success_messages['en']))
            return
        
        if data.startswith("reg_org_"):
            org_type = data.replace("reg_org_", "")
            if org_type == "cancel":
                await query.edit_message_text("❌ Registration cancelled.")
                return
            
            telegram_user = await self.get_telegram_user(user.id)
            if not telegram_user:
                telegram_user, _ = await self.get_or_create_telegram_user(user)
            
            # Update organization type
            org_mapping = {
                'govt': 'Government Organization',
                'research': 'Research Institution',
                'ngo': 'NGO/Environmental Group',
                'individual': 'Individual Researcher'
            }
            
            telegram_user.organization = org_mapping.get(org_type, 'Other')
            await telegram_user.asave()
            
            # Request contact information
            contact_msg = (
                f"📱 *Complete Registration*\n\n"
                f"Organization: {telegram_user.organization}\n\n"
                f"Please share your contact information by clicking the button below. "
                f"This helps us verify your identity and approve your registration."
            )
            
            keyboard = [[InlineKeyboardButton("📱 Share Contact", callback_data="share_contact")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(contact_msg, reply_markup=reply_markup, parse_mode='Markdown')
    
    # Utility methods
    async def get_telegram_user(self, telegram_id: int) -> Optional[TelegramUser]:
        """Get telegram user by ID"""
        try:
            return await TelegramUser.objects.aget(telegram_id=telegram_id)
        except TelegramUser.DoesNotExist:
            return None
    
    async def get_or_create_telegram_user(self, user) -> tuple[TelegramUser, bool]:
        """Get or create telegram user"""
        telegram_user, created = await TelegramUser.objects.aget_or_create(
            telegram_id=user.id,
            defaults={
                'telegram_username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name or '',
                'registration_status': 'pending'
            }
        )
        return telegram_user, created
    
    async def get_daily_submissions_count(self, telegram_user: TelegramUser) -> int:
        """Get today's submission count for user"""
        today = timezone.now().date()
        return await ImageSubmission.objects.filter(
            telegram_user=telegram_user,
            submission_time__date=today
        ).acount()
    
    async def log_interaction(self, telegram_user: TelegramUser, interaction_type: str, user_message: str, bot_response: str, message_id: int = None):
        """Log bot interaction"""
        try:
            await ChatbotInteraction.objects.acreate(
                telegram_user=telegram_user,
                interaction_type=interaction_type,
                user_message=user_message,
                bot_response=bot_response,
                telegram_message_id=message_id
            )
        except Exception as e:
            logger.error(f"Failed to log interaction: {e}")
    
    async def validate_image_submission(self, photo_bytes) -> bool:
        """Validate image submission"""
        try:
            # Check image size
            if len(photo_bytes) > self.bot_config.max_image_size_mb * 1024 * 1024:
                return False
            
            # Basic image validation (check if it's a valid image)
            from PIL import Image
            import io
            
            img = Image.open(io.BytesIO(photo_bytes))
            img.verify()
            
            return True
        except Exception as e:
            logger.error(f"Image validation error: {e}")
            return False
    
    async def extract_location_from_image(self, photo_bytes) -> dict:
        """Extract GPS location from image EXIF data"""
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS, GPSTAGS
            import io
            
            img = Image.open(io.BytesIO(photo_bytes))
            
            # Get EXIF data using modern method
            exif = img.getexif()
            
            if not exif:
                logger.warning("No EXIF data found in image")
                return None
            
            logger.info(f"EXIF data found with {len(exif)} tags")
            
            # Extract GPS IFD (Image File Directory)
            gps_ifd = exif.get_ifd(0x8825)  # 0x8825 is the GPS IFD tag
            
            if not gps_ifd:
                logger.warning("No GPS IFD found in EXIF data")
                return None
            
            # Parse GPS data
            gps_info = {}
            for tag, value in gps_ifd.items():
                tag_name = GPSTAGS.get(tag, tag)
                gps_info[tag_name] = value
            
            if not gps_info:
                logger.warning("No GPS info found in EXIF data")
                return None
            
            logger.info(f"GPS Info found: {gps_info}")
            
            # Convert GPS coordinates to decimal
            def convert_to_degrees(value):
                try:
                    # Handle both tuple and direct float values
                    if isinstance(value, (tuple, list)) and len(value) >= 3:
                        d, m, s = float(value[0]), float(value[1]), float(value[2])
                        return d + m / 60 + s / 3600
                    else:
                        return float(value)
                except:
                    return None
            
            lat = gps_info.get('GPSLatitude')
            lat_ref = gps_info.get('GPSLatitudeRef')
            lon = gps_info.get('GPSLongitude')
            lon_ref = gps_info.get('GPSLongitudeRef')
            
            if lat and lon:
                latitude = convert_to_degrees(lat)
                if latitude is None:
                    return None
                    
                if lat_ref == 'S':
                    latitude = -latitude
                
                longitude = convert_to_degrees(lon)
                if longitude is None:
                    return None
                    
                if lon_ref == 'W':
                    longitude = -longitude
                
                logger.info(f"Extracted coordinates: {latitude}, {longitude}")
                
                return {
                    'latitude': latitude,
                    'longitude': longitude,
                    'altitude': gps_info.get('GPSAltitude')
                }
            
            return None
        except Exception as e:
            logger.error(f"Error extracting location from image EXIF: {e}", exc_info=True)
            
            # Fallback: Try OCR to extract GPS text from image (for GPS Map Camera app)
            try:
                logger.info("Attempting OCR-based GPS extraction...")
                ocr_location = await self.extract_gps_from_ocr(photo_bytes)
                if ocr_location:
                    logger.info(f"OCR extracted location: {ocr_location}")
                    return ocr_location
            except Exception as ocr_error:
                logger.error(f"OCR GPS extraction failed: {ocr_error}")
            
            return None
    
    async def extract_gps_from_ocr(self, photo_bytes) -> dict:
        """Extract GPS coordinates from image text using OCR (for GPS Map Camera app)"""
        try:
            import re
            import cv2
            import numpy as np
            try:
                import pytesseract
                # Try common Tesseract installation paths on Windows
                possible_paths = [
                    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
                    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
                    r'C:\Users\LENOVO\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
                ]
                for path in possible_paths:
                    if os.path.exists(path):
                        pytesseract.pytesseract.tesseract_cmd = path
                        break
            except ImportError:
                logger.warning("pytesseract not installed, skipping OCR")
                return None
            
            # Convert bytes to numpy array
            nparr = np.frombuffer(photo_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Extract text from image using OCR
            text = pytesseract.image_to_string(img)
            logger.info(f"OCR extracted text: {text[:200]}...")
            
            # Pattern 1: "Lat 16.469172° Long 80.614833°"
            lat_long_pattern = r'Lat\s+([-+]?\d+\.\d+)°?\s+Long\s+([-+]?\d+\.\d+)°?'
            match = re.search(lat_long_pattern, text, re.IGNORECASE)
            
            if match:
                latitude = float(match.group(1))
                longitude = float(match.group(2))
                logger.info(f"OCR found coordinates: Lat {latitude}, Long {longitude}")
                return {
                    'latitude': latitude,
                    'longitude': longitude,
                    'source': 'ocr'
                }
            
            # Pattern 2: Look for coordinate pairs like "16.469172, 80.614833"
            coord_pattern = r'([-+]?\d+\.\d{4,})[,\s]+([-+]?\d+\.\d{4,})'
            matches = re.findall(coord_pattern, text)
            
            for lat_str, lon_str in matches:
                latitude = float(lat_str)
                longitude = float(lon_str)
                
                # Validate coordinates are reasonable (latitude: -90 to 90, longitude: -180 to 180)
                if -90 <= latitude <= 90 and -180 <= longitude <= 180:
                    logger.info(f"OCR found valid coordinates: {latitude}, {longitude}")
                    return {
                        'latitude': latitude,
                        'longitude': longitude,
                        'source': 'ocr'
                    }
            
            logger.warning("No valid GPS coordinates found in OCR text")
            return None
            
        except Exception as e:
            logger.error(f"Error in OCR GPS extraction: {e}", exc_info=True)
            return None
    
    async def extract_exif_data(self, photo_bytes) -> dict:
        """Extract EXIF metadata from image"""
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS
            import io
            
            img = Image.open(io.BytesIO(photo_bytes))
            exif = img._getexif()
            
            if not exif:
                return {}
            
            exif_data = {}
            for tag, value in exif.items():
                tag_name = TAGS.get(tag, tag)
                if tag_name not in ['GPSInfo', 'MakerNote']:  # Skip binary data
                    try:
                        exif_data[tag_name] = str(value)
                    except:
                        pass
            
            return exif_data
        except Exception as e:
            logger.error(f"Error extracting EXIF data: {e}")
            return {}
    
    async def save_image_submission(self, telegram_user, photo_bytes, caption, location_data, exif_data, message_id) -> ImageSubmission:
        """Save image submission to database"""
        # Create image file
        image_file = ContentFile(photo_bytes, name=f"submission_{timezone.now().strftime('%Y%m%d_%H%M%S')}.jpg")
        
        # Create submission record
        submission = await ImageSubmission.objects.acreate(
            telegram_user=telegram_user,
            image=image_file,
            user_prompt=caption,
            telegram_message_id=message_id,
            latitude=location_data.get('latitude') if location_data else None,
            longitude=location_data.get('longitude') if location_data else None,
            location_accuracy=location_data.get('accuracy') if location_data else None,
            exif_data=exif_data,
            processing_status='received'
        )
        
        return submission
    
    async def run_bot(self):
        """Run the bot"""
        if not self.application:
            logger.error("Bot not configured properly")
            return
        
        try:
            await self.application.initialize()
            await self.application.start()
            await self.application.updater.start_polling()
            logger.info("Ocean Hazard Bot started successfully")
            
            # Keep running
            await asyncio.sleep(float('inf'))
        except Exception as e:
            logger.error(f"Error running bot: {e}")
        finally:
            await self.application.stop()


# Global bot instance
ocean_bot = OceanHazardBot()