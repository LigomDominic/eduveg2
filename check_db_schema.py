"""
Check database schema to verify columns exist
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from sqlalchemy import text

def check_schema():
    """Check if school_admin_id column exists"""
    with app.app_context():
        try:
            # Check schools table columns
            result = db.session.execute(text("PRAGMA table_info(schools)"))
            columns = [row[1] for row in result]
            print("Schools table columns:")
            for col in columns:
                print(f"  - {col}")
            
            if 'school_admin_id' in columns:
                print("\nschool_admin_id column EXISTS in schools table")
            else:
                print("\nschool_admin_id column MISSING in schools table")
                print("Running migration...")
                db.session.execute(text("ALTER TABLE schools ADD COLUMN school_admin_id INTEGER"))
                db.session.commit()
                print("Column added successfully!")
            
            # Check database file location
            db_uri = app.config['SQLALCHEMY_DATABASE_URI']
            print(f"\nDatabase URI: {db_uri}")
            
            # Verify the column works
            try:
                test_query = db.session.execute(text("SELECT school_admin_id FROM schools LIMIT 1"))
                print("Column query test: SUCCESS")
            except Exception as e:
                print(f"Column query test: FAILED - {e}")
            
        except Exception as e:
            print(f"Error: {e}")

if __name__ == '__main__':
    check_schema()

