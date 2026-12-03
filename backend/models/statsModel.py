"""This module defines data models for different statistics related to description generation."""

from pydantic import Field, BaseModel
from datetime import datetime
from typing import List, Dict

class DailyStat(BaseModel):
    """Model to represent daily statistics"""
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    count: int = Field(default=0, description="Number of descriptions generated on this date")

class Stars(BaseModel):
    """Model to represent statistics related to stars"""
    tone: str
    total: int
    avg: float
    each: Dict[str, int]

class GenerationStats(BaseModel):
    """Model to represent aggregated generation statistics"""
    total_descriptions: int = Field(default=0, description="Total number of descriptions generated")
    daily_stats: List[DailyStat] = Field(default_factory=list, description="List of daily description counts")
    stars: List[Stars]
    last_updated: datetime = Field(default_factory=datetime.utcnow, description="Timestamp of last update")
    
    class Settings:
        name = "stats"  # MongoDB collection name