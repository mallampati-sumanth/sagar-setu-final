# Hardware Device Response System - Testing Guide

## 🎯 What This Does

This system allows people **WITHOUT mobile phones** to send emergency hazard alerts using ESP8266/ESP32 IoT devices. Admins can then verify and approve these alerts in a special admin panel section.

## 📡 How It Works

```
[Person presses button] → [ESP8266 sends alert] → [Django receives] 
→ [Saved in HardwareDeviceReport table] → [Admin reviews in panel] 
→ [Admin approves/rejects] → [Public report created if approved]
```

---

## 🚀 Quick Test (3 Steps)

### Step 1: Start Django Server
```bash
cd ocean_hazard_django
.\venv\Scripts\activate
python manage.py runserver 8001
```

### Step 2: Test API with PowerShell
```powershell
# Test ESP8266 device alert
$body = @{
    device_id = "IR_REMOTE_001"
    hazard_type = "cyclone"
    latitude = 16.5062
    longitude = 80.6480
    led_confirmed = $true
    buzzer_confirmed = $true
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://127.0.0.1:8001/api/hardware/remote/" `
    -Method POST `
    -ContentType "application/json" `
    -Body $body
```

Expected Response:
```json
{
    "status": "success",
    "message": "IR remote alert received",
    "report_id": 1
}
```

### Step 3: View in Admin Panel
1. Go to: http://127.0.0.1:8001/admin/
2. Login with superuser credentials
3. Click on: **Hardware Device Reports (No Mobile Phone)**
4. You'll see your test alert with:
   - Device ID: IR_REMOTE_001
   - Hazard: 🌀 Cyclone
   - Status: PENDING
   - GPS coordinates
   - Quick approve/reject buttons

---

## 🔧 Admin Panel Features

### View Hardware Reports
- Navigate to: Admin → Reports → Hardware Device Reports
- See all alerts from IoT devices
- Filter by: status, hazard type, device type, date
- Search by: device ID, location

### Approve a Report
1. Click on the report
2. Review details:
   - Device ID and type
   - Hazard type (with emoji icon)
   - GPS location (shown on map)
   - Timestamp
   - LED/Buzzer confirmation status
3. Click "✅ Approve" or use bulk action
4. System automatically creates a public Report
5. Appears on homepage map for public viewing

### Reject a Report
1. Select report(s)
2. Choose "❌ Reject selected reports" from actions
3. Or click "Reject" button on detail page
4. Device reliability score decreases

### Mark False Alarm
- For testing or accidental button presses
- Reduces device reliability score
- Status changes to "False Alarm"

---

## 📊 Admin Panel Columns

| Column | Description |
|--------|-------------|
| Device ID | Unique identifier (IR_REMOTE_001, KEYPAD_BOX_002) |
| Hazard Display | Icon + hazard type (🌀 Cyclone, 🌊 Tsunami) |
| Device Status | 🟢 ONLINE (< 5 min) or ⚫ OFFLINE |
| Location | GPS coordinates + location name |
| Alert Time | When button was pressed (with "time ago") |
| Status Badge | Color-coded: PENDING, VERIFIED, REJECTED |
| Reliability | Device trust score (HIGH/MEDIUM/LOW) |
| Quick Actions | Fast ✓ Approve / ✗ Reject buttons |

---

## 🧪 Test All 3 Device Types

### Test IR Remote Alert
```powershell
$body = @{
    device_id = "IR_REMOTE_001"
    hazard_type = "tsunami"
    latitude = 17.6868
    longitude = 83.2185
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://127.0.0.1:8001/api/hardware/remote/" `
    -Method POST -ContentType "application/json" -Body $body
```

### Test Keypad Box Alert
```powershell
$body = @{
    device_id = "KEYPAD_BOX_002"
    hazard_code = "1"
    latitude = 19.0760
    longitude = 72.8777
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://127.0.0.1:8001/api/hardware/keypad/" `
    -Method POST -ContentType "application/json" -Body $body
```

### Test Generic ESP8266 Button
```powershell
$body = @{
    device_id = "ESP8266_BTN_003"
    hazard_type = "pollution"
    latitude = 16.5062
    longitude = 80.6480
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://127.0.0.1:8001/api/hardware/esp8266/" `
    -Method POST -ContentType "application/json" -Body $body
```

---

## 📱 Real ESP8266 Device Setup

### 1. Upload Arduino Code
- Open `ESP8266_Hardware_Alert_Device.ino` in Arduino IDE
- Change WiFi credentials:
  ```cpp
  const char* ssid = "YOUR_WIFI_NAME";
  const char* password = "YOUR_PASSWORD";
  ```
- Change server URL (use your computer's IP):
  ```cpp
  const char* serverUrl = "http://192.168.1.100:8001/api/hardware/remote/";
  ```
- Upload to ESP8266

### 2. Test from Serial Monitor
1. Open Serial Monitor (115200 baud)
2. Type `1` (Cyclone)
3. Type `s` (Send)
4. Watch for confirmation message
5. Check admin panel for new report!

### 3. Connect Physical Buttons (Optional)
- Instead of serial input, wire physical buttons to GPIO pins
- Modify code to read `digitalRead(BUTTON_PIN)`
- Now fishermen can press actual buttons!

---

## 🎯 Approval Workflow

### What Happens When Admin Approves:

```python
def approve(self, admin_user):
    # 1. Update hardware report status
    self.status = 'verified'
    self.verified_by = admin_user
    self.verified_at = timezone.now()
    
    # 2. Create public Report
    Report.objects.create(
        title="🚨 Hardware Alert: Cyclone",
        description="Emergency alert from IoT device IR_REMOTE_001",
        latitude=16.5062,
        longitude=80.6480,
        severity='critical',
        status='verified',
        verified=True
    )
    
    # 3. Report appears on homepage map
    # 4. Public can see verified hazard
```

---

## 📈 Device Reliability Tracking

Each device has a reliability score (0-100):
- Starts at 100%
- Decreases by 10 points for each rejected/false alarm
- Shows in admin as: HIGH (80-100), MEDIUM (50-79), LOW (0-49)
- Helps identify faulty devices or spam

---

## 🗺️ Admin Map Display

Each hardware report shows an embedded map:
- Full Leaflet.js interactive map
- Marker at exact GPS coordinates
- Popup with device ID and hazard type
- Helps admin verify location is valid

---

## ✅ Success Indicators

### In ESP8266 Serial Monitor:
```
✓ WiFi Connected!
IP Address: 192.168.1.150
🌀 Cyclone selected
📡 Sending alert to admin panel...
✓ Server Response Code: 201
🎉 SUCCESS! Alert received by admin panel.
```

### In Admin Panel:
- New row appears in Hardware Device Reports table
- Status shows "PENDING" in yellow badge
- Device status shows "🟢 ONLINE"
- Quick action buttons available

### After Approval:
- Status changes to "VERIFIED" in green
- New public Report created
- Appears on homepage map
- Live alert marquee shows it

---

## 🔍 Troubleshooting

### Alert not appearing in admin?
- Check Django server is running: http://127.0.0.1:8001/admin/
- Verify API endpoint: http://127.0.0.1:8001/api/hardware/remote/
- Check migrations ran: `python manage.py migrate reports`

### ESP8266 connection error?
- Ensure ESP8266 and computer on same WiFi network
- Use computer's IP address, not 127.0.0.1
- Find IP with: `ipconfig` (Windows) or `ifconfig` (Linux)
- Update serverUrl in Arduino code

### No response from server?
- Check Django console for errors
- Verify JSON payload is valid
- Test with PowerShell first before hardware

---

## 🎉 Demo Scenario

**Perfect for showing your project mates:**

1. Start Django server
2. Open admin panel on projector
3. Show "Hardware Device Reports" section (currently empty)
4. Run PowerShell test command
5. Refresh admin page
6. NEW ALERT APPEARS! 
7. Show device ID, hazard type, GPS location
8. Click "Approve"
9. Go to homepage - show new hazard on map
10. Everyone sees how people without phones can report!

**Time**: 2 minutes for full demo
**WOW Factor**: High - shows IoT integration + admin workflow

---

## 📝 Summary for Teammates

**"SagarSetu has a special system for people WITHOUT mobile phones:**

- They press a button on ESP8266 device (costs ₹600)
- Device sends alert to our Django server via WiFi
- Alert appears in admin panel under 'Hardware Device Reports'
- Admin sees device ID, hazard type, GPS, and map
- Admin clicks 'Approve' button
- Report becomes public and shows on homepage
- This helps fishermen in remote areas report emergencies without smartphones!"

---

## 🔐 Production Security (Future)

For real deployment, add:
1. API key authentication
2. Device registration system
3. Rate limiting (prevent spam)
4. HTTPS encryption
5. Database logging

Example:
```python
@permission_classes([AllowAny])
def hardware_device_alert(request):
    # Add API key check
    api_key = request.headers.get('X-API-Key')
    if api_key != settings.HARDWARE_API_KEY:
        return Response({'error': 'Invalid API key'}, status=403)
    # ... rest of code
```

---

That's it! You now have a complete hardware alert system for people without mobile phones. 🚀
