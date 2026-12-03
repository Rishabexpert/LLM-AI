from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class PropertyEntry(BaseModel):
    """
    A class that represents an entry for a property including its description and feedback.

    Attributes:
    - property_id: str - the id of the property
    - description: str - the description of the property
    - feedback: str - feedback for the property
    - created_at: Optional[datetime] - the datetime when the entry was created
    - updated_at: Optional[datetime] - the datetime when the entry was last updated
    """
    property_id: str
    description: str
    feedback: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class PropertyDescriptionDocument(BaseModel):
    """
    A class that represents a document containing property descriptions by a user.

    Attributes:
    - user_id: str - the id of the user who created the document
    - properties: List[PropertyEntry] - a list of PropertyEntry objects
    - created_at: Optional[datetime] - the datetime when the document was created
    - updated_at: Optional[datetime] - the datetime when the document was last updated
    """
    user_id: str
    properties: List[PropertyEntry]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None