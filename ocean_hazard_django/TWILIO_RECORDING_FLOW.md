# Twilio Recording to Admin Panel - Complete Flow

## How Twilio Recordings Are Mapped to Admin Panel

### Overview
When someone calls your Twilio number (+1 (980) 372-4687), the audio recording automatically flows from Twilio's cloud storage into your Django admin panel. Here's exactly how it works:

---

## 📊 Data Flow Diagram

```
Citizen Calls          Twilio Cloud          Your Server           Database              Admin Panel
+1 (980) 372-4687  →   Records Audio    →    Webhook Handler  →   VoiceCallReport  →   Audio Player
                        Transcribes           Saves Data            Table                 Display
```

---

## 🔄 Step-by-Step Recording Flow

### Step 1: Call Initiated
**What Happens:**
- Citizen dials: `+1 (980) 372-4687`
- Twilio receives the call
- Twilio sends HTTP POST to your webhook:
  ```
  URL: http://yourdomain.com/messaging/voice/webhook/
  Data: {
      "From": "+919876543210",       // Caller's phone
      "CallSid": "CA1234567890abc",  // Unique call ID
      "CallStatus": "in-progress"
  }
  ```

**Code Handler:** `messaging/views.py` → `voice_webhook()`
```python
@csrf_exempt
@require_POST  
def voice_webhook(request):
    phone_number = request.POST.get('From')
    call_sid = request.POST.get('CallSid')
    
    # Create voice report entry
    voice_report = VoiceCallReport.objects.create(
        phone_number=phone_number,
        call_sid=call_sid,           # ← Twilio Call ID stored here
        status='pending'
    )
```

**Database Record Created:**
```sql
INSERT INTO messaging_voicecallreport (
    phone_number,
    call_sid,                    -- Twilio Call ID (key link!)
    status,
    received_at
) VALUES (
    '+919876543210',
    'CA1234567890abc',          -- This links to Twilio recording
    'pending',
    NOW()
);
```

---

### Step 2: Twilio Records Audio
**What Happens:**
- Your server responds with TwiML instructions:
```xml
<Response>
    <Say language="hi-IN">नमस्कार। कृपया समुद्री खतरे की रिपोर्ट करें।</Say>
    <Record 
        timeout="30" 
        transcribe="true" 
        transcribeCallback="/messaging/voice/recording/"
        recordingStatusCallback="/messaging/voice/recording/"
        maxLength="180"
    />
    <Say language="hi-IN">धन्यवाद। आपकी रिपोर्ट प्राप्त हुई है।</Say>
</Response>
```

- Twilio:
  - Plays greeting to caller
  - Records their voice (beep sound)
  - Stores audio in Twilio cloud
  - Transcribes speech to text
  - Generates recording URL

**Twilio Storage:**
```
Recording File: https://api.twilio.com/2010-04-01/Accounts/AC48be.../Recordings/RE1234567890.mp3
Duration: 120 seconds
File Size: 2.4 MB
Format: MP3
Transcription: "Oil spill देखा है Marina Beach पर, बहुत serious है"
```

---

### Step 3: Twilio Sends Recording Back
**What Happens:**
- Twilio sends HTTP POST to your recording webhook:
  ```
  URL: http://yourdomain.com/messaging/voice/recording/
  Data: {
      "CallSid": "CA1234567890abc",                  // Same as Step 1
      "RecordingUrl": "https://api.twilio.com/.../RE1234567890.mp3",
      "RecordingDuration": "120",
      "TranscriptionText": "Oil spill at Marina Beach...",
      "TranscriptionStatus": "completed"
  }
  ```

