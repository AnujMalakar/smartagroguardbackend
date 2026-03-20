from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional

class Database:
    client: Optional[AsyncIOMotorClient] = None
    database = None

db_instance = Database()

async def connect_to_mongo():
    """Connect to MongoDB"""
    try:
        # MongoDB connection string
        MONGODB_URL = "mongodb://localhost:27017"
        DATABASE_NAME = "agrisat_db"
        
        db_instance.client = AsyncIOMotorClient(MONGODB_URL)
        db_instance.database = db_instance.client[DATABASE_NAME]
        
        # Test connection
        await db_instance.client.admin.command('ping')
        print("✅ Successfully connected to MongoDB!")
        
    except Exception as e:
        print(f"❌ Failed to connect to MongoDB: {e}")
        raise

async def close_mongo_connection():
    """Close MongoDB connection"""
    if db_instance.client:
        db_instance.client.close()
        print("🔌 MongoDB connection closed")

def get_database():
    """Get database instance"""
    return db_instance.database

# Create a direct reference to the database for easy access
db = db_instance
