"""
Management command to classify report images using Gemini AI
Usage: python manage.py classify_images [--all] [--unclassified]
"""
from django.core.management.base import BaseCommand
from reports.models import ReportImage
from django.db.models import Q


class Command(BaseCommand):
    help = 'Classify report images using Gemini AI for hazard detection and AI-generation detection'

    def add_arguments(self, parser):
        parser.add_argument(
            '--all',
            action='store_true',
            help='Classify all images (including already classified)',
        )
        parser.add_argument(
            '--unclassified',
            action='store_true',
            help='Only classify images that haven\'t been classified yet (default)',
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=None,
            help='Limit number of images to classify',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('='*80))
        self.stdout.write(self.style.SUCCESS('OCEAN HAZARD IMAGE CLASSIFICATION'))
        self.stdout.write(self.style.SUCCESS('Using Google Gemini Vision AI'))
        self.stdout.write(self.style.SUCCESS('='*80))
        
        # Determine which images to classify
        if options['all']:
            images = ReportImage.objects.all()
            self.stdout.write(self.style.WARNING('\nClassifying ALL images...'))
        else:
            images = ReportImage.objects.filter(
                Q(classification_completed=False) | Q(classification_completed__isnull=True)
            )
            self.stdout.write(self.style.WARNING('\nClassifying UNCLASSIFIED images only...'))
        
        # Apply limit if specified
        if options['limit']:
            images = images[:options['limit']]
        
        total = images.count()
        self.stdout.write(f'\nFound {total} images to classify\n')
        
        if total == 0:
            self.stdout.write(self.style.SUCCESS('\n✓ No images to classify!'))
            return
        
        # Classify each image
        success = 0
        failed = 0
        
        for i, image in enumerate(images, 1):
            self.stdout.write(f'\n[{i}/{total}] Classifying image {image.id}...')
            self.stdout.write(f'Report: {image.report.id}')
            self.stdout.write(f'Image: {image.image.name}')
            
            try:
                result = image.classify_image()
                
                if result:
                    success += 1
                    self.stdout.write(self.style.SUCCESS('✓ Classification successful!'))
                    self.stdout.write(f'  AI Generated: {result["is_ai_generated"]} ({result["ai_confidence"]}% confidence)')
                    self.stdout.write(f'  Hazard Type: {result["hazard_type"]} ({result["hazard_confidence"]}% confidence)')
                    self.stdout.write(f'  Severity: {result["severity"]}')
                    self.stdout.write(f'  Description: {result["description"][:100]}...')
                else:
                    failed += 1
                    self.stdout.write(self.style.ERROR('✗ Classification failed'))
                    
            except Exception as e:
                failed += 1
                self.stdout.write(self.style.ERROR(f'✗ Error: {str(e)}'))
        
        # Summary
        self.stdout.write('\n' + '='*80)
        self.stdout.write(self.style.SUCCESS('CLASSIFICATION COMPLETE'))
        self.stdout.write('='*80)
        self.stdout.write(f'Total Images: {total}')
        self.stdout.write(self.style.SUCCESS(f'Successful: {success}'))
        if failed > 0:
            self.stdout.write(self.style.ERROR(f'Failed: {failed}'))
        self.stdout.write('='*80 + '\n')
