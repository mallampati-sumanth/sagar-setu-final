"""
Free Vision API Classifier - Uses multiple free APIs with fallback
Works with: Hugging Face, Together AI, Replicate, Groq
"""
import os
import requests
from PIL import Image
import base64
import io

class FreeVisionClassifier:
    """
    Multi-provider image classifier using free APIs
    Automatically falls back if one service is down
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
    
    def __init__(self):
        """Initialize with available API keys"""
        # Try Django settings first
        try:
            from django.conf import settings
            self.hf_token = getattr(settings, 'HUGGINGFACE_TOKEN', None)
            self.together_key = getattr(settings, 'TOGETHER_API_KEY', None)
            self.replicate_token = getattr(settings, 'REPLICATE_API_TOKEN', None)
            self.groq_key = getattr(settings, 'GROQ_API_KEY', None)
        except:
            self.hf_token = None
            self.together_key = None
            self.replicate_token = None
            self.groq_key = None
        
        # Fallback to environment variables
        if not self.hf_token:
            self.hf_token = os.getenv('HUGGINGFACE_TOKEN')
        if not self.together_key:
            self.together_key = os.getenv('TOGETHER_API_KEY')
        if not self.replicate_token:
            self.replicate_token = os.getenv('REPLICATE_API_TOKEN')
        if not self.groq_key:
            self.groq_key = os.getenv('GROQ_API_KEY')
        
        # List of working Hugging Face models (updated regularly)
        self.hf_models = [
            "nlpconnect/vit-gpt2-image-captioning",
            "Salesforce/blip-image-captioning-base",
            "microsoft/git-base",
            "Salesforce/blip2-opt-2.7b",
        ]
    
    def analyze_image(self, image_path, text_hint=None):
        """
        Analyze image using available free APIs with automatic fallback
        """
        # Try each provider in order
        providers = [
            ('Hugging Face', self._analyze_with_huggingface),
            ('Together AI', self._analyze_with_together),
            ('Groq', self._analyze_with_groq),
            ('Replicate', self._analyze_with_replicate),
        ]
        
        last_error = None
        for provider_name, provider_func in providers:
            try:
                print(f"[INFO] Trying {provider_name}...")
                result = provider_func(image_path, text_hint)
                if result and result.get('description'):
                    print(f"[SUCCESS] {provider_name} worked!")
                    return result
            except Exception as e:
                print(f"[SKIP] {provider_name} failed: {e}")
                last_error = e
                continue
        
        # All providers failed - use text hint fallback
        print("[FALLBACK] All APIs failed, using text hint...")
        return self._fallback_analysis(text_hint, last_error)
    
    def _analyze_with_huggingface(self, image_path, text_hint=None):
        """Try Hugging Face API with multiple models"""
        if not self.hf_token:
            raise ValueError("HUGGINGFACE_TOKEN not configured")
        
        with open(image_path, "rb") as f:
            img_bytes = f.read()
        
        headers = {"Authorization": f"Bearer {self.hf_token}"}
        
        # Try each model until one works
        for model in self.hf_models:
            try:
                url = f"https://api-inference.huggingface.co/models/{model}"
                response = requests.post(url, headers=headers, data=img_bytes, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    description = None
                    
                    if isinstance(data, list) and data:
                        description = data[0].get('generated_text', '')
                    elif isinstance(data, dict):
                        description = data.get('generated_text', '')
                    
                    if description:
                        print(f"[HF] Model {model} returned: {description}")
                        return self._analyze_description(description, text_hint)
                
            except Exception as e:
                print(f"[HF] Model {model} failed: {e}")
                continue
        
        raise Exception("All Hugging Face models failed")
    
    def _analyze_with_together(self, image_path, text_hint=None):
        """Analyze with Together AI (Llama 3.2 Vision)"""
        if not self.together_key:
            raise ValueError("TOGETHER_API_KEY not configured")
        
        # Convert image to base64
        with open(image_path, "rb") as f:
            img_base64 = base64.b64encode(f.read()).decode('utf-8')
        
        url = "https://api.together.xyz/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.together_key}",
            "Content-Type": "application/json"
        }
        
        prompt = """Analyze this ocean/coastal image and describe what you see. Focus on:
