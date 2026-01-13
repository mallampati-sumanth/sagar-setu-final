from django.apps import AppConfig


class ChatbotConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'chatbot'
    verbose_name = 'Telegram Chatbot'
    
    def ready(self):
        # Import signal handlers
        try:
            import chatbot.signals
        except ImportError:
            pass