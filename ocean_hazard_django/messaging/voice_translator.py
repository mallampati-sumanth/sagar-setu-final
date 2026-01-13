"""
Voice Translation and Language Detection Utility
Handles Telugu to English translation for voice reports
"""

from deep_translator import GoogleTranslator
from langdetect import detect, DetectorFactory
from typing import Dict, Tuple
import logging

# Set seed for consistent language detection
DetectorFactory.seed = 0

logger = logging.getLogger(__name__)


class VoiceTranslator:
    """
    Translates voice transcriptions from regional languages to English
    Supports Telugu and other Indian languages
    """
    
    # Language code mappings
    LANGUAGE_NAMES = {
        'te': 'Telugu',
        'hi': 'Hindi',
        'ta': 'Tamil',
        'kn': 'Kannada',
        'ml': 'Malayalam',
        'mr': 'Marathi',
        'gu': 'Gujarati',
        'bn': 'Bengali',
        'en': 'English',
        'or': 'Odia',
        'pa': 'Punjabi',
    }
    
    def __init__(self):
        # deep-translator doesn't need initialization
        pass
    
    def detect_language(self, text: str) -> Tuple[str, str]:
        """
        Detect the language of the given text
        
        Args:
            text: Input text to detect language
            
        Returns:
            Tuple of (language_code, language_name)
        """
        if not text or len(text.strip()) < 3:
            return ('unknown', 'Unknown')
        
        try:
            # Check if text looks like garbled transcription
            # Garbled text usually has very short "words" and nonsensical combinations
            words = text.split()
            if len(words) > 0:
                avg_word_length = sum(len(w) for w in words) / len(words)
                # If average word length is very short (< 3 chars) and detected as English,
                # it's likely garbled Telugu/Hindi transcription
                if avg_word_length < 3 and len(words) > 3:
                    logger.warning(f"Text appears garbled (avg word length: {avg_word_length:.1f})")
                    # Try Telugu as fallback since most garbled text from India is Telugu/Hindi
                    return ('te', 'Telugu (assumed from garbled text)')
            
            lang_code = detect(text)
            lang_name = self.LANGUAGE_NAMES.get(lang_code, lang_code.upper())
            
            # Additional check: if detected as English but has very low quality indicators
            if lang_code == 'en':
                # Check for common garbled patterns
                garbled_indicators = ['lots of the nano', 'not be able to them', 'do you lots']
                if any(indicator in text.lower() for indicator in garbled_indicators):
                    logger.warning(f"English text shows garbled patterns, might be Telugu/Hindi")
                    return ('unknown', 'Unknown (garbled transcription)')
            
            logger.info(f"Detected language: {lang_name} ({lang_code})")
            return (lang_code, lang_name)
        except Exception as e:
            logger.error(f"Language detection failed: {e}")
            return ('unknown', 'Unknown')
    
    def translate_to_english(self, text: str, source_lang: str = None) -> Dict:
        """
        Translate text to English if it's not already in English
        
        Args:
            text: Text to translate
            source_lang: Source language code (auto-detect if None)
            
        Returns:
            Dictionary with translation results:
            {
                'original_text': str,
                'translated_text': str,
                'source_language': str,
                'source_language_name': str,
                'needs_translation': bool,
                'translation_confidence': float
            }
        """
        result = {
            'original_text': text,
            'translated_text': text,
            'source_language': 'unknown',
            'source_language_name': 'Unknown',
            'needs_translation': False,
            'translation_confidence': 0.0
        }
        
        if not text or len(text.strip()) < 3:
            logger.warning("Text too short for translation")
            return result
        
        try:
            # Detect language if not provided
            if not source_lang:
                detected_lang, lang_name = self.detect_language(text)
                result['source_language'] = detected_lang
                result['source_language_name'] = lang_name
            else:
                result['source_language'] = source_lang
                result['source_language_name'] = self.LANGUAGE_NAMES.get(source_lang, source_lang.upper())
            
            # Check if translation is needed
            if result['source_language'] == 'en':
                logger.info("Text is already in English, no translation needed")
                result['translated_text'] = text
                result['translation_confidence'] = 1.0
                return result
            
            # Perform translation
            logger.info(f"Translating from {result['source_language_name']} to English")
            
            try:
                translator = GoogleTranslator(source=result['source_language'], target='en')
                translated_text = translator.translate(text)
                
                result['translated_text'] = translated_text
                result['needs_translation'] = True
                result['translation_confidence'] = 0.85  # deep-translator doesn't provide confidence
                
                logger.info(f"Translation successful: '{text[:50]}...' -> '{translated_text[:50]}...'")
            except Exception as trans_error:
                logger.error(f"Translation error: {trans_error}")
                result['translated_text'] = text  # Fallback to original
                result['translation_confidence'] = 0.0            
        except Exception as e:
            logger.error(f"Translation failed: {e}")
            result['translated_text'] = text  # Fallback to original
            result['translation_confidence'] = 0.0
        
        return result
    
    def process_voice_transcription(self, transcription: str) -> Dict:
        """
        Process voice transcription with language detection and translation
        
        Args:
            transcription: Raw transcription text from voice call
            
        Returns:
            Dictionary with processed transcription data
        """
        if not transcription or transcription.strip() in ['', 'Pending transcription from Twilio...']:
            return {
                'original_text': transcription,
                'translated_text': transcription,
                'source_language': 'unknown',
                'source_language_name': 'Unknown',
                'needs_translation': False,
                'translation_confidence': 0.0
            }
        
        # Translate to English
        result = self.translate_to_english(transcription)
        
        return result
    
    def translate_telugu_to_english(self, telugu_text: str) -> str:
        """
        Quick translation from Telugu to English
        
        Args:
            telugu_text: Telugu text
            
        Returns:
            English translation
        """
        try:
            translator = GoogleTranslator(source='te', target='en')
            return translator.translate(telugu_text)
        except Exception as e:
            logger.error(f"Telugu translation failed: {e}")
            return telugu_text
    
    def get_supported_languages(self) -> Dict[str, str]:
        """
        Get list of supported languages
        
        Returns:
            Dictionary of language_code: language_name
        """
        return self.LANGUAGE_NAMES.copy()


# Singleton instance
_translator_instance = None

def get_voice_translator() -> VoiceTranslator:
    """Get or create VoiceTranslator singleton instance"""
    global _translator_instance
    if _translator_instance is None:
        _translator_instance = VoiceTranslator()
    return _translator_instance
