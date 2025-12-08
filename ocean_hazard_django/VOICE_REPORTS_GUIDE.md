# Voice Call Reports - Complete Guide

## Overview
The SagarSetu platform has a voice call reporting system where citizens can call a phone number to report ocean hazards. The system records the audio, transcribes it, and allows admins to verify and approve these reports.

## How Voice Call Reports Work

### 1. **User Flow (Citizen Reporting)**
- Citizens call a designated phone number (configured in iVoice Configuration)
- The system records their voice message describing the ocean hazard
- The audio is automatically transcribed using speech-to-text
- A unique Report ID is generated (format: `VOICE-XXXXXXXX`)
- The report enters the admin approval queue

### 2. **Data Captured**

#### Basic Information
- **Phone Number**: Caller's phone number
- **Caller Name**: Name of the person calling (optional)
- **Call Duration**: Length of the call
- **Received At**: Timestamp when the call was received
- **Report ID**: Unique identifier (e.g., VOICE-ABC12345)

#### Audio Recording
- **Audio File**: The actual voice recording (stored in `media/voice_reports/YYYY/MM/DD/`)
- **Audio Transcription**: Text version of what was said
- **Transcription Confidence**: How accurate the transcription is (0.0 to 1.0)
- **Detected Language**: Language spoken in the call

#### Hazard Details (Extracted/Admin-filled)
- **Hazard Type**: pollution, oil_spill, debris, dead_marine_life, coastal_erosion, high_waves, toxic_algae, other
- **Severity**: low, medium, high, critical
- **Location**: Text description of location
- **Latitude/Longitude**: GPS coordinates
- **Description**: Detailed description of the hazard

#### Admin Processing
- **Status**: received → transcribed → processing → approved/rejected
- **Reviewed By**: Admin who verified the report
- **Reviewed At**: When it was verified
- **Admin Notes**: Internal notes about the report

---

## Admin Panel - How to Verify Voice Reports

### Accessing Voice Reports

1. **Login to Admin Panel**
   - Go to: `http://127.0.0.1:8001/admin/`
   - Login with your admin credentials

2. **Navigate to Voice Reports**
   - Click on **"Messaging"** section in the left sidebar
   - Click on **"Voice Call Reports"**

### Voice Report Admin Interface

#### List View Columns:
- **Phone Number**: Who called
- **Hazard Type**: Type of hazard reported
- **Duration**: Length of call (MM:SS format)
- **Status**: Current processing status
- **Received At**: When the call came in
- **Audio Player**: Play button to listen to the recording

### How to Verify a Voice Report (Step-by-Step)

#### Step 1: Open the Report
- Click on the report you want to verify from the list

#### Step 2: Listen to the Audio
- Find the **"Audio Playback"** section
- Click the play button to listen to the recording
- Listen carefully to understand what the caller is reporting

#### Step 3: Review the Transcription
- Check the **"Transcription"** section
- Read the auto-generated text transcription
- Verify if it matches what you heard

#### Step 4: Fill in Hazard Details

**If not already filled, you need to:**

1. **Select Hazard Type** (dropdown)
   - Choose the most appropriate type based on the call
   - Options: Water Pollution, Oil Spill, Marine Debris, Dead Marine Life, Coastal Erosion, High Waves, Toxic Algae Bloom, Other

2. **Set Severity Level** (dropdown)
   - Low: Minor issue, no immediate danger
   - Medium: Moderate concern
   - High: Serious issue requiring attention
   - Critical: Emergency, immediate action needed

3. **Enter Location** (text field)
   - Type the location mentioned in the call
   - Example: "Juhu Beach, Mumbai"

4. **Add GPS Coordinates** (if known)
   - **Latitude**: Decimal degrees (e.g., 19.0760)
   - **Longitude**: Decimal degrees (e.g., 72.8777)
   - You can use Google Maps to find coordinates:
     - Right-click on the location in Google Maps
     - Click "What's here?"
     - Copy the coordinates shown

5. **Write Description** (text area)
   - Summarize what the caller reported
   - Include key details like:
     - What they saw
     - When they saw it
     - Approximate size/extent
     - Any immediate dangers

#### Step 5: Update Status

