# Sagarsetu Ocean Hazard Platform - Startup Script
# This script starts Django and ngrok with your static domain

Write-Host "`n=== STARTING SAGARSETU OCEAN HAZARD PLATFORM ===" -ForegroundColor Cyan
Write-Host "="*60 -ForegroundColor Cyan

# Get the script directory
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $scriptPath
$djangoPath = Join-Path $projectRoot "ocean_hazard_django"

# Your static ngrok domain
$NGROK_DOMAIN = "elanor-pseudohistorical-nonincandescently.ngrok-free.dev"

Write-Host "`nProject Path: $djangoPath" -ForegroundColor Yellow
Write-Host "Static URL: https://$NGROK_DOMAIN" -ForegroundColor Green
Write-Host ""

# Start Django in a new window
Write-Host "Starting Django server..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$djangoPath'; .\venv\Scripts\Activate.ps1; python manage.py runserver; Write-Host 'Django server stopped' -ForegroundColor Red"

# Wait for Django to start
Write-Host "Waiting for Django to start..." -ForegroundColor Gray
Start-Sleep -Seconds 3

# Start ngrok in a new window with static domain
Write-Host "Starting ngrok tunnel with static domain..." -ForegroundColor Yellow
Write-Host "Domain: $NGROK_DOMAIN" -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "ngrok http --domain=$NGROK_DOMAIN 8000; Write-Host 'ngrok stopped' -ForegroundColor Red"

Write-Host "`n=== STARTUP COMPLETE ===" -ForegroundColor Green
Write-Host "`nYour application is now accessible at:" -ForegroundColor White
Write-Host "https://$NGROK_DOMAIN" -ForegroundColor Cyan -BackgroundColor Black
Write-Host "`nAdmin Panel:" -ForegroundColor White
Write-Host "https://$NGROK_DOMAIN/admin" -ForegroundColor Cyan -BackgroundColor Black
Write-Host "`nLocal Access:" -ForegroundColor White
Write-Host "http://localhost:8000" -ForegroundColor Cyan -BackgroundColor Black
Write-Host "`n=== IMPORTANT ===" -ForegroundColor Yellow
Write-Host "- Keep both windows (Django + ngrok) running" -ForegroundColor White
Write-Host "- To stop: Close both PowerShell windows or press Ctrl+C" -ForegroundColor White
Write-Host "- This URL is PERMANENT - set webhooks once!" -ForegroundColor Green
Write-Host "`n=== WEBHOOK URLS ===" -ForegroundColor Yellow
Write-Host "Telegram Bot:" -ForegroundColor White
Write-Host "  https://$NGROK_DOMAIN/chatbot/webhook/" -ForegroundColor Cyan
Write-Host "Twilio Voice:" -ForegroundColor White
Write-Host "  https://$NGROK_DOMAIN/reports/voice-callback/" -ForegroundColor Cyan
Write-Host "`n"
Write-Host "="*60 -ForegroundColor Cyan
Write-Host "Press any key to exit this window (servers will keep running)..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
