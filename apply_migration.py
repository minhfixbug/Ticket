"""
Apply migration: Add is_active column to companies table.
"""
from app import create_app, db
from sqlalchemy import text

app = create_app()
with app.app_context():
    try:
        # Check if column already exists
        result = db.session.execute(text("SHOW COLUMNS FROM companies LIKE 'is_active'"))
        rows = result.fetchall()
        if len(rows) > 0:
            print("Column is_active already exists")
        else:
            db.session.execute(text("ALTER TABLE companies ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE"))
            db.session.commit()
            print("Column is_active added successfully")
    except Exception as e:
        print(f"Error: {e}")
