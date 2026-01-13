import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ocean_hazard_platform.settings')
django.setup()

from reports.models import ReportImage

# Find images that actually exist
for img in ReportImage.objects.all()[:10]:
    exists = os.path.exists(img.image.path) if img.image else False
    print(f"ID: {img.id} | File: {img.image.name} | Exists: {exists} | Classified: {img.classification_completed}")
    
    if exists and not img.classification_completed:
        print(f"  ✓ Good candidate for testing!")
        print(f"  Full path: {img.image.path}")
        break
