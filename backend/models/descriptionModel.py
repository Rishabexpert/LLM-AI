from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from bson import ObjectId


class PyObjectId(ObjectId):
    """
    Subclass of ObjectId to handle validation.

    This class is used to validate ObjectId values.
    """

    @classmethod
    def __get_validators__(cls):
        """
        Get validators method for validation.

        Yields the validation method for ObjectId values.
        """
        yield cls.validate

    @classmethod
    def validate(cls, v):
        """
        Validation method for ObjectId values.

        Validates the input value to ensure it is a valid ObjectId.
        
        Args:
            v: Input value to validate.

        Returns:
            Returns the validated ObjectId or raises ValueError.

        Raises:
            ValueError: If the input value is not a valid ObjectId.
        """
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)


class LLMDescriptionEntry(BaseModel):
    """
    Model class for LLM Description Entry.

    Represents an entry in the LLM description.
    """

    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    tone: str
    generated_description: str
    star: int


class LLMPropertyEntry(BaseModel):
    """
    Model class for LLM Property Entry.

    Represents a property entry in the LLM.
    """

    property_data: dict
    description: List[LLMDescriptionEntry]
    metadata: Optional[dict] = {}


class LLMPropertyDescription(BaseModel):
    """
    Model class for LLM Property Description.

    Represents the description of a property in LLM.
    """

    user_id: str
    property: LLMPropertyEntry
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)