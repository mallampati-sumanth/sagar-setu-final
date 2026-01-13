"""
Display Google OAuth Redirect URI Configuration
Run this to see what redirect URIs you need to add to Google Cloud Console
"""

from django.contrib.sites.models import Site

def show_oauth_config():
    print("\n" + "="*70)
    print("GOOGLE OAUTH CONFIGURATION")
    print("="*70)
    
    sites = Site.objects.all()
    
    print("\n📋 Add these Redirect URIs to your Google Cloud Console:")
    print("   https://console.cloud.google.com/apis/credentials")
    print("\n   In 'Authorized redirect URIs' section, add:\n")
    
    for site in sites:
        protocol = "https" if "ngrok" in site.domain or "devtunnels" in site.domain else "http"
        callback_url = f"{protocol}://{site.domain}/accounts/google/login/callback/"
        print(f"   ✓ {callback_url}")
    
    # Also show common local URIs
    print(f"   ✓ http://localhost:8000/accounts/google/login/callback/")
    print(f"   ✓ http://127.0.0.1:8000/accounts/google/login/callback/")
    
    print("\n" + "="*70)
    print("\n💡 Steps:")
    print("   1. Go to: https://console.cloud.google.com/apis/credentials")
    print("   2. Click on your OAuth 2.0 Client ID")
    print("   3. Add the above URLs to 'Authorized redirect URIs'")
    print("   4. Click SAVE")
    print("   5. Retry Google login")
    print("\n" + "="*70 + "\n")

if __name__ == '__main__':
    import django
    import os
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ocean_hazard_platform.settings')
    django.setup()
    show_oauth_config()
