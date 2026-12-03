from motor.motor_asyncio import AsyncIOMotorClient
from fastapi import FastAPI
import os

MONGODB_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
client = AsyncIOMotorClient(MONGODB_URI)
db = client["property_ai_db"]
property_collection = db["property_descriptions"]
user_collection = db["users"]
llm_collection = db["llm_descriptions"]
stats_collection = db["stats"]

async def ping_mongo():
    """Ping MongoDB to check the connection status.

    This function pings MongoDB to verify the connection status.
    
    Returns:
    bool: True if successful, False otherwise
    str: Error message if connection fails
    """
    try:
        await client.admin.command("ping")
        return True, None
    except Exception as e:
        return False, str(e)