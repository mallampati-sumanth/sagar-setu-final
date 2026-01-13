import logging
import requests
import json
from typing import Optional, Dict, Any, Tuple
from io import BytesIO
from PIL import Image, ExifTags
from PIL.ExifTags import TAGS, GPSTAGS
import pillow_heif
from django.conf import settings

logger = logging.getLogger(__name__)

# Register HEIF opener with Pillow
pillow_heif.register_heif_opener()


def extract_exif_data(image_bytes: bytes) -> Dict[str, Any]:
    """Extract EXIF data from image bytes"""
    try:
        image = Image.open(BytesIO(image_bytes))
        exif_data = {}
        
        if hasattr(image, '_getexif') and image._getexif() is not None:
            exif = image._getexif()
            
            for tag_id, value in exif.items():
                tag = TAGS.get(tag_id, tag_id)
                
                # Handle GPS data separately
                if tag == 'GPSInfo':
                    gps_data = {}
                    for gps_tag_id, gps_value in value.items():
                        gps_tag = GPSTAGS.get(gps_tag_id, gps_tag_id)
                        gps_data[gps_tag] = gps_value
                    exif_data['GPSInfo'] = gps_data
                else:
                    # Convert non-serializable types to strings
                    if isinstance(value, (bytes, tuple)):
                        value = str(value)
                    elif hasattr(value, '__dict__'):
                        value = str(value)
                    
                    exif_data[tag] = value
        
        return exif_data
    
    except Exception as e:
        logger.error(f"Error extracting EXIF data: {e}")
        return {}


def extract_gps_from_exif(exif_data: Dict[str, Any]) -> Optional[Dict[str, float]]:
    """Extract GPS coordinates from EXIF data"""
    try:
        gps_info = exif_data.get('GPSInfo', {})
        if not gps_info:
            return None
        
        # Get GPS coordinates
        gps_latitude = gps_info.get('GPSLatitude')
        gps_latitude_ref = gps_info.get('GPSLatitudeRef')
        gps_longitude = gps_info.get('GPSLongitude')
        gps_longitude_ref = gps_info.get('GPSLongitudeRef')
        
        if not all([gps_latitude, gps_latitude_ref, gps_longitude, gps_longitude_ref]):
            return None
        
        # Convert GPS coordinates to decimal degrees
        lat = convert_to_degrees(gps_latitude)
        lon = convert_to_degrees(gps_longitude)
        
        # Apply reference direction
        if gps_latitude_ref.upper() == 'S':
            lat = -lat
        if gps_longitude_ref.upper() == 'W':
            lon = -lon
        
        # Get altitude if available
        altitude = None
        gps_altitude = gps_info.get('GPSAltitude')
        if gps_altitude:
            altitude = float(gps_altitude)
            gps_altitude_ref = gps_info.get('GPSAltitudeRef', 0)
            if gps_altitude_ref == 1:  # Below sea level
                altitude = -altitude
        
        return {
            'latitude': lat,
            'longitude': lon,
            'altitude': altitude
        }
    
    except Exception as e:
        logger.error(f"Error extracting GPS from EXIF: {e}")
        return None


def convert_to_degrees(value) -> float:
    """Convert GPS coordinates to decimal degrees"""
    try:
        d, m, s = value
        return float(d) + float(m) / 60.0 + float(s) / 3600.0
    except (ValueError, TypeError, ZeroDivisionError):
        return 0.0


def validate_image(image_bytes: bytes, max_size_mb: int = 10) -> bool:
    """Validate image submission"""
    try:
        # Check file size
        size_mb = len(image_bytes) / (1024 * 1024)
        if size_mb > max_size_mb:
            logger.warning(f"Image too large: {size_mb:.2f}MB")
            return False
        
        # Try to open and validate image
        image = Image.open(BytesIO(image_bytes))
        
        # Check image format
        if image.format not in ['JPEG', 'PNG', 'WEBP', 'HEIF', 'HEIC']:
            logger.warning(f"Unsupported image format: {image.format}")
            return False
        
        # Check image dimensions (minimum size check)
        width, height = image.size
        if width < 100 or height < 100:
            logger.warning(f"Image too small: {width}x{height}")
            return False
        
        # Check if image is corrupted
        image.verify()
        
        return True
    
    except Exception as e:
        logger.error(f"Image validation failed: {e}")
        return False


