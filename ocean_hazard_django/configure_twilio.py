import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ocean_hazard_platform.settings')
django.setup()

from messaging.models import SMSConfiguration

# Update or create Twilio configuration
config, created = SMSConfiguration.objects.update_or_create(
    provider='twilio',
    defaults={
        'api_key': 'ACcae6821ece6d905941abfe6f0347c75a',
        'api_secret': 'ac89a9e452e754bfcab635022698b13c',
        'sender_id': 'SAGSTU',
        'phone_number': '+1XXXXXXXXXX',  # UPDATE THIS with your Twilio number
        'is_active': True
    }
)

if created:
    print('✅ Twilio configuration CREATED successfully!')
else:
    print('✅ Twilio configuration UPDATED successfully!')

print(f'\nProvider: {config.provider}')
print(f'Account SID: {config.api_key}')
print(f'Auth Token: ********')
print(f'Phone Number: {config.phone_number}')
print(f'Active: {config.is_active}')

print('\n⚠️ NEXT STEP: Update phone_number with your actual Twilio number!')
print('Go to: http://127.0.0.1:8000/admin/messaging/smsconfiguration/')
