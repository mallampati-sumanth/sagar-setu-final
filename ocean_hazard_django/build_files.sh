#!/bin/bash

# Build script for Vercel deployment
pip install -r ocean_hazard_django/requirements.txt
python ocean_hazard_django/manage.py collectstatic --no-input --clear
