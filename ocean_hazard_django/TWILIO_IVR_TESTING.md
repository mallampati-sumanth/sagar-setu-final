# Twilio IVR Call Testing - Webhook Configuration Guide

## Your Ngrok URL
🌐 **Base URL**: https://fd0d8c1affd3.ngrok-free.app

---

## 🚀 Quick Setup - Copy These URLs to Twilio

### Voice Call Webhook (Primary):
```
https://fd0d8c1affd3.ngrok-free.app/reports/voice/
```

### Voice Recording Callback:
```
https://fd0d8c1affd3.ngrok-free.app/reports/voice/recording/
```

### SMS Webhook (Optional):
```
https://fd0d8c1affd3.ngrok-free.app/reports/sms/
```

---

## 📞 Twilio Webhook URLs for Voice (IVR) Testing

### 1. **Voice Call Incoming Webhook** (Primary)
Configure this in Twilio Console for incoming calls:

```
https://fd0d8c1affd3.ngrok-free.app/reports/voice/
```

**When to use:** This is the main webhook URL that Twilio calls when someone dials your Twilio number.

**What it does:**
- Receives incoming call
- Creates VoiceCallReport in database
- Returns TwiML to greet caller in Hindi/English
- Prompts user to record hazard report
- Records the call

---

### 2. **Voice Recording Callback Webhook**
Configure this as the recording callback URL:

```
https://fd0d8c1affd3.ngrok-free.app/reports/voice/recording/
```

**When to use:** Set this as the "Recording Status Callback URL" in Twilio.

**What it does:**
- Receives recording URL after call ends
- Downloads and saves recording file
- Transcribes audio (if configured)
- Updates VoiceCallReport with recording data
- Processes hazard information

---

## 🔧 Twilio Console Configuration Steps

### Step 1: Log into Twilio Console
1. Go to https://console.twilio.com/
2. Navigate to **Phone Numbers** → **Manage** → **Active Numbers**
3. Click on your Twilio phone number

### Step 2: Configure Voice & Fax
Scroll to **Voice & Fax** section:

**A Voice Call Comes In:**
```
Webhook: https://fd0d8c1affd3.ngrok-free.app/reports/voice/
HTTP Method: POST
```

**Primary Handler Fails:**
```
Webhook: https://fd0d8c1affd3.ngrok-free.app/reports/voice/
HTTP Method: POST
```

### Step 3: Configure Recording Settings
In **Configure** tab or Voice settings:

**Recording Status Callback:**
```
https://fd0d8c1affd3.ngrok-free.app/reports/voice/recording/
```

### Step 4: Save Configuration
Click **Save** at the bottom of the page.

---

## 📱 SMS Webhook (Bonus)
If you also want to test SMS reporting:

```
https://fd0d8c1affd3.ngrok-free.app/reports/sms/
```

**Configure in Twilio:**
- **A Message Comes In**: Set to above URL (POST method)

---

## 🧪 Testing the IVR System

### Test Call Flow:

1. **Dial Your Twilio Number**
   - Example: +1-XXX-XXX-XXXX (your Twilio number)

2. **Expected Flow:**
   ```
   Step 1: Twilio receives call
           ↓
   Step 2: Twilio sends POST to:
           https://fd0d8c1affd3.ngrok-free.app/reports/voice/
           ↓
   Step 3: Django creates VoiceCallReport
           ↓
   Step 4: Returns TwiML with greeting:
           "नमस्कार। कृपया समुद्री खतरे की रिपोर्ट करें। बीप के बाद बोलना शुरू करें।"
           (Hello. Please report ocean hazard. Start speaking after beep.)
           ↓
   Step 5: Records caller's message (max 60 seconds)
           ↓
   Step 6: After recording ends, Twilio sends recording data to:
           https://fd0d8c1affd3.ngrok-free.app/reports/voice/recording/
           ↓
   Step 7: Django downloads and saves recording
           ↓
   Step 8: Creates/updates Report in database
           ↓
   Step 9: Admin can review in admin panel
   ```

