# Community Validation System - Implementation Guide

## Overview
The Community Validation System allows nearby users to validate citizen-submitted hazard reports through upvoting/downvoting within a configurable time window and geographic radius. This crowd-sourced verification helps admins make informed decisions about report authenticity.

## Features Implemented

### 1. Database Models
**File:** `reports/models_community_validation.py`

#### CommunityValidation Model
- **One-to-One relationship** with Report model
- **Auto-created** for all citizen-submitted reports via signals
- **Configurable settings:**
  - `validation_duration_hours` (default: 1 hour)
  - `validation_radius_km` (default: 5 km)
- **Vote tracking:**
  - `upvotes_count`, `downvotes_count`
  - Calculated `confidence_score` property
- **Time management:**
  - `validation_start_time`, `validation_end_time`
  - `is_expired` property for automatic expiration
- **Admin workflow:**
  - `admin_reviewed`, `admin_decision`, `admin_notes`

#### CommunityVote Model
- **Many-to-One** relationship with CommunityValidation
- **Geolocation tracking:**
  - `user_latitude`, `user_longitude`
  - `distance_from_report_km` (auto-calculated using Haversine formula)
- **Vote types:** 'upvote' (confirm) or 'downvote' (dispute)
- **Unique constraint:** One vote per user per validation
- **Auto-update:** Parent validation vote counts updated on save

### 2. Business Logic
**File:** `reports/views_community_validation.py`

#### View Functions

**nearby_reports_for_validation(request)**
- Shows active validations within radius
- Filters by:
  - Time window (not expired)
  - Distance (within validation_radius_km)
  - User hasn't voted yet
- Template: `reports/nearby_validations.html`

**validation_detail(request, validation_id)**
- Detailed view of single validation
- Shows:
  - Report details with images
  - Vote statistics and confidence score
  - Recent votes table
  - Vote buttons (if not voted and not expired)
- Template: `reports/validation_detail.html`

**submit_community_vote(request, validation_id)**
- Handles vote submission
- Validations:
  - User location within radius
  - Validation window not expired
  - User hasn't voted before
- Auto-updates vote counts
- Returns JSON response

#### API Endpoints

**api_nearby_validations(request)**
- JSON endpoint for mobile apps
- Returns validations within radius
- Fields: id, report_id, hazard_type, location, votes, confidence

**api_submit_vote(request)**
- Mobile-friendly voting endpoint
- Accepts: validation_id, vote_type, user_latitude, user_longitude
- Returns: success, message, updated vote counts

### 3. Admin Interface
**File:** `reports/admin_community_validation.py`

#### CommunityValidationAdmin
- **List display:**
  - Report link with ID
  - Status badge (Active/Expired/Closed)
  - Vote counts with icons (👍/👎)
  - Confidence score badge (color-coded)
  - Time remaining
  - Admin decision badge
- **Visual features:**
  - Vote distribution chart (bar graph)
  - Recent votes table with user, vote type, distance, time
- **Admin actions:**
  - Close validation window
  - Approve reports (mark as verified)
  - Reject reports (mark as dismissed)
  - Mark needs investigation
- **Filtering:** By status, admin decision, duration

#### CommunityVoteAdmin
- **List display:**
  - Vote icon (👍/👎)
  - User and report links
  - Distance badge
  - Timestamp
  - Comment preview
- **Filtering:** By vote type, date

### 4. URL Routes
**File:** `ocean_hazard_platform/urls.py`

```python
# Web Interface
/reports/validate/nearby/              → nearby_reports_for_validation
/reports/validate/<id>/                → validation_detail
/reports/validate/<id>/vote/           → submit_community_vote

# API Endpoints
/api/validations/nearby/               → api_nearby_validations
/api/validations/vote/                 → api_submit_vote
```

### 5. Signal Automation
**File:** `reports/signals.py`

Auto-creates CommunityValidation when:
- New Report is created (`post_save` signal)
- Reporter type is 'citizen' (not sensors)
- Creates with default settings (1 hour, 5km radius)

### 6. Frontend Templates

#### nearby_validations.html
- Geolocation request on page load
- List of active validations as cards
- Each card shows:
  - Report type and severity badges
  - Distance from user
  - Time remaining
  - Vote counts and confidence bar
  - Vote buttons (Confirm/Dispute)
  - Link to detail page
- JavaScript for location handling and AJAX voting

#### validation_detail.html
- Full report details
- Status badge (Active/Expired)
- Info grid with validation settings
- Report images gallery
- Large vote chart with percentages
- Vote buttons (if eligible)
- Recent votes table
- Map placeholder (for future integration)

## How It Works

### User Flow
1. **User sees nearby reports:**
   - Opens `/reports/validate/nearby/`
   - Browser requests location permission
   - System shows active validations within 5km

2. **User validates report:**
   - Clicks "Confirm" or "Dispute" button
   - JavaScript sends vote with user location
   - Backend validates:
     - User is within radius
     - Validation window not expired
     - User hasn't voted before
   - Vote is recorded, counts updated
   - Confidence score recalculated

3. **Validation expires:**
   - After 1 hour (configurable)
   - No more votes accepted
   - Admin reviews results

### Admin Flow
1. **Monitor validations:**
   - Admin panel → Community Validations
   - See all validations with vote counts
   - Color-coded confidence scores
   - Visual vote distribution charts

2. **Make decisions:**
   - Select validations
   - Use bulk actions:
     - Approve → Report marked as "Verified"
     - Reject → Report marked as "Dismissed"
     - Investigate → Flagged for review
   - Add admin notes

