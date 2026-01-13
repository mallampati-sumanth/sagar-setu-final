# Ocean Hazard Image Classifier using Google Gemini API
import os
import google.generativeai as genai
from PIL import Image
import io

class OceanHazardImageClassifier:
    """
    Classifies ocean hazard images using Google Gemini Vision API
    - Detects if image is AI-generated or real
    - Identifies hazard type (oil spill, plastic debris, tsunami, etc.)
    - Provides confidence scores
    """
    
    HAZARD_TYPES = {
        'oil_spill': 'Oil Spill',
        'plastic_debris': 'Plastic Debris',
        'chemical_pollution': 'Chemical Pollution',
        'marine_life_distress': 'Marine Life Distress',
        'illegal_fishing': 'Illegal Fishing',
        'coastal_erosion': 'Coastal Erosion',
        'algae_bloom': 'Algae Bloom',
        'water_contamination': 'Water Contamination',
        'tsunami': 'Tsunami',
        'cyclone': 'Cyclone',
        'storm_surge': 'Storm Surge',
        'other': 'Other Hazard'
    }
    
    def __init__(self, api_key=None):
        """Initialize Gemini API"""
        # Try multiple sources for API key
        if api_key:
            self.api_key = api_key
        else:
            # Try Django settings first
            try:
                from django.conf import settings
                self.api_key = getattr(settings, 'GEMINI_API_KEY', None)
            except:
                pass
            
            # Fallback to environment variable
            if not self.api_key:
                self.api_key = os.getenv('GEMINI_API_KEY')
        
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY not found. "
                "Add it to your .env file or Django settings.py. "
                "Get your free key from: https://makersuite.google.com/app/apikey"
            )
        
        genai.configure(api_key=self.api_key)
        # Use gemini-2.0-flash for image analysis (supports vision)
        self.model = genai.GenerativeModel('gemini-2.0-flash')
    
    def analyze_image(self, image_path):
        """
        Analyze ocean hazard image
        
        Returns:
        {
            'is_ai_generated': bool,
            'ai_confidence': int (0-100),
            'hazard_type': str,
            'hazard_confidence': int (0-100),
            'severity': str ('low', 'medium', 'high', 'critical'),
            'description': str,
            'analysis': str
        }
        """
        try:
            # Load image
            img = Image.open(image_path)
            
            # Create detailed prompt
            prompt = """Analyze this image and provide a detailed assessment:

1. AI Detection: Is this image AI-generated or a real photograph?
   - Look for telltale signs of AI generation (unnatural patterns, impossible physics, artifacts)
   - Check for camera metadata indicators
   - Assess realism and coherence

2. Ocean Hazard Classification: What type of ocean/coastal hazard is shown?
   Possible types:
   - oil_spill: Oil or petroleum contamination in water
   - plastic_debris: Plastic waste, garbage in ocean/beach
   - chemical_pollution: Chemical contamination, discolored water
   - marine_life_distress: Dead/dying fish, marine animals in distress
   - illegal_fishing: Illegal fishing activities, equipment
   - coastal_erosion: Beach/coastal erosion, land degradation
   - algae_bloom: Algal blooms, green/red water discoloration
   - water_contamination: Polluted water, sewage
   - tsunami: Tsunami waves, aftermath
   - cyclone: Cyclone/hurricane damage
   - storm_surge: Storm surge flooding
   - other: Other environmental hazard

3. Severity Assessment: Rate the severity (low/medium/high/critical)
   - low: Minor issue, localized
   - medium: Moderate impact, needs attention
   - high: Serious environmental damage
   - critical: Severe emergency, immediate action needed

4. Description: Brief description of what you see

Respond in this exact format:
AI_GENERATED: [YES/NO]
AI_CONFIDENCE: [0-100]
HAZARD_TYPE: [type from list above]
HAZARD_CONFIDENCE: [0-100]
SEVERITY: [low/medium/high/critical]
DESCRIPTION: [brief description]
ANALYSIS: [detailed analysis of what you see and why you classified it this way]"""

            # Generate response
            response = self.model.generate_content([prompt, img])
            
            # Parse response
            result = self._parse_response(response.text)
            
            return result
            
        except Exception as e:
            print(f"Error analyzing image: {e}")
            return {
                'is_ai_generated': False,
                'ai_confidence': 0,
                'hazard_type': 'other',
                'hazard_confidence': 0,
                'severity': 'medium',
                'description': 'Unable to analyze image',
                'analysis': str(e)
            }
    
    def _parse_response(self, response_text):
        """Parse Gemini response into structured data"""
        lines = response_text.strip().split('\n')
        result = {
            'is_ai_generated': False,
            'ai_confidence': 50,
            'hazard_type': 'other',
            'hazard_confidence': 50,
            'severity': 'medium',
            'description': '',
            'analysis': response_text
        }
        
        for line in lines:
            line = line.strip()
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().upper()
                value = value.strip()
                
                if 'AI_GENERATED' in key:
                    result['is_ai_generated'] = 'YES' in value.upper()
                elif 'AI_CONFIDENCE' in key:
                    try:
                        result['ai_confidence'] = int(''.join(filter(str.isdigit, value)))
                    except:
                        pass
                elif 'HAZARD_TYPE' in key:
                    # Extract hazard type
                    value_lower = value.lower()
                    for hazard_key in self.HAZARD_TYPES.keys():
                        if hazard_key in value_lower or hazard_key.replace('_', ' ') in value_lower:
                            result['hazard_type'] = hazard_key
                            break
                elif 'HAZARD_CONFIDENCE' in key:
                    try:
                        result['hazard_confidence'] = int(''.join(filter(str.isdigit, value)))
                    except:
                        pass
                elif 'SEVERITY' in key:
                    value_lower = value.lower()
                    if 'critical' in value_lower:
                        result['severity'] = 'critical'
                    elif 'high' in value_lower:
                        result['severity'] = 'high'
                    elif 'low' in value_lower:
                        result['severity'] = 'low'
                    else:
                        result['severity'] = 'medium'
                elif 'DESCRIPTION' in key:
                    result['description'] = value
        
        return result


# Quick test function
def test_classifier():
    """Test the classifier with a sample image"""
    classifier = OceanHazardImageClassifier()
    
    # You can test with any image
    test_image = "path/to/test/image.jpg"
    
    if os.path.exists(test_image):
        result = classifier.analyze_image(test_image)
        print("\n" + "="*80)
        print("IMAGE CLASSIFICATION RESULT")
        print("="*80)
        print(f"AI Generated: {result['is_ai_generated']} (Confidence: {result['ai_confidence']}%)")
        print(f"Hazard Type: {result['hazard_type']} (Confidence: {result['hazard_confidence']}%)")
        print(f"Severity: {result['severity']}")
        print(f"Description: {result['description']}")
        print(f"\nDetailed Analysis:\n{result['analysis']}")
        print("="*80)
    else:
        print(f"Test image not found: {test_image}")


if __name__ == "__main__":
    test_classifier()
