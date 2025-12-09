# 🔧 Handling Garbled Twilio Transcriptions

## Problem
When users speak in **Telugu/Hindi/Tamil**, Twilio's transcription service often produces **garbled English text** like:
- "Not be able to them, but it's not an okay. Do you lots of the nano"
- Random English-sounding gibberish

The system then incorrectly detects this as "English" and doesn't translate.

## Why This Happens
**Twilio's transcription service is optimized for English** and struggles with Indian languages:
1. User speaks Telugu: "సముద్రంలో చమురు చిందటం జరిగింది"
2. Twilio tries to transcribe as English sounds
3. Result: "Not be able to them..." (nonsense)
4. Language detector sees English letters → marks as English
5. No translation happens

## Solutions

### Solution 1: Manual Admin Action (Quickest)

1. Go to **Admin Panel** → **Voice Call Reports**
2. Find the garbled report
3. Select it
4. Choose action: **"⚠️ Mark as garbled transcription (needs manual review)"**
5. Click **Go**

This will:
- Add admin note about garbled transcription
- Reset status to "Received"
- Clear incorrect language detection
- Flag for manual review

### Solution 2: Force Re-translation Script

```powershell
cd d:\projects\sagarsetu\ocean_hazard_django
.\venv\Scripts\Activate.ps1
python force_retranslate.py VOICE-6575036A
```

Replace `VOICE-6575036A` with your actual report ID.

### Solution 3: Improved Language Detection (Already Added)

The system now checks for garbled patterns:
- Very short average word length (< 3 chars)
- Common garbled phrases: "lots of the nano", "not be able to them"
- If detected, marks as "Unknown (garbled transcription)"

### Solution 4: Better Transcription Service (Recommended Long-term)

**Current**: Twilio transcription (English-only, free)
**Better Options**:

#### Option A: Google Cloud Speech-to-Text
```python
# Supports Telugu, Hindi, Tamil with high accuracy
# Cost: $0.006 per 15 seconds (very cheap)
```

#### Option B: Azure Speech Services
```python
# Supports 90+ languages including all Indian languages
# Cost: $1 per audio hour
```

#### Option C: AssemblyAI (Easiest)
```python
# Simple API, supports Indian languages
# Cost: $0.00025 per second
```

## Current Workaround

### For Admins:

**When you see garbled English transcription:**

1. **Listen to the audio** (click Download/Open)
2. **Manually transcribe** what you hear
3. **Edit the report**:
   - Update "Audio transcription" field with correct Telugu/Hindi text
   - Click Save
4. **Run translation**:
   - Select the report
   - Choose: "🌐 Translate voice reports to English"
   - Click Go

### Example:

**Before (Garbled)**:
```
Transcription: "Not be able to them, but it's not an okay. Do you lots of the nano"
Language: English ❌
Translation: None
```

**After Manual Correction**:
```
Transcription: "సముద్రంలో చమురు చిందటం జరిగింది విశాఖపట్నం బీచ్ దగ్గర"
Language: Telugu ✅
Translation: "Oil spilled in the sea near Visakhapatnam beach"
```

## Admin Actions Available

### 1. ⚠️ Mark as garbled transcription
- Use for: Reports with nonsense English text
- Effect: Flags for manual review, resets status
- Note: Adds admin note explaining issue

### 2. 🌐 Translate voice reports to English
- Use for: Reports with correct transcription
- Effect: Auto-detects language and translates
- Note: Works only if transcription is accurate

### 3. 🔍 Extract location from transcription
- Use for: Getting location from text
- Effect: Finds place names in transcription
- Note: Works with English or Telugu text

## Detection Improvements Made

The system now:
1. ✅ Checks average word length
2. ✅ Looks for garbled patterns
3. ✅ Flags suspicious "English" detections
4. ✅ Returns "Unknown (garbled)" for obvious cases

## How to Identify Garbled Transcriptions

**Signs of garbled transcription:**
- ❌ Very short duration (< 10 seconds) with long "English" text
- ❌ Nonsensical English phrases: "lots of the nano", "do you lots"
- ❌ Caller from Telugu/Hindi region (+91 India numbers)
- ❌ Audio doesn't match transcription when you listen

**Real English transcription:**
- ✅ Makes grammatical sense
- ✅ Complete sentences
- ✅ Matches audio when you listen
- ✅ Coherent message about hazard

## Recommended Workflow

### For Each Voice Report:

1. **Listen to audio** (always do this first)
2. **Check if transcription matches**:
   - **Matches** → Use translation action if needed
   - **Doesn't match** → Mark as garbled, manually transcribe
3. **Verify language detection**:
   - Telugu speaker → Should show "Telugu"
   - If shows "English" but audio is Telugu → Garbled
4. **Manually transcribe** if needed:
   - Listen carefully
   - Type what you hear in Telugu/Hindi
   - Save
   - Run translation action

## Future Improvement: Upgrade Transcription

### Step 1: Sign up for Google Cloud Speech-to-Text
```bash
# Install library
pip install google-cloud-speech

# Configure API key
# Set GOOGLE_CLOUD_SPEECH_API_KEY in .env
```

### Step 2: Update Twilio webhook
```python
# Instead of Twilio transcription, download audio
# Send to Google Cloud Speech API
# Get accurate Telugu/Hindi transcription
# Auto-translate to English
```

### Cost Analysis:
- **Current (Twilio)**: Free but inaccurate for Telugu
- **Google Speech**: $0.006 per 15 seconds = $1.44 per 100 calls
- **Benefit**: 95%+ accuracy for Telugu/Hindi

## Temporary Solution: Voice Call Instructions

**Update Twilio voice prompt to English:**
```python
# In reports/views.py, update greeting:
response.say(
    "Welcome to Sagar Setu. Please describe the hazard in English or Telugu. "
    "For Telugu callers: transcription may be incorrect. "
    "Our team will manually review your call.",
    voice='alice',
    language='en-IN'
)
```

This sets caller expectations that Telugu transcription may need manual review.

## Quick Reference

| Issue | Solution | Action |
|-------|----------|--------|
| Garbled text | Mark as garbled | Admin action: ⚠️ Mark as garbled |
| Wrong language | Force re-translate | Run `force_retranslate.py` |
| Missing translation | Translate | Admin action: 🌐 Translate |
| Need manual transcription | Listen & type | Edit report, update transcription |
| Upgrade needed | Use Google Speech | Install google-cloud-speech |

## For Report: VOICE-6575036A

Your specific report shows:
- Transcription: "Not be able to them..." (garbled)
- Detected: English (incorrect)
- Actual: Likely Telugu/Hindi

**To fix:**
1. Select report in admin
2. Click action: **"⚠️ Mark as garbled transcription"**
3. Click **Download/Open** audio link
4. Listen to actual speech
5. Edit report → manually type what you hear
6. Save
7. Select report again → **"🌐 Translate voice reports to English"**

---

**Status**: Garbled transcription detection added ✅
**Admin actions**: Available now ✅
**Long-term fix**: Upgrade to Google Cloud Speech (recommended)