Change the **Status** field:

- **received**: Just came in, not reviewed yet
- **transcribed**: Audio has been converted to text
- **processing**: Admin is currently reviewing
- **approved**: ✅ Verified and approved - will appear on public map
- **rejected**: ❌ Not a valid report (spam, unclear, etc.)

#### Step 6: Add Admin Notes (Optional)
- Use the **"Admin Notes"** field for internal documentation
- Examples:
  - "Verified with Coast Guard - confirmed oil spill"
  - "Duplicate of report VOICE-XYZ123"
  - "Unable to verify location - rejected"

#### Step 7: Save the Report
- Click **"Save"** button at the bottom
- The report will be updated in the system

---

## What Happens After Approval?

### When you approve a voice report:

1. **Public Visibility**
   - The report appears on the main dashboard hazard map
   - Shows up with a purple pin for voice reports
   - Location, hazard type, and description are visible to all users

2. **Rewards System** (if caller is registered)
   - Caller may earn points for verified report
   - Points added to their rewards profile

3. **Alerts System**
   - Nearby users may receive notifications
   - Coastal communities are alerted about the hazard

---

## Common Scenarios & How to Handle

### Scenario 1: Clear Audio, Good Information
**What to do:**
- Listen to audio ✓
- Verify transcription matches ✓
- Fill in all hazard details ✓
- Set status to "approved" ✓
- Click Save ✓

### Scenario 2: Unclear Audio
**What to do:**
- Listen multiple times
- Check transcription confidence score (if low < 0.5)
- If still unclear:
  - Set status to "rejected"
  - Admin notes: "Audio quality too poor to verify"

### Scenario 3: Location Not Mentioned
**What to do:**
- Check if phone number is registered user
- Contact them if possible to get location
- OR
- If hazard is obvious but location unknown:
  - Approve but leave lat/long empty
  - Admin notes: "Location not specified in call"

### Scenario 4: Spam/False Report
**What to do:**
- Set status to "rejected"
- Admin notes: "Spam" or "False report - no hazard"
- Do not fill in hazard details

### Scenario 5: Duplicate Report
**What to do:**
- Check if same hazard already reported
- Set status to "rejected"
- Admin notes: "Duplicate of report [Report-ID]"

### Scenario 6: Emergency Call
**What to do:**
- Set severity to "critical"
- Immediately notify relevant authorities
- Approve quickly to trigger alerts
- Admin notes: "Emergency - authorities notified"

---

## Tips for Efficient Verification

### 1. **Use Filters**
- Filter by **Status = "received"** to see only new reports
- Filter by **Received At** to prioritize recent ones

### 2. **Batch Processing**
- Open 3-4 reports in new tabs
- Process them one by one
- Mark as "processing" while working on them

### 3. **Quick Approval Shortcuts**
- If transcription is accurate → copy to description field
- Use Google Maps in another tab for quick coordinate lookup
- Keep common locations bookmarked

### 4. **Quality Standards**
- Always listen to the full audio
- Verify transcription accuracy
- Fill ALL fields before approving
- GPS coordinates are critical for map display

---

## Configuration Settings

### Twilio Configuration (Already Set Up!)

Your system is configured with **Twilio** for voice calls. Here are the current settings:

**From `.env` file:**
```
TWILIO_ACCOUNT_SID=AC48be26f3954b03c7adf671c504d20eaa
TWILIO_AUTH_TOKEN=22dc905425fa6c8a2e0c09a2675f42f9
TWILIO_PHONE_NUMBER=+19803724687
```

**Citizens call this number to report hazards:** `+1 (980) 372-4687`

### iVoice Configuration (Admin Setup)
Location: `Admin Panel → Messaging → iVoice Configuration`

This configures the phone system that receives voice calls:

- **Provider**: Set to "Twilio Voice"
- **Account SID**: AC48be26f3954b03c7adf671c504d20eaa (from .env)
- **Auth Token**: 22dc905425fa6c8a2e0c09a2675f42f9 (from .env)
- **Phone Number**: +19803724687 (your Twilio number)
- **Webhook URL**: `https://yourdomain.com/messaging/voice/webhook/`
- **Recording Callback**: `https://yourdomain.com/messaging/voice/recording/`
- **Voice Language**: hi-IN (Hindi, can be changed)
- **Recording Enabled**: Yes
- **Max Recording Duration**: 180 seconds (3 minutes)
- **Auto Transcription**: Enabled (Twilio automatically transcribes)