3. **View details:**
   - Click validation to see full details
   - Review recent votes with distances
   - Check individual voter comments
   - Make informed decision

## Technical Details

### Distance Calculation
Uses Haversine formula for accurate geographic distance:
```python
def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371  # Earth radius in km
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    return R * c
```

### Confidence Score Algorithm
```python
@property
def confidence_score(self):
    total = self.total_votes
    if total == 0:
        return 50.0  # Neutral
    
    # Weight upvotes more as total increases
    weight = min(total / 10, 1.0)  # Max weight at 10 votes
    base_score = (self.upvotes_count / total) * 100
    
    return base_score * (0.5 + 0.5 * weight)
```

### Validation States
- **Active:** `is_validation_active=True` and not expired
- **Expired:** Current time >= validation_end_time
- **Closed:** `is_validation_active=False` (manually closed by admin)

## Configuration

### Default Settings
```python
# In CommunityValidation model
validation_duration_hours = 1  # 1 hour window
validation_radius_km = 5.0     # 5 km radius
```

### Customization
Admins can modify per-validation:
1. Go to Community Validation admin
2. Edit validation
3. Change duration or radius
4. Save

## Database Tables

### reports_community_validation
- id (primary key)
- report_id (foreign key to reports)
- validation_start_time
- validation_duration_hours
- validation_radius_km
- upvotes_count
- downvotes_count
- is_validation_active
- validation_closed_at
- admin_reviewed
- admin_decision ('approved'/'rejected'/'needs_investigation')
- admin_notes

### reports_community_vote
- id (primary key)
- validation_id (foreign key to community_validation)
- user_id (foreign key to users)
- vote_type ('upvote'/'downvote')
- user_latitude
- user_longitude
- distance_from_report_km
- voted_at
- comment
- ip_address
- UNIQUE(validation_id, user_id)

## Testing Workflow

### 1. Create Test Report
```python
python manage.py shell
from reports.models import Report
from django.contrib.auth import get_user_model

User = get_user_model()
user = User.objects.first()

report = Report.objects.create(
    hazard_type='oil_spill',
    description='Test oil spill report',
    latitude=18.5204,
    longitude=73.8567,
    location_name='Pune, Maharashtra',
    reporter_type='citizen',
    reported_by=user
)
# CommunityValidation auto-created via signal
```

### 2. Test Nearby Listing
1. Go to: http://localhost:8000/reports/validate/nearby/
2. Allow location access
3. Should see test report if within 5km

### 3. Test Voting
1. Click "Confirm" or "Dispute"
2. Check vote recorded in admin
3. Verify counts updated

### 4. Test Admin Actions
1. Go to admin → Community Validations
2. Select validation
3. Use "Approve reports" action
4. Check report status changed to "Verified"

## API Usage Examples

### Get Nearby Validations
```bash
GET /api/validations/nearby/?lat=18.5204&lon=73.8567&radius=5

Response:
{
  "validations": [
    {
      "id": 1,
      "report_id": "REP001",
      "hazard_type": "oil_spill",
      "location": "Pune, Maharashtra",
      "upvotes": 5,
      "downvotes": 1,
      "confidence": 75.3,
      "time_remaining": "45m"
    }
  ]
}
```

### Submit Vote
```bash
POST /api/validations/vote/
Content-Type: application/json

{
  "validation_id": 1,
  "vote_type": "upvote",
  "user_latitude": 18.5200,
  "user_longitude": 73.8570,
  "comment": "I saw this hazard today"
}

Response:
{
  "success": true,
  "message": "Vote submitted successfully",
  "upvotes": 6,
  "downvotes": 1,
  "confidence": 78.5
}
```

## Future Enhancements

### Planned Features
1. **Map Integration:**
   - Show report locations on map
   - Visual radius circles
   - User location marker

2. **Push Notifications:**
   - Alert nearby users when new report created
   - FCM/APNS integration for mobile apps

3. **Reputation System:**
   - Track user voting accuracy
   - Weight votes from trusted users more heavily
   - Badge system for active validators

4. **Advanced Analytics:**
   - Validation success rate by area
   - User participation heatmaps
   - Time-to-validation metrics

5. **Machine Learning:**
   - Predict confidence based on historical data
   - Auto-flag suspicious voting patterns
   - Suggest optimal validation radius

## Troubleshooting

### Location Not Working
- Ensure HTTPS (browsers require secure context)
- Check browser location permissions
- Use ngrok for testing: `ngrok http 8000`

### Votes Not Counted
- Check user is within radius
- Verify validation not expired
- Ensure user hasn't voted before
- Check admin logs for errors

### Admin Not Showing Models
- Verify import in admin.py: `from . import admin_community_validation`
- Check migrations applied: `python manage.py migrate`
- Restart Django server

## Migration Commands
```bash
# Create migrations
python manage.py makemigrations reports

# Apply migrations
python manage.py migrate reports

# Verify tables created
python manage.py dbshell
.tables  # Should show reports_community_validation and reports_community_vote
```

## Summary
The Community Validation System is now fully implemented with:
✅ Database models (CommunityValidation, CommunityVote)
✅ Views and API endpoints
✅ Admin interface with visual charts
✅ Frontend templates with geolocation
✅ Signal-based auto-creation
✅ URL routing
✅ Documentation

This system enables crowd-sourced verification of hazard reports, giving admins valuable community feedback to make better decisions about report authenticity.
