#!/usr/bin/env python
"""
Simple script to view the database structure and contents
"""
import sqlite3

# Connect to database
conn = sqlite3.connect('ocean_hazard.db')
cursor = conn.cursor()

# Get all tables
print("=" * 80)
print("DATABASE TABLES")
print("=" * 80)
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
tables = cursor.fetchall()

for table in tables:
    table_name = table[0]
    print(f"\n📊 Table: {table_name}")
    
    # Get row count
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    print(f"   Rows: {count}")
    
    # Get column info
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = cursor.fetchall()
    print(f"   Columns: {', '.join([col[1] for col in columns])}")

print("\n" + "=" * 80)
print(f"Total tables: {len(tables)}")
print("=" * 80)

# Community Validation Tables Details
print("\n\n" + "=" * 80)
print("COMMUNITY VALIDATION DATA")
print("=" * 80)

# Check if community validation tables exist
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%community%'")
cv_tables = cursor.fetchall()

if cv_tables:
    # Show community validations
    print("\n📋 Community Validations:")
    cursor.execute("""
        SELECT id, report_id, upvotes_count, downvotes_count, 
               is_validation_active, admin_decision 
        FROM reports_community_validation 
        LIMIT 10
    """)
    validations = cursor.fetchall()
    
    if validations:
        print(f"   ID | Report | Upvotes | Downvotes | Active | Decision")
        print("   " + "-" * 60)
        for v in validations:
            print(f"   {v[0]} | {v[1]} | {v[2]} | {v[3]} | {v[4]} | {v[5]}")
    else:
        print("   No validations found")
    
    # Show community votes
    print("\n🗳️  Community Votes:")
    cursor.execute("""
        SELECT id, validation_id, user_id, vote_type, 
               distance_from_report_km 
        FROM reports_community_vote 
        LIMIT 10
    """)
    votes = cursor.fetchall()
    
    if votes:
        print(f"   ID | Validation | User | Vote Type | Distance (km)")
        print("   " + "-" * 60)
        for v in votes:
            print(f"   {v[0]} | {v[1]} | {v[2]} | {v[3]} | {v[4]:.2f}")
    else:
        print("   No votes found")
else:
    print("\n⚠️  Community validation tables not found!")

# Reports overview
print("\n\n" + "=" * 80)
print("REPORTS OVERVIEW")
print("=" * 80)

cursor.execute("""
    SELECT id, report_type, status, verified, reporter_type 
    FROM reports_report 
    ORDER BY date_reported DESC 
    LIMIT 10
""")
reports = cursor.fetchall()

if reports:
    print(f"   ID | Type | Status | Verified | Reporter Type")
    print("   " + "-" * 70)
    for r in reports:
        print(f"   {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]}")
else:
    print("   No reports found")

# Users overview
print("\n\n" + "=" * 80)
print("USERS OVERVIEW")
print("=" * 80)

cursor.execute("""
    SELECT id, username, email, user_type, status 
    FROM users_customuser 
    LIMIT 10
""")
users = cursor.fetchall()

if users:
    print(f"   ID | Username | Email | Type | Status")
    print("   " + "-" * 70)
    for u in users:
        print(f"   {u[0]} | {u[1]} | {u[2]} | {u[3]} | {u[4]}")
else:
    print("   No users found")

conn.close()
print("\n✅ Database inspection complete!")
