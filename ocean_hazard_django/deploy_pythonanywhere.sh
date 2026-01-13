#!/bin/bash

# Sagarsetu PythonAnywhere Deployment Script
# Run this after uploading code to PythonAnywhere

echo "🚀 Starting Sagarsetu Deployment..."

# Set your PythonAnywhere username
USERNAME="yourusername"  # CHANGE THIS!

# Navigate to project directory
cd ~/sagar-setu-final/ocean_hazard_django || exit

echo "✅ Step 1: Creating virtual environment..."
python3.10 -m venv venv
source venv/bin/activate

echo "✅ Step 2: Installing dependencies..."
pip install --upgrade pip
pip install Django==5.2.6 djangorestframework pillow twilio python-telegram-bot google-generativeai deep-translator langdetect django-cors-headers python-decouple requests geopy huggingface_hub django-extensions scikit-learn numpy

echo "✅ Step 3: Running migrations..."
python manage.py migrate

echo "✅ Step 4: Collecting static files..."
python manage.py collectstatic --noinput

echo "✅ Step 5: Creating superuser (admin account)..."
echo "You'll be prompted to enter admin credentials:"
python manage.py createsuperuser

echo "✅ Step 6: Setting file permissions..."
chmod -R 755 media/
chmod -R 755 staticfiles/

echo ""
echo "🎉 Deployment preparation complete!"
echo ""
echo "📝 Next steps:"
echo "1. Configure Web App in PythonAnywhere dashboard"
echo "2. Set WSGI configuration file"
echo "3. Configure static files mapping:"
echo "   /static/ → /home/$USERNAME/sagar-setu-final/ocean_hazard_django/staticfiles/"
echo "   /media/  → /home/$USERNAME/sagar-setu-final/ocean_hazard_django/media/"
echo "4. Set virtualenv path: /home/$USERNAME/sagar-setu-final/ocean_hazard_django/venv"
echo "5. Reload web app"
echo ""
echo "🌐 Your site will be live at: https://$USERNAME.pythonanywhere.com"
echo ""
