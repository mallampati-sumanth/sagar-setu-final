# Ocean Hazard Image Classifier using Hugging Face
import os
import requests
from huggingface_hub import InferenceClient
from PIL import Image
import base64
import io

class HuggingFaceImageClassifier:
    """
    Classifies ocean hazard images using Hugging Face Inference API
    - Detects if image is AI-generated or real
    - Identifies hazard type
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
        'floods': 'Floods',
        'other': 'Other Hazard'
    }
    
    def __init__(self, api_token=None):
        """Initialize Hugging Face API"""
        self.api_token = None
        
        if api_token:
            self.api_token = api_token
        else:
            # Try Django settings first
            try:
                from django.conf import settings
                self.api_token = getattr(settings, 'HUGGINGFACE_TOKEN', None)
            except:
                pass
            
            # Fallback to environment variable
            if not self.api_token:
                self.api_token = os.getenv('HUGGINGFACE_TOKEN')
        
        if not self.api_token:
            raise ValueError(
                "HUGGINGFACE_TOKEN not found. "
                "Add it to your .env file or Django settings.py. "
                "Get your free token from: https://huggingface.co/settings/tokens"
            )
        
        self.headers = {"Authorization": f"Bearer {self.api_token}"}
        # Using a captioning model via HF router
        self.api_url = "https://router.huggingface.co/hf-inference/models/nlpconnect/vit-gpt2-image-captioning"
        self.client = InferenceClient(model="nlpconnect/vit-gpt2-image-captioning", token=self.api_token)
    
    def analyze_image(self, image_path, text_hint=None):
        """
        Analyze ocean hazard image
        
        Returns:
        {
            'is_ai_generated': bool,
            'ai_confidence': int (0-100),
            'hazard_type': str,
            'hazard_confidence': int (0-100),
            'severity': str,
            'description': str,
            'analysis': str
        }
        """
        try:
            # Load image and convert to PIL (required by some captioning models)
            with open(image_path, "rb") as f:
                img_bytes = f.read()
            pil_image = Image.open(io.BytesIO(img_bytes)).convert("RGB")
            
            # Query the model for description via HF InferenceClient (routes to router.huggingface.co)
            description = None
            try:
                result = self.client.image_to_text(image=pil_image)
                # Get description from API
                if isinstance(result, list) and len(result) > 0:
                    description = result[0].get('generated_text', '')
                else:
                    # image_to_text can return a string
                    description = getattr(result, 'generated_text', None) or str(result)
            except StopIteration:
                description = None
            except Exception:
                description = None

            # Fallback: call router HTTP endpoint directly if no description
            if not description:
                try:
                    description = self._caption_via_router(img_bytes)
                except Exception:
                    description = None
            
            if not description and text_hint:
                description = text_hint
            if not description:
                description = 'Unable to analyze image'
            
            # Analyze the description to determine hazard type and other properties
            return self._analyze_description(description, image_path, text_hint=text_hint)
            
        except Exception as e:
            print(f"Error analyzing image: {repr(e)}")
            return {
                'is_ai_generated': False,
                'ai_confidence': 0,
                'hazard_type': 'other',
                'hazard_confidence': 0,
                'severity': 'medium',
                'description': 'Unable to analyze image',
                'analysis': repr(e)
            }

    def _caption_via_router(self, img_bytes):
        """Call HF router endpoint directly to fetch a caption."""
        response = requests.post(self.api_url, headers=self.headers, data=img_bytes, timeout=40)
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list) and data:
            item = data[0]
            if isinstance(item, dict) and 'generated_text' in item:
                return item['generated_text']
        if isinstance(data, dict) and 'generated_text' in data:
            return data['generated_text']
        return None
    
    def _analyze_description(self, description, image_path, text_hint=None):
        """Analyze description to extract hazard information"""
        description_lower = description.lower()
        # Use optional text hints (e.g., admin caption/title) to bias hazard detection
        if text_hint:
            description_lower = f"{description_lower} {text_hint.lower()}"
        
        # Detect hazard type based on keywords
        hazard_type = 'other'
        hazard_confidence = 40

        # Expanded keyword lists to better catch hazards
        hazard_keywords = {
            'tsunami': ['tsunami', 'tidal wave', 'giant wave', 'massive wave', 'wall of water'],
            'floods': ['flood', 'flooding', 'flooded', 'water overflow', 'inundation', 'submerged streets', 'overflowing river'],
            'oil_spill': ['oil', 'spill', 'petroleum', 'crude', 'slick', 'oil spill', 'black sheen'],
            'plastic_debris': [
                'plastic', 'garbage', 'trash', 'debris', 'waste', 'pollution', 'litter',
                'marine garbage', 'garbage spill', 'trash spill', 'marine garbage spill',
                'floating garbage', 'garbage patch', 'rubbish', 'waste spill', 'marine trash',
                'marine waste', 'marine debris'
            ],
            'coastal_erosion': ['erosion', 'eroded', 'beach loss', 'coastal damage', 'collapsed shoreline', 'retreating beach'],
            'storm_surge': ['storm surge', 'storm damage', 'hurricane surge', 'surge flooding'],
            'cyclone': ['cyclone', 'hurricane', 'typhoon', 'tropical storm'],
            'marine_life_distress': ['dead fish', 'dying', 'marine life', 'fish kill', 'beached whale', 'beached dolphin'],
            'algae_bloom': ['algae', 'bloom', 'green water', 'red tide', 'algal bloom'],
            'chemical_pollution': ['chemical', 'contamination', 'toxic', 'hazmat', 'industrial discharge'],
            'water_contamination': ['contaminated', 'polluted water', 'dirty water', 'sewage', 'wastewater']
        }

        for hazard, keywords in hazard_keywords.items():
            matched = any(keyword in description_lower for keyword in keywords)
            if matched:
                hazard_type = hazard
                # Confidence scales with specificity of match
                if hazard in ['tsunami', 'cyclone', 'storm_surge']:
                    hazard_confidence = 88
                elif hazard in ['floods', 'oil_spill']:
                    hazard_confidence = 82
                else:
                    hazard_confidence = 70
                break

        # Boost confidence when explicit human-provided hint matches the hazard
        if text_hint and hazard_type != 'other':
            hazard_confidence = max(hazard_confidence, 85)
        
        # Determine severity based on keywords
        severity = 'medium'
        if any(word in description_lower for word in ['severe', 'massive', 'catastrophic', 'disaster', 'emergency']):
            severity = 'critical'
            hazard_confidence = min(90, hazard_confidence + 15)
        elif any(word in description_lower for word in ['serious', 'significant', 'major', 'large']):
            severity = 'high'
            hazard_confidence = min(85, hazard_confidence + 10)
        elif any(word in description_lower for word in ['minor', 'small', 'light']):
            severity = 'low'
        
        # Simple AI detection (look for unnatural patterns in description)
        is_ai_generated = False
        ai_confidence = 20  # Default low confidence
        
        if any(word in description_lower for word in ['rendered', 'generated', 'digital', 'cgi', 'artificial']):
            is_ai_generated = True
            ai_confidence = 70
        
        return {
            'is_ai_generated': is_ai_generated,
            'ai_confidence': ai_confidence,
            'hazard_type': hazard_type,
            'hazard_confidence': hazard_confidence,
            'severity': severity,
            'description': description[:200],  # Limit description length
            'analysis': f"Image analysis: {description}. Detected hazard: {hazard_type} with {hazard_confidence}% confidence. Severity: {severity}."
        }
