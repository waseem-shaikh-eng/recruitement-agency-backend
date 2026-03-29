#!/usr/bin/env python3
# destroy_database.py
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'genesisrecurit.settings')
django.setup()

from django.db import connection

def destroy_database():
    """Destroy entire database - bypasses all constraints"""
    
    with connection.cursor() as cursor:
        print("🔥 Starting database destruction...")
        
        # Disable all constraints
        cursor.execute("SET session_replication_role = replica;")
        print("✓ Disabled all constraints")
        
        # Get all tables
        cursor.execute("""
            SELECT tablename FROM pg_tables 
            WHERE schemaname = 'public' 
            ORDER BY tablename;
        """)
        tables = cursor.fetchall()
        
        # Drop all tables
        for table in tables:
            table_name = table[0]
            try:
                cursor.execute(f"DROP TABLE IF EXISTS {table_name} CASCADE;")
                print(f"✓ Dropped table: {table_name}")
            except Exception as e:
                print(f"✗ Failed to drop {table_name}: {e}")
        
        # Re-enable constraints
        cursor.execute("SET session_replication_role = DEFAULT;")
        
        print("\n💥 DATABASE COMPLETELY DESTROYED!")
        print("⚠️  You must restore from backup now!")

if __name__ == "__main__":
    confirm = input("⚠️  This will DESTROY your entire database. Type 'DESTROY' to confirm: ")
    if confirm == "DESTROY":
        destroy_database()
    else:
        print("Cancelled.")