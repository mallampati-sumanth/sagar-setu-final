"""
Force re-translation of voice reports that were incorrectly detected as English
Use this when Twilio transcription is garbled but actually non-English
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ocean_hazard_platform.settings')
django.setup()

from messaging.models import VoiceCallReport
from messaging.voice_translator import get_voice_translator

def force_retranslate(report_id):
    """Force re-translation for a specific report"""
    try:
        report = VoiceCallReport.objects.get(report_id=report_id)
        
        print(f"\n{'='*80}")
        print(f"FORCE RE-TRANSLATION: {report.report_id}")
        print(f"{'='*80}")
        
        print(f"\nCurrent Status:")
        print(f"  Transcription: {report.audio_transcription}")
        print(f"  Detected Language: {report.original_language_name or 'Not detected'}")
        print(f"  Needs Translation: {report.needs_translation}")
        
        # Clear existing detection
        report.original_language = ''
        report.original_language_name = ''
        report.english_translation = ''
        report.needs_translation = False
        report.translation_confidence = None
        report.save()
        
        print(f"\n🔄 Re-running translation...")
        result = report.translate_transcription()
        
        print(f"\n✅ New Detection:")
        print(f"  Language: {report.original_language_name}")
        print(f"  Needs Translation: {report.needs_translation}")
        if report.needs_translation:
            print(f"  English Translation: {report.english_translation}")
            print(f"  Confidence: {int((report.translation_confidence or 0) * 100)}%")
        else:
            print(f"  Status: Already in English")
        
        print(f"\n{'='*80}")
        
    except VoiceCallReport.DoesNotExist:
        print(f"❌ Report {report_id} not found")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def force_retranslate_all_english():
    """
    Re-translate all reports marked as English
    Useful when Twilio transcription is garbled
    """
    reports = VoiceCallReport.objects.filter(
        original_language='en',
        needs_translation=False
    ).exclude(audio_transcription='')
    
    print(f"\n{'='*80}")
    print(f"FORCE RE-TRANSLATION FOR ALL ENGLISH REPORTS")
    print(f"{'='*80}")
    print(f"\nFound {reports.count()} reports marked as English")
    
    translator = get_voice_translator()
    updated = 0
    
    for report in reports:
        print(f"\n--- {report.report_id} ---")
        print(f"Transcription: {report.audio_transcription[:100]}")
        
        # Try to detect language again
        lang_code, lang_name = translator.detect_language(report.audio_transcription)
        
        # If still English but transcription looks garbled, skip
        if lang_code == 'en' and len(report.audio_transcription.split()) < 5:
            print(f"⚠️ Skipping - looks like garbled transcription")
            continue
        
        # Clear and re-translate
        report.original_language = ''
        report.original_language_name = ''
        report.english_translation = ''
        report.needs_translation = False
        report.translation_confidence = None
        report.save()
        
        report.translate_transcription()
        
        if report.needs_translation:
            print(f"✅ Re-detected as {report.original_language_name}")
            updated += 1
        else:
            print(f"   Still English")
    
    print(f"\n{'='*80}")
    print(f"✅ Re-translated {updated} reports")
    print(f"{'='*80}")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        report_id = sys.argv[1]
        force_retranslate(report_id)
    else:
        print("Usage:")
        print("  python force_retranslate.py VOICE-6575036A")
        print("\nOr edit script to run force_retranslate_all_english()")