3. **What to Say During Call:**
   - Speak in Hindi or English
   - Describe the hazard (e.g., "oil spill near Mumbai coast")
   - Mention location if known
   - Press any key or hang up when done

---

## 🔍 Monitoring & Debugging

### Check Django Logs
Watch the terminal running Django server for logs:
```
INFO "POST /reports/voice/ HTTP/1.1" 200
VOICE WEBHOOK RECEIVED
Creating VoiceCallReport - From: +91XXXXXXXXXX, CallSid: CA...
✅ Created VoiceCallReport ID: X, Report ID: RPT-XXXXXX
```

### Check Twilio Debugger
1. Go to Twilio Console → **Monitor** → **Logs** → **Errors**
2. Look for any webhook errors
3. Check **Call Logs** to see call details

### Check Database
In Django admin panel:
- **Messaging** → **Voice Call Reports**
- Should see new report with:
  - Phone number
  - Call SID
  - Recording URL (after callback)
  - Transcription (if enabled)

---

## 📊 API Endpoints (For Testing)

### Get All Voice Reports (JSON)
```
https://fd0d8c1affd3.ngrok-free.app/reports/api/voice/
```

### Get All SMS Reports (JSON)
```
https://fd0d8c1affd3.ngrok-free.app/reports/api/sms/
```

---

## 🎯 Quick Test Checklist

- [ ] Ngrok running: `https://fd0d8c1affd3.ngrok-free.app`
- [ ] Django server running: `http://127.0.0.1:8000/`
- [ ] Twilio webhook configured with ngrok URL
- [ ] Test call made to Twilio number
- [ ] Recording saved in admin panel
- [ ] VoiceCallReport created in database

---

## 🛠️ Troubleshooting

### Issue: "Connection Refused"
**Solution:** Make sure Django server is running on port 8000

### Issue: "404 Not Found"
**Solution:** Check URL path is exactly: `/reports/voice/`

### Issue: "ngrok session expired"
**Solution:** Restart ngrok. You'll get a new URL. Update Twilio webhooks.

### Issue: "No recording saved"
**Solution:** 
- Check recording callback URL is set correctly
- Check Django logs for recording webhook errors
- Verify Twilio account has recording enabled

### Issue: "CSRF verification failed"
**Solution:** Voice webhooks are exempted from CSRF in views.py with `@csrf_exempt`

---

## 📝 Complete Twilio Configuration Summary

Copy-paste these into Twilio Console:

```
Phone Number Configuration:
├── Voice & Fax
│   ├── A CALL COMES IN
│   │   └── Webhook: https://fd0d8c1affd3.ngrok-free.app/reports/voice/
│   │   └── Method: POST
│   │
│   ├── RECORDING STATUS CALLBACK
│   │   └── URL: https://fd0d8c1affd3.ngrok-free.app/reports/voice/recording/
│   │   └── Method: POST
│   │
│   └── PRIMARY HANDLER FAILS
│       └── Webhook: https://fd0d8c1affd3.ngrok-free.app/reports/voice/
│       └── Method: POST
│
└── Messaging
    └── A MESSAGE COMES IN
        └── Webhook: https://fd0d8c1affd3.ngrok-free.app/reports/sms/
        └── Method: POST
```

---

## 🎉 Expected Admin Panel Results

After successful test call, you'll see in admin:

**Voice Call Reports:**
- Phone Number: +91XXXXXXXXXX
- Call SID: CAXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
- Status: completed
- Recording URL: https://api.twilio.com/...
- Duration: XX seconds
- Received At: 2025-12-08 XX:XX:XX
- Report ID: RPT-XXXXXXXX

**Reports (if auto-created):**
- Title: Voice Report from +91XXXXXXXXXX
- Description: [Transcription or "Voice report received"]
- Source: Voice
- Status: pending
- Voice Recording: [Audio player with recording]

---

## 🚀 Ready to Test!

1. ✅ Configure Twilio with above URLs
2. ✅ Make a test call
3. ✅ Check admin panel for results
4. ✅ Verify recording is saved

**Happy Testing!** 📞🌊
