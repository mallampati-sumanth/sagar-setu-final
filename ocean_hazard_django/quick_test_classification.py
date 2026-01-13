"""Quick test of image classification"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ocean_hazard_platform.settings')
django.setup()

from reports.models import ReportImage

# Get an image to test
img = ReportImage.objects.filter(image__isnull=False).first()
if img:
    print(f"\n🖼️  Testing Image {img.id}")
    print(f"   Report: {img.report.title}")
    print(f"   Path: {img.image.path}")
    print(f"   Exists: {os.path.exists(img.image.path)}")
    
    if os.path.exists(img.image.path):
        print(f"\n🤖 Running classification...")
        result = img.classify_image()
        
        if result:
            print(f"\n✅ Classification Results:")
            print(f"   AI Generated: {result.get('is_ai_generated', False)}")
            print(f"   AI Confidence: {result.get('ai_confidence', 0)}%")
            print(f"   Hazard Type: {result.get('hazard_type', 'N/A')}")
            print(f"   Hazard Confidence: {result.get('hazard_confidence', 0)}%")
            print(f"   Severity: {result.get('severity', 'N/A')}")
            print(f"   Description: {result.get('description', 'N/A')}")
            print(f"\n   Full Analysis:")
            print(f"   {result.get('analysis', 'N/A')[:500]}")
        else:
            print("❌ Classification failed")
    else:
        print("❌ Image file not found")
else:
    print("❌ No images in database")
