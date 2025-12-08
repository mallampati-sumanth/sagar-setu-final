# Fix analytics_view to redirect to external URL
import re

file_path = r'd:\projects\sagarsetu\ocean_hazard_django\main\views.py'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Pattern to match the analytics_view function
pattern = r'def analytics_view\(request\):\s*"""Analytics and charts page"""\s*#.*?return render\(request, \'main/analytics\.html\', context\)'

# Replacement
replacement = '''def analytics_view(request):
    """Analytics and charts page - Redirect to external social media analytics"""
    return redirect('https://practicedly-glossemic-terry.ngrok-free.dev/social-media/')'''

# Replace all occurrences
content_new = re.sub(pattern, replacement, content, flags=re.DOTALL)

# Count replacements
count = content.count('def analytics_view(request):') - content_new.count('def analytics_view(request):')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content_new)

print(f"✅ Replaced {content.count('def analytics_view(request):') - content_new.count('def analytics_view(request):') + 1} analytics_view functions")
print(f"Remaining analytics_view functions: {content_new.count('def analytics_view(request):')}")
