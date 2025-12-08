from django.core.management.base import BaseCommand
from django.contrib.sites.models import Site
from allauth.socialaccount.models import SocialApp


class Command(BaseCommand):
    help = 'Configure Google OAuth for Sagar Setu'

    def handle(self, *args, **options):
        # Update or create the site
        site, created = Site.objects.get_or_create(id=1)
        site.domain = 'localhost:8000'
        site.name = 'Sagar Setu'
        site.save()
        self.stdout.write(self.style.SUCCESS(f'✅ Site configured: {site.domain}'))

        # Create Google Social Application
        google_app, created = SocialApp.objects.get_or_create(
            provider='google',
            defaults={
                'name': 'Sagar Setu Google OAuth',
                'client_id': '671691497422-v0sip6obtudqt56dba6lt6o6ovbrmjp6.apps.googleusercontent.com',
                'secret': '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',
            }
        )

        if not created:
            # Update existing
            google_app.name = 'Sagar Setu Google OAuth'
            google_app.client_id = '671691497422-v0sip6obtudqt56dba6lt6o6ovbrmjp6.apps.googleusercontent.com'
            google_app.secret = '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'
            google_app.save()

        # Add site to the app
        google_app.sites.add(site)

        self.stdout.write(self.style.SUCCESS(f'✅ Google OAuth configured: {google_app.name}'))
        self.stdout.write(self.style.SUCCESS(f'✅ Client ID: {google_app.client_id}'))
        self.stdout.write(self.style.SUCCESS(f'✅ Sites: {[s.domain for s in google_app.sites.all()]}'))
        self.stdout.write(self.style.SUCCESS('\n🎉 Google OAuth is now active! Refresh your login/register pages to see the Google button.'))