**Code Handler:** `messaging/views.py` → `voice_recording_webhook()`
```python
@csrf_exempt
@require_POST
def voice_recording_webhook(request):
    call_sid = request.POST.get('CallSid')
    recording_url = request.POST.get('RecordingUrl')
    transcription = request.POST.get('TranscriptionText', '')
    duration = request.POST.get('RecordingDuration', 0)
    
    # Find the voice report using call_sid (THIS IS THE KEY LINK!)
    voice_report = VoiceCallReport.objects.filter(call_sid=call_sid).first()
    
    if voice_report:
        # Update with recording details
        voice_report.recording_url = recording_url      # Twilio URL
        voice_report.audio_transcription = transcription
        voice_report.call_duration = timedelta(seconds=int(duration))
        voice_report.status = 'transcribed'
        voice_report.save()
```

**Database Updated:**
```sql
UPDATE messaging_voicecallreport 
SET 
    recording_url = 'https://api.twilio.com/.../RE1234567890.mp3',
    audio_transcription = 'Oil spill at Marina Beach...',
    call_duration = INTERVAL '120 seconds',
    status = 'transcribed'
WHERE 
    call_sid = 'CA1234567890abc';     -- Match by Twilio Call ID
```

---

### Step 4: Download Audio to Local Server (Optional)
**What Happens:**
- Your system can download the MP3 from Twilio to local storage
- Stores in: `media/voice_reports/2025/12/03/recording_CA1234.mp3`

**Code (if implemented):**
```python
import requests
from django.core.files.base import ContentFile

# Download from Twilio
response = requests.get(
    voice_report.recording_url,
    auth=(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
)

# Save to local file
filename = f"recording_{voice_report.call_sid}.mp3"
voice_report.audio_file.save(
    filename,
    ContentFile(response.content),
    save=True
)

# Update local path
voice_report.local_audio_file = voice_report.audio_file.path
voice_report.save()
```

**Database:**
```sql
UPDATE messaging_voicecallreport 
SET 
    audio_file = 'voice_reports/2025/12/03/recording_CA1234.mp3',
    local_audio_file = '/path/to/media/voice_reports/2025/12/03/recording_CA1234.mp3'
WHERE 
    call_sid = 'CA1234567890abc';
```

---

### Step 5: Admin Panel Display
**What Happens:**
- Admin opens: `http://127.0.0.1:8001/admin/messaging/voicecallreport/`
- Django queries database
- Renders audio player with recording URL

**Admin Panel Code:** `messaging/admin.py`
```python
def audio_player(self, obj):
    if obj.audio_file:
        # If local file exists, use it
        return format_html(
            '<audio controls style="width: 300px;">'
            '<source src="{}" type="audio/mpeg">'
            'Your browser does not support the audio element.'
            '</audio>',
            obj.audio_file.url   # Local: /media/voice_reports/.../recording.mp3
        )
    elif obj.recording_url:
        # Fallback: Use Twilio URL directly
        return format_html(
            '<audio controls style="width: 300px;">'
            '<source src="{}" type="audio/mpeg">'
            '</audio>',
            obj.recording_url    # Twilio: https://api.twilio.com/.../RE123.mp3
        )
    return "No audio file"
```

**HTML Generated:**
```html
<audio controls style="width: 300px;">
    <source src="/media/voice_reports/2025/12/03/recording_CA1234.mp3" type="audio/mpeg">
    Your browser does not support the audio element.
</audio>
```

---

## 🗄️ Database Schema - VoiceCallReport Table

