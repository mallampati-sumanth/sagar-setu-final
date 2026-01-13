#!/usr/bin/env python
# Fix UTF-8 encoding issues in home_new.html

file_path = 'templates/main/home_new.html'

# Read with BOM handling
with open(file_path, 'r', encoding='utf-8-sig') as f:
    content = f.read()

# Write without BOM
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print('✓ Successfully fixed encoding - removed BOM and saved as clean UTF-8')
