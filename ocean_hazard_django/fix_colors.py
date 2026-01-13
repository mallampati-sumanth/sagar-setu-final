#!/usr/bin/env python3
"""
Color replacement script to fix visibility issues
"""
import os
import re

def replace_colors_in_file(filepath):
    """Replace problematic violet/purple colors with ocean-themed alternatives"""
    
    # Color mappings for better visibility
    replacements = {
        '#667eea': '#0066cc',   # violet -> ocean blue
        '#764ba2': '#20b2aa',   # purple -> teal
        '#1e3c72': '#0066cc',   # dark blue -> ocean blue
        '#7e22ce': '#20b2aa',   # violet -> teal
        '#2a5298': '#0080ff',   # medium blue -> bright blue
        'rgba(102, 126, 234': 'rgba(0, 102, 204',  # violet alpha -> blue alpha
        'rgba(118, 75, 162': 'rgba(32, 178, 170',  # purple alpha -> teal alpha
        'rgba(30, 60, 114': 'rgba(0, 102, 204',    # dark blue alpha -> ocean blue alpha
        'rgba(126, 34, 206': 'rgba(32, 178, 170',  # violet alpha -> teal alpha
    }
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Apply replacements
        for old_color, new_color in replacements.items():
            content = content.replace(old_color, new_color)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            
        print(f"✅ Fixed colors in: {filepath}")
        
    except Exception as e:
        print(f"❌ Error processing {filepath}: {e}")

def main():
    """Main function to process all templates"""
    
    # Define template directories and files to process
    template_paths = [
        'templates/main/profile.html',
        'templates/admin/reports/ml_dashboard.html', 
        'templates/admin/reports/detailed_ml_analysis.html',
        'templates/admin/reports/batch_ml_analysis.html',
        'static/admin/css/ml_analysis.css',
    ]
    
    print("🎨 Starting color replacement for better visibility...")
    print("=" * 60)
    
    for template_path in template_paths:
        full_path = os.path.join('d:/projects/sagarsetu/ocean_hazard_django', template_path)
        if os.path.exists(full_path):
            replace_colors_in_file(full_path)
        else:
            print(f"⚠️  File not found: {full_path}")
    
    print("=" * 60)
    print("🎨 Color replacement completed!")
    print("\n✨ Changes made:")
    print("   • Violet (#667eea) → Ocean Blue (#0066cc)")
    print("   • Purple (#764ba2) → Teal (#20b2aa)")
    print("   • Dark Navy (#1e3c72) → Ocean Blue (#0066cc)")
    print("   • Violet (#7e22ce) → Teal (#20b2aa)")
    print("   • Updated all alpha channel colors accordingly")
    print("\n🎯 This should fix button and text field visibility issues!")

if __name__ == "__main__":
    main()