- Any environmental hazards (oil spills, pollution, debris, flooding, etc.)
- Water conditions
- Visible damage or contamination
- Natural disasters (tsunami, cyclone, etc.)
Be specific and factual."""
        
        payload = {
            "model": "meta-llama/Llama-3.2-11B-Vision-Instruct-Turbo",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_base64}"}}
                    ]
                }
            ],
            "max_tokens": 200
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        description = data['choices'][0]['message']['content']
        print(f"[Together] Got: {description}")
        
        return self._analyze_description(description, text_hint)
    
    def _analyze_with_groq(self, image_path, text_hint=None):
        """Analyze with Groq Vision API"""
        if not self.groq_key:
            raise ValueError("GROQ_API_KEY not configured")
        
        # Convert image to base64
        with open(image_path, "rb") as f:
            img_base64 = base64.b64encode(f.read()).decode('utf-8')
        
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.groq_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "llama-3.2-11b-vision-preview",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Describe this image, focusing on any environmental hazards, water conditions, or disasters."},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_base64}"}}
                    ]
                }
            ],
            "max_tokens": 200
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        description = data['choices'][0]['message']['content']
        print(f"[Groq] Got: {description}")
        
        return self._analyze_description(description, text_hint)
    
    def _analyze_with_replicate(self, image_path, text_hint=None):
        """Analyze with Replicate API"""
        if not self.replicate_token:
            raise ValueError("REPLICATE_API_TOKEN not configured")
        
        # Replicate requires public URL or base64
        with open(image_path, "rb") as f:
            img_base64 = base64.b64encode(f.read()).decode('utf-8')
        
        url = "https://api.replicate.com/v1/predictions"
        headers = {
            "Authorization": f"Token {self.replicate_token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "version": "2e1dddc8621f72155f24cf2e0adbde548458d3cab9f00c0139eea840d0ac4746",  # BLIP
            "input": {
                "image": f"data:image/jpeg;base64,{img_base64}",
                "task": "image_captioning"
            }
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        
        # Replicate is async, we'd need to poll for results
        # For now, skip
        raise Exception("Replicate requires async polling (not implemented)")
    
    def _analyze_description(self, description, text_hint=None):
        """Analyze description to detect hazard type"""
        description_lower = description.lower()
        if text_hint:
            description_lower = f"{description_lower} {text_hint.lower()}"
        
        # Detect hazard type
        hazard_type = 'other'
        hazard_confidence = 40
        
        hazard_keywords = {
            'tsunami': ['tsunami', 'tidal wave', 'giant wave', 'massive wave'],
            'floods': ['flood', 'flooding', 'flooded', 'inundation', 'submerged'],
            'oil_spill': ['oil', 'spill', 'petroleum', 'crude', 'slick'],
            'plastic_debris': ['plastic', 'garbage', 'trash', 'debris', 'waste', 'litter'],
            'coastal_erosion': ['erosion', 'eroded', 'beach loss'],
            'storm_surge': ['storm surge', 'storm damage'],
            'cyclone': ['cyclone', 'hurricane', 'typhoon'],
            'marine_life_distress': ['dead fish', 'dying', 'fish kill'],
            'algae_bloom': ['algae', 'bloom', 'green water', 'red tide'],
            'chemical_pollution': ['chemical', 'toxic', 'contamination'],
            'water_contamination': ['contaminated', 'polluted water', 'sewage']
        }
        
        for hazard, keywords in hazard_keywords.items():
            if any(kw in description_lower for kw in keywords):
                hazard_type = hazard
                hazard_confidence = 85
                break
        
        # Detect severity
        severity = 'medium'
        if any(w in description_lower for w in ['severe', 'massive', 'catastrophic', 'disaster']):
            severity = 'critical'
        elif any(w in description_lower for w in ['serious', 'significant', 'major']):
            severity = 'high'
        elif any(w in description_lower for w in ['minor', 'small', 'light']):
            severity = 'low'
        
        # AI detection
        is_ai = any(w in description_lower for w in ['rendered', 'digital', 'cgi', 'artificial'])
        
        return {
            'is_ai_generated': is_ai,
            'ai_confidence': 70 if is_ai else 20,
            'hazard_type': hazard_type,
            'hazard_confidence': hazard_confidence,
            'severity': severity,
            'description': description[:200],
            'analysis': f"AI Analysis: {description}. Detected: {hazard_type} ({hazard_confidence}%). Severity: {severity}."
        }
    
    def _fallback_analysis(self, text_hint, error):
        """Fallback when all APIs fail"""
        description = text_hint or "Unable to analyze image"
        return self._analyze_description(description, text_hint)
