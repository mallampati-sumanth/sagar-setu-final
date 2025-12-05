"""
Utility functions for reports app
"""
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from datetime import datetime
import os


def extract_gps_info(image_path):
    """
    Extract GPS information from image EXIF data
    """
    try:
        with Image.open(image_path) as image:
            exif_data = image._getexif()
            
            if not exif_data:
                return None
                
            gps_info = {}
            camera_info = {}
            
            for tag, value in exif_data.items():
                tag_name = TAGS.get(tag, tag)
                
                if tag_name == 'GPSInfo':
                    for gps_tag in value:
                        gps_tag_name = GPSTAGS.get(gps_tag, gps_tag)
                        gps_info[gps_tag_name] = value[gps_tag]
                        
                elif tag_name == 'Make':
                    camera_info['make'] = value
                elif tag_name == 'Model':
                    camera_info['model'] = value
                elif tag_name == 'DateTime':
                    try:
                        camera_info['datetime'] = datetime.strptime(value, '%Y:%m:%d %H:%M:%S')
                    except:
                        pass
            
            # Convert GPS coordinates
            latitude = get_decimal_from_dms(
                gps_info.get('GPSLatitude'),
                gps_info.get('GPSLatitudeRef')
            )
            
            longitude = get_decimal_from_dms(
                gps_info.get('GPSLongitude'),
                gps_info.get('GPSLongitudeRef')
            )
            
            gps_timestamp = None
            if 'GPSTimeStamp' in gps_info and 'GPSDateStamp' in gps_info:
                try:
                    date_str = gps_info['GPSDateStamp']
                    time_tuple = gps_info['GPSTimeStamp']
                    time_str = f"{int(time_tuple[0])}:{int(time_tuple[1])}:{int(time_tuple[2])}"
                    gps_timestamp = datetime.strptime(f"{date_str} {time_str}", '%Y:%m:%d %H:%M:%S')
                except:
                    pass
            
            return {
                'latitude': latitude,
                'longitude': longitude,
                'timestamp': gps_timestamp,
                'camera_make': camera_info.get('make', ''),
                'camera_model': camera_info.get('model', ''),
                'photo_datetime': camera_info.get('datetime')
            }
            
    except Exception as e:
        print(f"Error extracting GPS info: {e}")
        return None


def get_decimal_from_dms(dms, ref):
    """
    Convert GPS coordinates from DMS (degrees, minutes, seconds) to decimal
    """
    if not dms or not ref:
        return None
        
    try:
        degrees = float(dms[0])
        minutes = float(dms[1])
        seconds = float(dms[2])
        
        decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)
        
        if ref in ['S', 'W']:
            decimal = -decimal
            
        return decimal
    except:
        return None


def validate_geotag_authenticity(report_lat, report_lon, image_lat, image_lon, tolerance=0.01):
    """
    Validate that the geotagged image location matches the reported location
    within a reasonable tolerance (default 0.01 degrees ~ 1km)
    """
    if not all([report_lat, report_lon, image_lat, image_lon]):
        return False
        
    lat_diff = abs(float(report_lat) - float(image_lat))
    lon_diff = abs(float(report_lon) - float(image_lon))
    
    return lat_diff <= tolerance and lon_diff <= tolerance


def is_recent_photo(photo_datetime, max_days=7):
    """
    Check if the photo was taken recently (within max_days)
    """
    if not photo_datetime:
        return True  # If no timestamp, assume it's valid
        
    days_diff = (datetime.now() - photo_datetime).days
    return days_diff <= max_days