---

## Database Table Details

Voice reports are stored in table: `messaging_voice_report`

### Key Fields:
```
- id (auto)
- report_id (VOICE-XXXXXXXX)
- phone_number
- caller_name
- call_duration
- received_at
- audio_file (path to recording)
- audio_transcription (text)
- transcription_confidence (0.0-1.0)
- hazard_type
- severity
- location
- latitude
- longitude
- description
- detected_language
- status
- reviewed_by_id (admin user ID)
- reviewed_at
- admin_notes
```

---

## API Integration (For Developers)

Voice reports are automatically added to the dashboard map via:

**File**: `main/views.py` → `dashboard_view()`

```python
# Get approved Voice reports with location data  
voice_reports = VoiceCallReport.objects.filter(
    status='approved',
    latitude__isnull=False,
    longitude__isnull=False
).select_related('reviewed_by')

# Add to map markers
for voice in voice_reports:
    if voice.latitude and voice.longitude:
        hazard_data.append({
            'lat': float(voice.latitude),
            'lng': float(voice.longitude),
            'location': voice.location or 'Voice Location',
            'hazard_type': voice.hazard_type or 'other',
            'severity': voice.severity or 'medium', 
            'description': voice.description,
            'source': 'voice',
            'report_id': voice.report_id
        })
```

---

## Testing Voice Reports

### To test the system:

1. **Create a Test Report (Manual Entry)**
   - Go to Admin → Messaging → Voice Call Reports
   - Click "Add Voice Call Report"
   - Fill in test data:
     - Phone: +919876543210
     - Caller name: Test User
     - Call duration: 00:02:30
     - Audio transcription: "I see oil spill near Marina Beach, looks very serious"
     - Hazard type: Oil Spill
     - Severity: High
     - Location: Marina Beach, Chennai
     - Latitude: 13.0499
     - Longitude: 80.2824
   - Save as "received" status

2. **Verify the Test Report**
   - Find it in the list
   - Click to open
   - Change status to "approved"
   - Save

3. **Check Dashboard**
   - Go to main dashboard: http://127.0.0.1:8001/
   - Login as regular user
   - The report should appear on the map as a purple marker

---

## Troubleshooting

### Problem: Audio file not playing
**Solution:**
- Check if file exists in `media/voice_reports/`
- Check file permissions
- Verify MEDIA_URL and MEDIA_ROOT in settings.py

### Problem: Transcription is blank
**Solution:**
- Check transcription service configuration
- May need to manually transcribe
- Update `audio_transcription` field manually

### Problem: Report not showing on map after approval
**Solution:**
- Verify status is exactly "approved" (lowercase)
- Check that latitude and longitude are filled
- Clear browser cache and refresh

### Problem: Cannot save report
**Solution:**
- Check required fields are filled
- Verify phone number format: +91XXXXXXXXXX
- Check for validation errors in admin panel

---

## Quick Reference Command List

### Find pending voice reports:
```python
from messaging.models import VoiceCallReport
pending = VoiceCallReport.objects.filter(status='received')
print(f"Pending reports: {pending.count()}")
```

### Approve a report programmatically:
```python
report = VoiceCallReport.objects.get(report_id='VOICE-ABC12345')
report.status = 'approved'
report.hazard_type = 'oil_spill'
report.severity = 'high'
report.latitude = 13.0499
report.longitude = 80.2824
report.save()
```

### Get all approved voice reports:
```python
approved = VoiceCallReport.objects.filter(status='approved')
for r in approved:
    print(f"{r.report_id}: {r.location} - {r.hazard_type}")
```

---

## Contact Support

If you encounter issues with voice report verification:
- Check the admin panel logs
- Verify database connections
- Contact system administrator
- Review Django error logs in terminal

---

**Last Updated**: December 3, 2025
**System Version**: Django 5.2.6
**Module**: messaging (VoiceCallReport)
