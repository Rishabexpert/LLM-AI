from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime

class UserPreferences(BaseModel):
    """
    Defines the preferences of a user.
    
    Attributes:
    - tone: Optional[str] = Field(default="professional")
        The tone preferred by the user.
    - style: Optional[str] = Field(default="The user loves to add ...")
        The writing style preferred by the user.
    - preferred_keywords: Optional[List[str]] = []
        List of preferred keywords.
    - language_level: Optional[str] = Field(default="english")
        The language proficiency level preferred by the user.
    """
    tone: Optional[str] = Field(default="professional")
    style: Optional[str] = Field(default="The user loves to add ...")
    preferred_keywords: Optional[List[str]] = []
    language_level: Optional[str] = Field(default="english")

class UserProfileSchema(BaseModel):
    """
    Defines the schema for a user profile.
    
    Attributes:
    - user_id: str
        The unique identifier of the user.
    - name: str
        The name of the user.
    - preferences: UserPreferences
        The preferences of the user.
    - created_at: Optional[datetime]
        The datetime when the user profile was created.
    - updated_at: Optional[datetime]
        The datetime when the user profile was last updated.
    """
    user_id: str
    name: str
    preferences: UserPreferences
    created_at: Optional[datetime]
    updated_at: Optional[datetime]