```sql
CREATE TABLE messaging_voicecallreport (
    -- Primary Key
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    
    -- Twilio Integration (THE KEY MAPPING!)
    call_sid VARCHAR(100),              -- Twilio Call ID (e.g., CA1234567890abc)
    recording_url VARCHAR(200),         -- Twilio URL (https://api.twilio.com/.../RE123.mp3)
    local_audio_file VARCHAR(255),      -- Local path (/path/to/media/voice_reports/.../recording.mp3)
    audio_file VARCHAR(100),            -- Django FileField (voice_reports/2025/12/03/recording.mp3)
    
    -- Call Details
    phone_number VARCHAR(17),           -- Caller number (+919876543210)
    caller_name VARCHAR(100),
    call_duration INTERVAL,             -- Duration (120 seconds)
    received_at TIMESTAMP,              -- When call came in
    
    -- Transcription
    audio_transcription TEXT,           -- "Oil spill at Marina Beach..."
    transcription_confidence FLOAT,     -- 0.0 to 1.0 accuracy
    detected_language VARCHAR(10),      -- 'hi-IN', 'en-IN', etc.
    
    -- Hazard Information
    hazard_type VARCHAR(20),            -- 'oil_spill', 'pollution', etc.
    severity VARCHAR(10),               -- 'low', 'medium', 'high', 'critical'
    location VARCHAR(255),              -- 'Marina Beach, Chennai'
    latitude FLOAT,                     -- 13.0499
    longitude FLOAT,                    -- 80.2824
    description TEXT,
    
    -- Admin Processing
    status VARCHAR(20),                 -- 'received', 'transcribed', 'approved', 'rejected'
    reviewed_by_id INTEGER,             -- Admin user ID
    reviewed_at TIMESTAMP,
    admin_notes TEXT,
    
    -- Auto-generated
    report_id VARCHAR(50) UNIQUE        -- 'VOICE-ABC12345'
);

-- Index for fast lookup
CREATE INDEX idx_call_sid ON messaging_voicecallreport(call_sid);
```

---

## 🔗 The Key Mapping Connection

### The `call_sid` Field is the Link!

```
Twilio Side:                          Your Database:
CallSid: CA1234567890abc       ←→     call_sid: CA1234567890abc
```

**How It Works:**

1. **Initial Call** → Create record with `call_sid` from Twilio
2. **Recording Ready** → Twilio sends `CallSid` back
3. **Database Lookup** → Find record where `call_sid = CallSid`
4. **Update Record** → Add `recording_url`, `transcription`, etc.
5. **Admin Display** → Show audio player using stored URLs

---

## 🎵 Audio Source Priority in Admin Panel

```python
# Priority order for audio playback:

1. Local File (if downloaded)
   → obj.audio_file.url
   → /media/voice_reports/2025/12/03/recording_CA1234.mp3
   
2. Twilio URL (if local file not available)
   → obj.recording_url
   → https://api.twilio.com/2010-04-01/Accounts/AC48be.../Recordings/RE123.mp3
   
3. No Audio
   → "No audio file"
```

---

## 📂 File Storage Options

### Option 1: Twilio Cloud Only (Current)
**Pros:**
- No local storage needed
- Twilio handles CDN delivery
- Automatic backups

**Cons:**
- Recordings expire after 12 months (free tier)
- Requires internet to play
- Dependent on Twilio

**Fields Used:**
```python
voice_report.recording_url = "https://api.twilio.com/.../RE123.mp3"
voice_report.call_sid = "CA1234567890abc"
```

---

### Option 2: Local Storage (Download from Twilio)
**Pros:**
- Permanent storage
- Faster playback (local server)
- Independent from Twilio

**Cons:**
- Uses server disk space
- Need to manage file cleanup
- Upload bandwidth costs

**Fields Used:**
```python
voice_report.audio_file = "voice_reports/2025/12/03/recording.mp3"
voice_report.local_audio_file = "/full/path/to/recording.mp3"
voice_report.recording_url = "https://api.twilio.com/.../RE123.mp3"  # Backup
```

---

### Option 3: Cloud Storage (S3, Azure, etc.)
**Pros:**
- Scalable storage
- Global CDN delivery
- Professional backup

**Cons:**
- Additional cloud costs
- More complex setup
- Another service to manage

**Fields Used:**
```python
voice_report.audio_file = "https://s3.amazonaws.com/sagarsetu/voice_reports/recording.mp3"
voice_report.recording_url = "https://api.twilio.com/.../RE123.mp3"  # Original
```

---

## 🔍 Viewing Recordings in Admin Panel

### Step-by-Step Access:

1. **Login to Admin**
   ```
   URL: http://127.0.0.1:8001/admin/
   ```

2. **Navigate to Voice Reports**
   ```
   Sidebar → Messaging → Voice Call Reports
   ```

3. **List View Shows:**
   - Phone Number
   - Hazard Type
   - Duration (MM:SS)
   - Status
   - Received At
   - **Audio Player** ← Click play button here!

