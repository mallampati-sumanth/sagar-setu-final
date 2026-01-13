import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ocean_hazard_platform.settings')
django.setup()

import google.generativeai as genai
from django.conf import settings

genai.configure(api_key=settings.GEMINI_API_KEY)

print("Available Gemini models:")
print("="*80)
for model in genai.list_models():
    if 'generateContent' in model.supported_generation_methods:
        print(f"✓ {model.name}")
        print(f"  Description: {model.description}")
        print(f"  Methods: {model.supported_generation_methods}")
        print()
