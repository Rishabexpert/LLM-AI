"""
Module for handling rating updates and stats queries.

This module defines APIs for updating ratings of property descriptions and fetching stats data for the last 7 days.

Attributes:
    router (APIRouter): FastAPI router instance for defining API operations.
    UpdateStarsRequest (BaseModel): Pydantic model for update ratings request.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict
from bson import ObjectId
from datetime import datetime, timedelta

from backend.utils.db import property_collection, user_collection, llm_collection, stats_collection

router = APIRouter()


class UpdateStarsRequest(BaseModel):
    """
    Pydantic Model: Represents the request payload for updating stars.

    Attributes:
        response_id (str): ID of the property response.
        ratings (Dict[str, float]): Dictionary of ratings for descriptions.
    """
    response_id: str
    ratings: Dict[str, float]  

@router.post("/update-ratings", tags=["Stats"])
async def update_stars(payload: UpdateStarsRequest):
    """
    Update ratings for property descriptions based on the payload.

    Args:
        payload (UpdateStarsRequest): Request payload containing response ID and ratings.

    Returns:
        dict: Updated message, data, and status.
    """
    property_id = ObjectId(payload.response_id)

    property_doc = await llm_collection.find_one({"_id": property_id})
    if not property_doc:
        raise HTTPException(status_code=404, detail="Property not found")

    updated = False
    for desc in property_doc["property"]["description"]:
        desc_id_str = str(desc["_id"])
        if desc_id_str in payload.ratings:
            desc["star"] = payload.ratings[desc_id_str]
            updated = True

    if updated:
        await llm_collection.update_one(
            {"_id": property_id},
            {
                "$set": {
                    "property.description": property_doc["property"]["description"],
                    "updated_at": datetime.utcnow()
                }
            }
        )

    stats_doc = await stats_collection.find_one({})
    if not stats_doc:
        raise HTTPException(status_code=404, detail="Stats document not found")

    for desc in property_doc["property"]["description"]:
        desc_id_str = str(desc["_id"])
        if desc_id_str in payload.ratings:
            tone = desc["tone"]
            star_value = round(float(payload.ratings[desc_id_str]), 2)

            tone_stat = next((s for s in stats_doc["stars"] if s["tone"] == tone), None)
            if tone_stat:
                tone_stat["each"][str(star_value)] = tone_stat["each"].get(str(star_value), 0) + 1
                tone_stat["total"] += 1
                tone_stat["avg"] = sum(
                    float(k) * v for k, v in tone_stat["each"].items()
                ) / tone_stat["total"]
            else:
                stats_doc["stars"].append({
                    "tone": tone,
                    "total": 1,
                    "avg": star_value,
                    "each": {str(star_value): 1}
                })

    await stats_collection.update_one(
        {"_id": stats_doc["_id"]},
        {"$set": {"stars": stats_doc["stars"], "last_updated": datetime.utcnow()}}
    )

    return {
        "message": "Ratings updated successfully",
        "data": {"response_id": payload.response_id, "ratings": payload.ratings},
        "status": "success"
    }


@router.get("/last-7-days", tags=["Stats"])
async def get_last_7_days_stats():
    """
    Retrieve stats data for the last 7 days.

    Returns:
        dict: Data related to total descriptions, daily stats, stars, last updated time, and status.
    """
    stats_doc = await stats_collection.find_one({})
    if not stats_doc:
        raise HTTPException(status_code=404, detail="Stats not found")

    today = datetime.utcnow().date()
    cutoff_date = today - timedelta(days=6)

    filtered_daily_stats = [
        ds for ds in stats_doc.get("daily_stats", [])
        if datetime.strptime(ds["date"], "%Y-%m-%d").date() >= cutoff_date
    ]

    return {
        "data": {
            "total_descriptions": stats_doc.get("total_descriptions", 0),
            "daily_stats": filtered_daily_stats,
            "stars": stats_doc.get("stars", []),
            "last_updated": stats_doc.get("last_updated")
        },
        "status": "success",
        "message": "Stats fetched successfully"
    }
