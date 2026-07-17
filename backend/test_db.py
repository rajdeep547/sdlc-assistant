"""
Test PostgreSQL connection.
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

from app.core.database import engine, init_db
from app.core.config import settings

def test_connection():
    print("🚀 Testing PostgreSQL Connection...")
    print(f"📊 Database: {settings.DATABASE_URL}")
    
    try:
        # Test connection
        with engine.connect() as conn:
            result = conn.execute("SELECT version()")
            print("✅ Connection successful!")
            print(f"📝 Version: {result.fetchone()[0][:50]}...")
        
        # Initialize tables
        init_db()
        print("✅ Tables created successfully!")
        
        # Verify tables
        with engine.connect() as conn:
            result = conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
            tables = [row[0] for row in result]
            print(f"📋 Tables: {tables}")
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("\n💡 Troubleshooting:")
        print("1. Check port: psql -U postgres -p 5433")
        print("2. Verify database exists: psql -U postgres -p 5433 -c \"\\l\" | findstr sdlc_db")
        print("3. Check .env: cat .env | findstr DATABASE_URL")

if __name__ == "__main__":
    test_connection()