def reverse_geocode(latitude: float, longitude: float) -> Optional[Dict[str, Any]]:
    """Reverse geocode coordinates to get address information"""
    try:
        # Use OpenStreetMap Nominatim for reverse geocoding (free)
        url = "https://nominatim.openstreetmap.org/reverse"
        params = {
            'lat': latitude,
            'lon': longitude,
            'format': 'json',
            'addressdetails': 1,
            'extratags': 1,
            'namedetails': 1
        }
        
        headers = {
            'User-Agent': 'OceanHazardMonitoring/1.0 (Contact: admin@example.com)'
        }
        
        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        if 'display_name' in data:
            return {
                'formatted_address': data['display_name'],
                'country': data.get('address', {}).get('country'),
                'state': data.get('address', {}).get('state'),
                'city': data.get('address', {}).get('city') or data.get('address', {}).get('town') or data.get('address', {}).get('village'),
                'postcode': data.get('address', {}).get('postcode'),
                'raw_data': data
            }
    
    except requests.RequestException as e:
        logger.error(f"Reverse geocoding request failed: {e}")
    except Exception as e:
        logger.error(f"Reverse geocoding error: {e}")
    
    return None


def is_coastal_location(latitude: float, longitude: float, max_distance_km: float = 50.0) -> bool:
    """Check if location is within specified distance from coast"""
    try:
        # This is a simplified check - in production, you might want to use
        # a more sophisticated coastal proximity database or API
        
        # For India, check if coordinates are near known coastal areas
        india_coastal_bounds = {
            'west_coast': {'lat_range': (8.0, 23.0), 'lon_range': (68.0, 77.0)},
            'east_coast': {'lat_range': (8.0, 22.0), 'lon_range': (77.0, 93.0)},
            'south_coast': {'lat_range': (8.0, 12.0), 'lon_range': (77.0, 80.0)}
        }
        
        for coast, bounds in india_coastal_bounds.items():
            lat_min, lat_max = bounds['lat_range']
            lon_min, lon_max = bounds['lon_range']
            
            if lat_min <= latitude <= lat_max and lon_min <= longitude <= lon_max:
                return True
        
        return False
    
    except Exception as e:
        logger.error(f"Error checking coastal location: {e}")
        return True  # Default to allowing submission


def analyze_image_hazard_type(image_bytes: bytes, user_prompt: str = "") -> Dict[str, Any]:
    """Analyze image to determine potential hazard type (basic implementation)"""
    try:
        # This is a placeholder for AI-based image analysis
        # In production, you would integrate with ML models or computer vision APIs
        
        analysis = {
            'detected_hazards': [],
            'confidence_scores': {},
            'suggested_severity': 'medium',
            'analysis_notes': 'Basic keyword analysis performed'
        }
        
        # Simple keyword-based analysis of user prompt
        prompt_lower = user_prompt.lower()
        
        hazard_keywords = {
            'cyclone': ['cyclone', 'hurricane', 'storm', 'wind', 'damage'],
            'tsunami': ['tsunami', 'wave', 'surge', 'flooding'],
            'flood': ['flood', 'water', 'submerged', 'overflow'],
            'erosion': ['erosion', 'eroded', 'cliff', 'beach', 'sand'],
            'pollution': ['pollution', 'oil', 'waste', 'debris', 'plastic'],
            'oil_spill': ['oil', 'spill', 'slick', 'contamination'],
            'algae_bloom': ['algae', 'bloom', 'green', 'red tide']
        }
        
        for hazard_type, keywords in hazard_keywords.items():
            matches = sum(1 for keyword in keywords if keyword in prompt_lower)
            if matches > 0:
                analysis['detected_hazards'].append(hazard_type)
                analysis['confidence_scores'][hazard_type] = min(matches / len(keywords), 1.0)
        
        # Determine severity based on keywords
        high_severity_keywords = ['severe', 'major', 'critical', 'emergency', 'dangerous']
        if any(keyword in prompt_lower for keyword in high_severity_keywords):
            analysis['suggested_severity'] = 'high'
        
        return analysis
    
    except Exception as e:
        logger.error(f"Error analyzing image: {e}")
        return {'detected_hazards': [], 'confidence_scores': {}, 'suggested_severity': 'medium'}


