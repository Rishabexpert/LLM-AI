"""
This module contains routes for user-related operations using FastAPI.
"""

from fastapi import APIRouter, HTTPException, Query, Request
from backend.models.userModel import UserProfileSchema
from backend.utils.call_llm import call_ollama
from backend.utils.db import user_collection, ping_mongo, stats_collection, llm_collection
from backend.utils.sanitize import serialize_doc
from datetime import datetime
from bson import ObjectId
from typing import Optional
from dotenv import load_dotenv
import os

load_dotenv()

router = APIRouter()

@router.post("/users", summary="Create a new user", tags=["Users"])
async def create_user(user: UserProfileSchema):
    """
    Create a new user.

    Parameters:
    - user: UserProfileSchema object containing user details.

    Returns:
    - Dictionary with success message, user ID, and status.
    
    Raises:
    - HTTPException with status code 400 if user already exists.
    """
    
    if await user_collection.find_one({"user_id": user.user_id}):
        raise HTTPException(status_code=400, detail="User already exists.")

    user_data = user.dict()
    user_data["created_at"] = datetime.utcnow()
    user_data["updated_at"] = datetime.utcnow()

    await user_collection.insert_one(user_data)
    return {"message": "User created successfully", "data": user.user_id, "status": "success"}


async def get_user_by_id(user_id: str) -> dict:
    """
    Get user by user ID.

    Parameters:
    - user_id: User ID string.

    Returns:
    - Dictionary containing user details.

    Raises:
    - HTTPException with status code 404 if user not found.
    """
    user = await user_collection.find_one({"user_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user["_id"] = str(user["_id"])  
    return user

@router.get("/user/{user_id}", summary="Get a user by ID", tags=["Users"])
async def fetch_user_by_id(user_id: str):
    """
    Fetch user details by user ID.

    Parameters:
    - user_id: User ID string.

    Returns:
    - Dictionary with success status, user data, and success message.
    """
    user = await get_user_by_id(user_id)
    return {"status": "success", "data": user, "message": "User fetched successfully"}

@router.get("/properties/{user_id}", summary="Get all properties for a user", tags=["Properties"])
async def get_user_properties(
    user_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(5, ge=1, le=50, description="Number of items per page (default 5)"),
    response_id: Optional[str] = Query(None, description="Optional response ID to fetch a single property")
):
    """
    Get properties for a user based on user ID.

    Parameters:
    - user_id: User ID string.
    - page: Page number for pagination.
    - limit: Number of items per page.
    - response_id: Optional response ID for fetching a single property.

    Returns:
    - Response data with properties and pagination details.

    Raises:
    - HTTPException with status code 400 if response_id format is invalid.
    - HTTPException with status code 404 if property response is not found.
    - HTTPException with status code 404 if no property descriptions are found for the user.
    """
    
    if response_id:
        try:
            response_obj_id = ObjectId(response_id)
        except:
            raise HTTPException(status_code=400, detail="Invalid response_id format")

        doc = await llm_collection.find_one({"_id": response_obj_id, "user_id": user_id})
        if not doc:
            raise HTTPException(status_code=404, detail="Property response not found")

        return {
            "data": {
                "page": 1,
                "limit": 1,
                "total_responses": 1,
                "total_pages": 1,
                "properties": serialize_doc(doc)
            },
            "status": "success",
            "message": "Property response fetched successfully"
        }

    
    skip = (page - 1) * limit
    cursor = llm_collection.find(
        {"user_id": user_id}
    ).sort("created_at", -1).skip(skip).limit(limit)

    docs = await cursor.to_list(length=limit)
    docs = [serialize_doc(d) for d in docs]

    if not docs:
        raise HTTPException(status_code=404, detail="No property descriptions found for this user")

    total = await llm_collection.count_documents({"user_id": user_id})
    total_pages = (total + limit - 1) // limit

    return {
        "data": {
            "page": page,
            "limit": limit,
            "total_responses": total,
            "total_pages": total_pages,
            "properties": docs
        },
        "status": "success",
        "message": "Properties fetched successfully"
    }

@router.get('/health', tags=["Health Check"])
def index():
    """
    Check the health status of the backend.

    Returns:
    - Dictionary with a message indicating backend live status.
    """
    return {'message': 'Backend Live on 31 October 2025!'}

@router.get('/mongo-status', tags=["Health Check"])
async def mongo_status():
    """
    Check the status of the MongoDB connection.

    Returns:
    - Dictionary with connection status and error message.
    """
    connected, error = await ping_mongo()
    if connected:
        return {
            "message": "connected",
            "error": error
        }
    else:
        return {
            "message": "disconnected",
            "error": error
        }
    
    
@router.get(
    "/talk",
    summary="Talk to Raw model",
    tags=["Health Check"]
)
async def talk_to_model(message: str):
    """
    Simple endpoint to test communication with the LLM model.
    """
    response = await call_ollama("",message,"")
    return {
        "data": {
            "response": response
        },
        "message": "Model responded successfully",
        "status": "success"
    }
    
EXAMPLE_SCHEMA = {
    "BedroomsTotal": None,
    "BathroomsTotal": None,
    "City": None,
    "StateOrProvince": None,
    "PropertyType": None,
    "PropertySubType": None,
    "ListPrice": None,
    "ExteriorFeatures": [],
    "InteriorFeatures": [],
    "Appliances": []
}
        

# @router.post("/extract_attributes", summary="Extract property attributes from user query", tags=["Search"])
# async def extract_attributes(query: str ):

#     # 💡 Prompt the LLM to extract attributes in strict JSON
#     prompt = f"""
# You are a property search attribute extractor.
# Given the user query below, extract only the key features that match this schema:
# {list(EXAMPLE_SCHEMA.keys())}

# Return only a valid JSON. 
# If something isn't mentioned, use null or an empty list.

# Example:
# Input: "2 bedroom apartment with balcony in Calgary under 500k"
# Output:
# {{
#   "BedroomsTotal": 2,
#   "BathroomsTotal": null,
#   "City": "Calgary",
#   "StateOrProvince": "Alberta",
#   "PropertyType": "Residential",
#   "PropertySubType": "Apartment",
#   "ListPrice": 500000,
#   "ExteriorFeatures": ["Balcony"],
#   "InteriorFeatures": [],
#   "Appliances": []
# }}

# Now extract for this:
# "{query}"
# """

#     result = call_ollama2(prompt)
#     return {"data": result}