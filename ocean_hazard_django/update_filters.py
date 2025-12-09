# Python script to update filter button event listeners
import re

file_path = "templates/main/home_new.html"

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Find the old filter buttons section
old_filter_code = r"// Filter buttons\s*document\.querySelectorAll\('\.filter-btn'\)\.forEach\(btn => \{[\s\S]*?\}\);\s*\}\);"

# New filter buttons code with hazard type and verification status filtering
new_filter_code = """// Hazard Type Filter Buttons
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            
            currentHazardFilter = this.getAttribute('data-filter') || 'all';
            addMarkersToMap(currentStatusFilter, currentHazardFilter);
        });
    });
    
    // Verification Status Filter Buttons
    document.querySelectorAll('[data-status]').forEach(btn => {
        btn.addEventListener('click', function() {
            document.querySelectorAll('[data-status]').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            
            currentStatusFilter = this.getAttribute('data-status');
            addMarkersToMap(currentStatusFilter, currentHazardFilter);
        });
    });
    
    // Set verified button as active by default
    document.querySelector('[data-status="verified"]')?.classList.add('active');"""

content = re.sub(old_filter_code, new_filter_code, content, count=1)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("✓ Successfully updated filter button event listeners!")
