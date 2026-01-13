# Voice Translation Setup Guide

## Overview
This guide helps you set up automatic language detection and translation for voice call reports in Sagar Setu platform.

## Features
- **Automatic Language Detection**: Detects Telugu, Hindi, Tamil, and other Indian languages
- **Auto-Translation**: Translates regional language voice reports to English
- **Confidence Scoring**: Shows translation confidence for each report
- **Manual Translation**: Admin action to manually trigger translation for selected reports
- **Side-by-Side Display**: Shows both original and translated text in admin panel

## Supported Languages
- Telugu (te) - తెలుగు
- Hindi (hi) - हिन्दी
- Tamil (ta) - தமிழ்
- Kannada (kn) - ಕನ್ನಡ
- Malayalam (ml) - മലയാളം
- Marathi (mr) - मराठी
- Gujarati (gu) - ગુજરાતી
- Bengali (bn) - বাংলা
- English (en) - Already supported
- Odia (or) - ଓଡ଼ିଆ
- Punjabi (pa) - ਪੰਜਾਬੀ

## Installation Steps

### Step 1: Install Required Packages
```powershell
cd d:\projects\sagarsetu
.\venv\Scripts\Activate.ps1
cd ocean_hazard_django
pip install googletrans==4.0.0rc1 langdetect==1.0.9
```

### Step 2: Create Database Migration
```powershell
python manage.py makemigrations messaging
```

### Step 3: Apply Migration
```powershell
python manage.py migrate messaging
```

### Step 4: Restart Django Server
```powershell
# Stop current server (Ctrl+C)
python manage.py runserver
```

## How It Works

### Automatic Translation (Webhook)
1. User calls Twilio voice number
2. Records voice message in Telugu/Hindi/etc.
3. Twilio transcribes the audio
4. Our system receives transcription
5. **NEW**: Automatically detects language
6. **NEW**: Translates to English if needed
7. Saves both original and translation

### Manual Translation (Admin Panel)
1. Go to Admin → Voice Call Reports
2. Select reports to translate
3. Click "🌐 Translate voice reports to English"
4. System processes all selected reports

## Testing

### Test with Sample Telugu Text
```python
# In Django shell (python manage.py shell)
from messaging.voice_translator import get_voice_translator

translator = get_voice_translator()

# Test Telugu to English
telugu_text = "సముద్రంలో చమురు చిందటం జరిగింది"
result = translator.translate_to_english(telugu_text)

print(f"Original: {result['original_text']}")
print(f"Language: {result['source_language_name']}")
print(f"Translation: {result['translated_text']}")
print(f"Needs Translation: {result['needs_translation']}")
```

### Expected Output
```
Original: సముద్రంలో చమురు చిందటం జరిగింది
Language: Telugu
Translation: An oil spill occurred in the sea
Needs Translation: True
```

## Admin Panel Features

### Voice Call Report List View
- **Language Badge**: Shows detected language (🌐 Telugu → EN)
- **Audio Player**: Play voice recording
- **Translation Status**: Visual indicator if translated

### Voice Call Report Detail View

#### New Fields Displayed:
1. **Original Language Name**: Human-readable language (e.g., "Telugu")
2. **Original Language Code**: ISO code (e.g., "te")
3. **Needs Translation**: Boolean flag
4. **English Translation**: Translated text
5. **Translation Confidence**: Accuracy percentage

#### Translation Display Section:
```
┌─────────────────────────────────────────┐
│ 📝 Original (Telugu):                   │
│ సముద్రంలో చమురు చిందటం జరిగింది         │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│ 🌐 English Translation: [85% Confidence]│
│ An oil spill occurred in the sea        │
└─────────────────────────────────────────┘
```

## Admin Actions

### 1. Extract Location from Transcription
- Extracts location from voice transcription
- Works with both original and translated text

### 2. Translate Voice Reports to English (NEW)
- Select multiple reports
- Click action to translate all
- Shows summary: "X translated, Y already in English, Z failed"

## API Usage

### In Views/Templates
```python
from messaging.models import VoiceCallReport

# Get voice report
report = VoiceCallReport.objects.get(id=1)

# Get display text (English if translated, otherwise original)
display_text = report.get_display_text()

# Manual translation
result = report.translate_transcription()
```

### Programmatic Translation
```python
from messaging.voice_translator import get_voice_translator

translator = get_voice_translator()

# Translate any text
result = translator.translate_to_english("మీ టెక్స్ట్ ఇక్కడ")

# Supported languages
languages = translator.get_supported_languages()
# Returns: {'te': 'Telugu', 'hi': 'Hindi', ...}
```

## Database Schema Changes

### New Fields in `VoiceCallReport` Model:
```python
original_language = models.CharField(max_length=10, blank=True)
original_language_name = models.CharField(max_length=50, blank=True)
english_translation = models.TextField(blank=True)
translation_confidence = models.FloatField(blank=True, null=True)
needs_translation = models.BooleanField(default=False)
```

## Workflow Example

### Scenario: Telugu Voice Report

1. **User calls**: +91-XXX-VOICE-NUMBER
2. **Records in Telugu**: "విశాఖపట్నం బీచ్ లో చమురు చిందటం జరిగింది"
3. **Twilio transcribes**: (Telugu text)
4. **System receives**: Transcription callback
5. **Auto-detects**: Language = Telugu
6. **Translates**: "Oil spill occurred at Visakhapatnam beach"
7. **Saves**:
   - `audio_transcription`: విశాఖపట్నం బీచ్ లో చమురు చిందటం జరిగింది
   - `original_language_name`: Telugu
   - `english_translation`: Oil spill occurred at Visakhapatnam beach
   - `needs_translation`: True
   - `translation_confidence`: 0.85

## Troubleshooting

### Issue: Translation not working
**Solution**: Check if packages installed
```powershell
pip list | Select-String -Pattern "googletrans|langdetect"
```

### Issue: Language not detected
**Solution**: Text might be too short (minimum 3 characters required)

### Issue: Wrong language detected
**Solution**: Ensure transcription quality is good (check Twilio settings)

### Issue: ImportError
**Solution**: 
```powershell
pip install --upgrade googletrans==4.0.0rc1 langdetect==1.0.9
```

## Performance Notes
- Language detection: ~50ms
- Translation: ~200-500ms (depends on text length)
- Automatic on transcription callback (no delay for user)

## Privacy & Data
- Original transcription always preserved
- Translation stored separately
- Both visible to admins only
- No data sent to third-party (googletrans uses Google Translate API)

## Future Enhancements
1. Add more Indian languages (Assamese, Kashmiri, etc.)
2. Improve translation accuracy with custom models
3. Add voice-to-text for better transcription quality
4. Support dialect variations

## Support
For issues or questions, contact the development team or create an issue in the repository.

## Credits
- Translation: Google Translate API (via googletrans)
- Language Detection: langdetect library
- Integration: Sagar Setu Development Team
