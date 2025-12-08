# Build Sagar Setu APK - Quick Start Guide

## Prerequisites
1. **Install Flutter SDK** → https://flutter.dev/docs/get-started/install
2. **Install Android Studio** → https://developer.android.com/studio
3. **Set up Android SDK** (done automatically with Android Studio)

## Setup Steps

### Step 1: Clone/Use Flutter Project
```bash
cd c:\Users\91703\Desktop\sagar-setu-final-main\flutter_app
flutter pub get
```

### Step 2: Update Server IP (if changed)
Edit `lib/main.dart` line ~87:
```dart
..loadRequest(Uri.parse('http://10.28.33.88:8000/'));
```
Replace `10.28.33.88` with your computer's IP if it changes.

### Step 3: Build APK
```bash
flutter build apk --release
```

This will create: `build/app/outputs/flutter-app-release.apk`

### Step 4: Install on Phone
```bash
flutter install
```
Or manually:
1. Copy the APK to your phone
2. Open file manager → tap APK → Install

## What This Does
- ✅ Wraps your Django PWA in a native Android app
- ✅ Shows your web app in full screen
- ✅ Displays offline/online status
- ✅ Adds app icon and splash screen
- ✅ Can be installed from Google Play (with signing)

## Configure App Icon & Splash Screen (Optional)

For a professional look, add:
1. **App Icon** → `android/app/src/main/res/mipmap-*/` (multiple sizes)
2. **Splash Screen** → Customize in `android/app/src/main/AndroidManifest.xml`

## Build for Release (Production)
```bash
# Create signing key
keytool -genkey -v -keystore sagar-setu-key.jks -keyalg RSA -keysize 2048 -validity 10000 -alias sagar-setu

# Build signed APK
flutter build apk --release

# Sign APK
jarsigner -verbose -sigalg MD5withRSA -digestalg SHA1 -keystore sagar-setu-key.jks build/app/outputs/flutter-app-release.apk sagar-setu
```

## Alternative: Use PWA2APK (Fastest)
If you don't want to use Flutter:
1. Go to https://www.pwa2apk.com/
2. Upload your PWA URL: `http://10.28.33.88:8000/`
3. Download APK directly (no coding needed)

## Troubleshooting

### "Server not reachable"
- Check: Both phone and computer on same WiFi
- Check: Django server running (`python manage.py runserver 0.0.0.0:8000`)
- Check: Firewall allowing port 8000

### Build fails
```bash
# Clean build
flutter clean
flutter pub get
flutter build apk --release
```

### Version issues
```bash
# Check Flutter version
flutter --version

# Update Flutter
flutter upgrade
```

---

**Need help?** Run:
```bash
flutter doctor
```
This shows any missing dependencies or setup issues.
