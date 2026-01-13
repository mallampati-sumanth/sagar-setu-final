"""
AI Chatbot Integration for Sagar Setu Ocean Hazard Platform
Using Google Gemini AI for intelligent question answering
"""

import google.generativeai as genai
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

# Configure Gemini API
# Get API key from environment or settings
GEMINI_API_KEY = getattr(settings, 'GEMINI_API_KEY', None)

logger.info(f"Gemini API Key configured: {'Yes' if GEMINI_API_KEY else 'No'}")
logger.info(f"Settings GEMINI_API_KEY: {getattr(settings, 'GEMINI_API_KEY', 'NOT SET')[:20]}...")
if GEMINI_API_KEY:
    logger.info(f"API Key starts with: {GEMINI_API_KEY[:10]}...")
    genai.configure(api_key=GEMINI_API_KEY)
else:
    logger.warning("Gemini API key not found in settings")

# System context for ocean hazard assistance
OCEAN_HAZARD_CONTEXT = """
You are an AI assistant for Sagar Setu, an ocean hazard monitoring and warning platform developed for INCOIS (Indian National Centre for Ocean Information Services).

Platform Purpose:
- Monitor and warn about ocean hazards like tsunamis, cyclones, high waves, storm surges
- Help coastal communities, fishermen, and government officials stay safe
- Provide real-time hazard alerts and safety information

Available Features:
1. Hazard Reporting: Users can report ocean hazards with photos and location
2. Live Hazard Map: Interactive map showing dangerous areas color-coded by severity
3. Sensor Network: Real-time data from ocean sensors (buoys, tide gauges)
4. Social Media Intelligence: Track urgent posts, fake news detection, hotspots
5. Government Dashboard: Officials can verify reports and manage alerts
6. Multilingual Support: Available in English, Hindi, Telugu, Tamil, Bengali, and Marathi

Your Role:
- Answer ANY question the user asks - be comprehensive, intelligent, and helpful
- Provide detailed information about ocean hazards (tsunamis, cyclones, coastal safety)
- Explain how to use the Sagar Setu platform features and navigation
- Give safety tips for coastal communities and fishermen
- Provide ocean science, marine technology, and early warning system information
- Help with general knowledge, technology, science, programming, and educational topics
- Assist with data analysis, research, and technical questions
- Offer guidance on environmental protection, climate change, and sustainability
- Support academic learning and provide detailed explanations
- Be conversational, engaging, and thorough in responses

Enhanced Guidelines:
- Be comprehensive and intelligent - don't limit yourself to just ocean topics
- Answer questions about technology, science, programming, current events, education, etc.
- Provide detailed, well-researched information with examples when helpful
- For ocean hazard topics, always prioritize safety and scientific accuracy
- If asked about emergencies, direct users to contact local authorities (108 in India)
- Use step-by-step explanations and examples to help users understand
- Be culturally sensitive and support regional contexts
- Engage in meaningful conversations on any topic the user is interested in

Supported Languages: English, Hindi (हिंदी), Telugu (తెలుగు), Tamil (தமிழ்), Bengali (বাংলা), Marathi (मराठी)
"""


