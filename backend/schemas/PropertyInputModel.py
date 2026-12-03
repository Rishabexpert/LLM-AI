import json
from typing import Dict, List, Set
from pydantic import BaseModel, Field
from typing import List, Dict, Any

# Model to represent input data for the property description generation
class PropertyInputModel(BaseModel):
    input: Dict[str, Any] = Field(
        ...,
        example={
            "BedroomsTotal": 2,
            "BathroomsFull": 2,
            "BathroomsHalf": 0,
            "BathroomsTotal": 2,
            "BedroomsBelowGrade": 0.0,
            "BedrmsAboveGrade": 2,
            "Appliances": [
                "Electric Cooktop",
                "Garage Control(s)",
                "Microwave",
                "Range Hood",
                "Refrigerator",
                "Washer/Dryer Stacked",
                "Window Coverings"
            ],
            "ArchitecturalStyle": "Single Level Unit",
            "ConstructionMaterials": "Concrete",
            "FireplacesTotal": 0.0,
            "Cooling": "CAIR",
            "Flooring": "Laminate, Tile",
            "InteriorFeatures": [
                "High Ceilings", "Kitchen Island", "No Animal Home",
                "No Smoking Home", "Quartz Counters"
            ],
            "LaundryFeatures": "In Unit",
            "Levels": "Single Level Unit",
            "GarageYN": 0,
            "ParkingType": "Underground",
            "ParkingTotal": 1.0,
            "ExteriorFeatures": ["Balcony", "Courtyard", "Outdoor Grill", "Storage"],
            "Roof": "Tar/Gravel",
            "PatioAndPorchFeatures": ["Rooftop Patio", "See Remarks"],
            "StructureType": "High Rise (5+ Stories)",
            "PropertyType": "Residential",
            "PropertySubType": "Apartment",
            "OwnerName": "DEAN SMALES",
            "StreetAddress": "615 6 Avenue",
            "City": "Calgary",
            "SubdivisionName": "6",
            "PostalCode": "T2G 1S2",
            "StateOrProvince": "Alberta",
            "UnparsedAddress": "1002, 615 6 Avenue SE",
            "Latitude": 51.046613759,
            "Longitude": -114.049996268,
            "LivingArea": 704.8,
            "SqFtTotal": 704.8,
            "AcreageYN": 0.0,
            "ListPrice": 419900.0,
            "CurrentPrice": 419900.0,
            "NewConstructionYN": 0.0,
            "CondoType": "Conventional Condo"
        }
    )
    output: str = Field(
        ...,
        example="Discover the pinnacle of urban living in the prestigious Verve building..."
        # Output generated description based on input property features
    )
    user_id: str = Field(
        ...,
        example="123456789"
        # User ID of the user generating the property description
    )
    property_id: str = Field(
        ...,
        example="prop_123456789"
        # ID of the property for which description is being generated
    )
    feedback: str = Field(
        ...,
        example="The description was very engaging and informative."
        # Feedback provided for the generated property description
    )

# Model to represent input data for property features and description generation options
class PropertyInput(BaseModel):
    input: Dict = Field(
        ..., 
        description="Flat dictionary of property listing features (e.g., City, BedroomsTotal, Appliances, etc.)"
        # Detailed description of property features in a flat dictionary format
    )
    tone: str = Field(
        default="luxury",
        description="Desired writing tone for the generated description. Supported values: luxury, family_friendly, investor, minimalist_modern, professional, creative, seo_optimized",
        examples=["luxury", "family_friendly", "professional"]
        # Tone preference for the writing style of the generated property description
    )
    features: List[str] = Field(
        default=[],
        description="List of features to include in the generated description. If empty, all features will be included."
        # List of specific features to include in the generated description
    )
    user_id: str = Field(
        ...,
        description="User ID of the user generating the property description."
        # ID of the user creating the property description
    )