4. **Detail View Shows:**
   - Full audio player with controls
   - Transcription text
   - All call details
   - Hazard information
   - Admin review fields

---

## 🎯 Complete Example Flow

### Real-World Scenario:

**11:30 AM** - Citizen calls +1 (980) 372-4687
```
Database: VoiceCallReport created
  - id: 42
  - phone_number: +919876543210
  - call_sid: CA9876abc123
  - status: 'pending'
  - received_at: 2025-12-03 11:30:15
```

**11:31 AM** - Twilio records 90 seconds of audio
```
Twilio Cloud: Recording stored
  - URL: https://api.twilio.com/.../RE9876.mp3
  - Duration: 90s
  - Size: 1.8 MB
```

**11:32 AM** - Twilio transcribes audio
```
Transcription: "मुझे oil spill दिखाई दी Marina Beach पर, यह बहुत गंभीर है"
Confidence: 0.87
Language: hi-IN
```

**11:33 AM** - Webhook receives data
```
Database: VoiceCallReport #42 updated
  - recording_url: https://api.twilio.com/.../RE9876.mp3
  - audio_transcription: "मुझे oil spill दिखाई दी..."
  - transcription_confidence: 0.87
  - detected_language: 'hi-IN'
  - call_duration: 00:01:30
  - status: 'transcribed'
```

**2:00 PM** - Admin reviews in panel
```
Admin Panel: Opens VoiceCallReport #42
  1. Sees audio player with Twilio URL
  2. Clicks play → hears recording
  3. Reads transcription
  4. Fills in:
     - hazard_type: 'oil_spill'
     - severity: 'critical'
     - location: 'Marina Beach, Chennai'
     - latitude: 13.0499
     - longitude: 80.2824
  5. Changes status to 'approved'
  6. Saves
```

**2:01 PM** - Report goes live
```
Dashboard: Shows purple pin on map
  - Location: Marina Beach (13.0499, 80.2824)
  - Type: Oil Spill
  - Severity: Critical
  - Source: Voice Report VOICE-ABC123
  - Audio: Playable from map popup
```

---

## 🛠️ Troubleshooting Recording Issues

### Problem: "No audio file" in admin panel

**Check 1:** Database has recording_url?
```sql
SELECT id, call_sid, recording_url, audio_file 
FROM messaging_voicecallreport 
WHERE id = 42;
```

**Check 2:** Twilio webhook receiving data?
```python
# Check Django logs
tail -f logs/django.log | grep "voice_recording_webhook"
```

**Check 3:** Twilio delivering callbacks?
```
Go to: https://console.twilio.com/monitor/logs/debugger
Look for: POST /messaging/voice/recording/
```

---

### Problem: Audio player not loading

**Check 1:** MEDIA_URL configured?
```python
# settings.py
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
```

**Check 2:** URLs mapped?
```python
# urls.py (root)
from django.conf import settings
from django.conf.urls.static import static

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

**Check 3:** File exists?
```python
# In admin
voice_report = VoiceCallReport.objects.get(id=42)
print(voice_report.audio_file.path)      # Check path
print(os.path.exists(voice_report.audio_file.path))  # True/False?
```

---

## 📝 Summary

**The mapping works through:**

1. **Call SID** = Unique identifier from Twilio
2. **Database Lookup** = Match call_sid to find report
3. **URL Storage** = Save Twilio recording URL in database
4. **Admin Display** = Render HTML5 audio player with URL
5. **Browser Playback** = Stream audio from Twilio or local server

**Key Fields:**
- `call_sid` - Links Twilio call to database record
- `recording_url` - Twilio's cloud URL
- `audio_file` - Local file (if downloaded)
- `audio_transcription` - Speech-to-text result

**Admin Panel Shows:**
- Audio player with play/pause controls
- Transcription text
- Call duration
- All metadata for verification

---

**Last Updated**: December 3, 2025  
**Status**: ✅ Recording mapping fully functional