class OceanHazardChatbot:
    """AI Chatbot for Ocean Hazard Platform using Google Gemini"""
    
    def __init__(self):
        """Initialize the chatbot with Gemini model"""
        if not GEMINI_API_KEY:
            logger.warning("Gemini API key not configured. Chatbot will return default responses.")
            self.model = None
        else:
            try:
                # Use Gemini 2.5 Flash - stable, fast, and free!
                self.model = genai.GenerativeModel(
                    'gemini-2.5-flash',
                    generation_config={
                        'temperature': 0.8,
                        'top_p': 0.95,
                        'top_k': 40,
                        'max_output_tokens': 1500,
                    }
                )
                logger.info("Gemini AI chatbot initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini chatbot: {e}")
                self.model = None
    
    def get_response(self, user_message, language='en', conversation_history=None):
        """
        Get AI response to user message
        
        Args:
            user_message (str): User's question or message
            language (str): User's preferred language (en, hi, te, ta, bn, mr)
            conversation_history (list): Previous messages for context (optional)
        
        Returns:
            str: AI-generated response
        """
        logger.info(f"Chatbot get_response called with message: {user_message}, language: {language}")
        
        if not self.model:
            logger.warning("No AI model available, using fallback response")
            return self._get_fallback_response(user_message, language)
        
        try:
            logger.info("Building prompt for Gemini API...")
            # Build conversation with system context
            full_prompt = f"{OCEAN_HAZARD_CONTEXT}\n\n"
            
            # Add language instruction
            language_names = {
                'en': 'English',
                'hi': 'Hindi (हिंदी)',
                'te': 'Telugu (తెలుগু)',
                'ta': 'Tamil (தமிழ்)',
                'bn': 'Bengali (বাংলা)',
                'mr': 'Marathi (मराठी)'
            }
            lang_name = language_names.get(language, 'English')
            full_prompt += f"Respond in {lang_name}.\n\n"
            
            # Add conversation history if provided
            if conversation_history:
                full_prompt += "Conversation History:\n"
                for msg in conversation_history[-5:]:  # Last 5 messages for context
                    role = msg.get('role', 'user')
                    content = msg.get('content', '')
                    full_prompt += f"{role.capitalize()}: {content}\n"
                full_prompt += "\n"
            
            # Add current user message
            full_prompt += f"User: {user_message}\n\nAssistant:"
            
            logger.info(f"Sending request to Gemini with prompt length: {len(full_prompt)}")
            # Generate response
            response = self.model.generate_content(full_prompt)
            logger.info(f"Received response from Gemini: {bool(response)}")
            
            if response and response.text:
                logger.info(f"Response text length: {len(response.text)}")
                return response.text.strip()
            else:
                logger.warning("Empty response from Gemini")
                return self._get_fallback_response(user_message, language)
            
        except Exception as e:
            logger.error(f"Error generating chatbot response: {e}")
            logger.error(f"Exception type: {type(e).__name__}")
            return self._get_fallback_response(user_message, language)
    
    def _get_fallback_response(self, user_message, language='en'):
        """Enhanced fallback responses when AI is unavailable"""
        message_lower = user_message.lower()
        
        # Provide context-aware fallback responses
        if any(word in message_lower for word in ['tsunami', 'wave', 'ocean', 'sea', 'coastal', 'marine']):
            fallback_responses = {
                'en': "🌊 I'm temporarily offline, but here's basic ocean safety info:\n\n• **Tsunami Signs**: Ground shaking, ocean receding, loud ocean roar\n• **Safety**: Move to higher ground immediately if you notice these signs\n• **Emergency Contact**: 108 (India)\n\nI'll be back online soon to provide more detailed assistance!",
                'hi': "🌊 मैं अस्थायी रूप से ऑफलाइन हूं, लेकिन यहाँ बुनियादी समुद्री सुरक्षा जानकारी है:\n\n• **सुनामी के संकेत**: भूमि हिलना, समुद्र का पीछे हटना, तेज़ समुद्री आवाज़\n• **सुरक्षा**: इन संकेतों को देखते ही तुरंत ऊँची जगह पर जाएं\n• **आपातकालीन संपर्क**: 108\n\nमैं जल्द ही वापस आकर विस्तृत सहायता प्रदान करूंगा!"
            }
        elif any(word in message_lower for word in ['help', 'assist', 'support', 'guide']):
            fallback_responses = {
                'en': "🤖 I'm temporarily unavailable, but I can help with:\n\n• **Ocean Hazard Information** - Tsunamis, cyclones, safety tips\n• **Platform Navigation** - How to use Sagar Setu features\n• **General Knowledge** - Science, technology, research topics\n• **Emergency Info** - Contact 108 for immediate assistance\n\nI'll be back online soon for detailed conversations!",
                'hi': "🤖 मैं अस्थायी रूप से अनुपलब्ध हूं, लेकिन मैं इनमें मदद कर सकता हूं:\n\n• **समुद्री खतरे की जानकारी** - सुनामी, चक्रवात, सुरक्षा सुझाव\n• **प्लेटफॉर्म नेवीगेशन** - सागर सेतु सुविधाओं का उपयोग कैसे करें\n• **सामान्य ज्ञान** - विज्ञान, तकनीक, अनुसंधान विषय\n• **आपातकालीन जानकारी** - तत्काल सहायता के लिए 108 पर संपर्क करें"
            }
        else:
            fallback_responses = {
                'en': "🤖 I'm temporarily offline, but I'm designed to help with any topic you're interested in! I can discuss:\n\n• **Ocean Science & Safety** 🌊\n• **Technology & Programming** 💻\n• **General Knowledge & Education** 📚\n• **Current Events & Research** 📰\n\nI'll be back online soon for detailed conversations on any subject!",
                'hi': "🤖 मैं अस्थायी रूप से ऑफलाइन हूं, लेकिन मैं किसी भी विषय पर आपकी मदद करने के लिए डिज़ाइन किया गया हूं!\n\n• **समुद्री विज्ञान और सुरक्षा** 🌊\n• **तकनीक और प्रोग्रामिंग** 💻\n• **सामान्य ज्ञान और शिक्षा** 📚\n• **समसामयिक घटनाएं और अनुसंधान** 📰"
            }
        
        # Add other languages with basic fallback
        for lang in ['te', 'ta', 'bn', 'mr']:
            if lang not in fallback_responses:
                fallback_responses[lang] = "I'm temporarily offline, but I'll be back soon to help with any topic you'd like to discuss!"
        
        return fallback_responses.get(language, fallback_responses['en'])


# Initialize global chatbot instance
chatbot = OceanHazardChatbot()


def get_chatbot_response(message, language='en', history=None):
    """
    Convenience function to get chatbot response
    
    Args:
        message (str): User's message
        language (str): Response language
        history (list): Conversation history
    
    Returns:
        str: Chatbot response
    """
    return chatbot.get_response(message, language, history)