def create_image_thumbnail(image_bytes: bytes, max_size: Tuple[int, int] = (300, 300)) -> bytes:
    """Create thumbnail from image bytes"""
    try:
        image = Image.open(BytesIO(image_bytes))
        
        # Create thumbnail
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        # Save thumbnail to bytes
        thumb_io = BytesIO()
        image.save(thumb_io, format='JPEG', quality=85, optimize=True)
        thumb_io.seek(0)
        
        return thumb_io.getvalue()
    
    except Exception as e:
        logger.error(f"Error creating thumbnail: {e}")
        return image_bytes  # Return original if thumbnail creation fails


def extract_image_metadata(image_bytes: bytes) -> Dict[str, Any]:
    """Extract comprehensive metadata from image"""
    try:
        image = Image.open(BytesIO(image_bytes))
        
        metadata = {
            'format': image.format,
            'mode': image.mode,
            'size': image.size,
            'has_transparency': 'transparency' in image.info,
            'file_size_bytes': len(image_bytes),
            'file_size_mb': len(image_bytes) / (1024 * 1024)
        }
        
        # Add EXIF data
        exif_data = extract_exif_data(image_bytes)
        if exif_data:
            metadata['exif'] = exif_data
            
            # Extract GPS data
            gps_data = extract_gps_from_exif(exif_data)
            if gps_data:
                metadata['gps'] = gps_data
        
        # Add basic image statistics
        if image.mode in ['RGB', 'RGBA']:
            # Convert to RGB if needed
            if image.mode == 'RGBA':
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                rgb_image.paste(image, mask=image.split()[-1])  # Use alpha channel as mask
                image = rgb_image
            
            # Get color statistics
            colors = image.getcolors(maxcolors=256*256*256)
            if colors:
                metadata['dominant_colors'] = len(colors)
                metadata['most_common_color'] = colors[0][1] if colors else None
        
        return metadata
    
    except Exception as e:
        logger.error(f"Error extracting image metadata: {e}")
        return {'error': str(e)}


def format_location_display(latitude: float, longitude: float, address: str = None) -> str:
    """Format location for display"""
    try:
        coords = f"{latitude:.6f}, {longitude:.6f}"
        
        if address:
            # Shorten address if too long
            if len(address) > 100:
                address = address[:97] + "..."
            return f"{coords}\n{address}"
        
        return coords
    
    except Exception as e:
        logger.error(f"Error formatting location: {e}")
        return "Location unavailable"


def validate_indian_coordinates(latitude: float, longitude: float) -> bool:
    """Validate if coordinates are within Indian territory (including coastal areas)"""
    try:
        # India's approximate bounding box (including territorial waters)
        india_bounds = {
            'lat_min': 6.0,   # Southernmost point (including Lakshadweep)
            'lat_max': 37.0,  # Northernmost point
            'lon_min': 68.0,  # Westernmost point
            'lon_max': 97.5   # Easternmost point (including Andaman & Nicobar)
        }
        
        return (india_bounds['lat_min'] <= latitude <= india_bounds['lat_max'] and
                india_bounds['lon_min'] <= longitude <= india_bounds['lon_max'])
    
    except Exception as e:
        logger.error(f"Error validating coordinates: {e}")
        return True  # Default to allowing if validation fails