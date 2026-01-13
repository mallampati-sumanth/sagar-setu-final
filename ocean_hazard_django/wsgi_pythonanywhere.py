"""
WSGI Configuration for PythonAnywhere
Copy this entire file content to your WSGI configuration file in PythonAnywhere

IMPORTANT: Replace 'yourusername' with your actual PythonAnywhere username
"""

import os
import sys

# ===== CHANGE THIS =====
# Replace 'yourusername' with your actual PythonAnywhere username
path = '/home/yourusername/sagar-setu-final/ocean_hazard_django'
# =======================

if path not in sys.path:
    sys.path.insert(0, path)

# Set the Django settings module
os.environ['DJANGO_SETTINGS_MODULE'] = 'ocean_hazard_platform.settings'

# Load environment variables from .env file
from pathlib import Path
env_path = Path(path) / '.env'
if env_path.exists():
    from dotenv import load_dotenv
    load_dotenv(env_path)

# Initialize Django WSGI application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
