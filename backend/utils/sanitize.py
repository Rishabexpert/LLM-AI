import json, unicodedata
from typing import Dict, List, Set
from typing import List, Dict, Any
from bson import ObjectId
from datetime import datetime

from backend.schemas.PropertyInputModel import PropertyInputModel

def sanitize_input_fields(data: Dict[str, Any]) -> Dict[str, str]:
    """
    Converts all input values in the property input dictionary to safe strings.
    Handles booleans, numerics, None, and lists intelligently.
    :param data: Input dictionary
    :return: Sanitized dictionary of strings
    """
    sanitized = {}

    for key, value in data.items():
        if value is None:
            continue  
        elif isinstance(value, bool):
            sanitized[key] = "Yes" if value else "No"
        elif isinstance(value, (int, float)):
            sanitized[key] = str(value)
        elif isinstance(value, list):
            filtered_items = [str(item).strip() for item in value if item not in [None, ""]]
            sanitized[key] = ", ".join(filtered_items)
        else:
            sanitized[key] = str(value).strip()

    return sanitized

def sanitize_features(features: List[Any]) -> List[str]:
    """
    Cleans the features list by:
    - Flattening nested lists
    - Removing null/empty/invalid entries
    - Normalizing Unicode characters (e.g., nbsp, zero-width)
    - Stripping whitespace
    :param features: List of features
    :return: Cleaned list of strings
    """
    flattened = []
    for item in features:
        if isinstance(item, list):
            flattened.extend(item)
        else:
            flattened.append(item)

    cleaned = []
    for f in flattened:
        if f in [None, "", [], {}, False]:
            continue
        try:
            normalized = unicodedata.normalize("NFKC", str(f))
            normalized = normalized.replace("\u00a0", " ").replace("\u200b", "").strip()
            if normalized:
                cleaned.append(normalized)
        except Exception:
            continue  

    return cleaned

def format_input_to_text(data: dict) -> str:
    """
    Formats input data to text according to specified fields.
    :param data: Input data
    :return: Formatted text output
    """
    def section(title: str, fields: list) -> str:
        lines = []
        for label, key in fields:
            value = data.get(key)
            if value not in [None, "", []]:  
                lines.append(f"{label}: {value}")
        return f"\n[{title}]\n" + "\n".join(lines) if lines else ""

    location_info = []
    if data.get("StreetDirSuffix"):
        location_info.append(data["StreetDirSuffix"])
    if data.get("City"):
        location_info.append(data["City"])
    if data.get("SubdivisionName"):
        location_info.append(f"beautiful community of {data['SubdivisionName']}")
    location_line = "Located in " + ", ".join(location_info) if location_info else ""

    lot_size_acres = ""
    if data.get("AcreageYN") in [True, "true", "True", "Yes", "yes"]:
        if data.get("LotSizeAcres"):
            lot_size_acres = f"Lot Size (Acres): {data['LotSizeAcres']}"

    sections = [
        ("LOCATION", [
            ("Location", location_line)
        ]),
        ("STRUCTURE DETAILS", [
            ("Property Type", "PropertyType"),
            ("Property Sub-Type", "PropertySubType"),
            ("Structure Type", "StructureType"),
            ("Architectural Style", "ArchitecturalStyle"),
            ("New Construction", "NewConstructionYN"),
            ("Condo Type", "CondoType"),
            ("Levels", "Levels")
        ]),
        ("BEDROOMS & BATHROOMS", [
            ("Bedrooms Total", "BedroomsTotal"),
            ("Bedrooms Above Grade", "BedrmsAboveGrade"),
            ("Bedrooms Below Grade", "BedroomsBelowGrade"),
            ("Full Bathrooms", "BathroomsFull"),
            ("Half Bathrooms", "BathRoomsHalf"),
            ("Total Bathrooms", "BathroomsTotalInteger"),
            ("Ensuite", "EnsuiteYN"),
            ("Four Pc Ensuite Bath", "FourPcEnsuiteBath"),
            ("Five Pc Ensuite Bath", "FivePcEnsuiteBath"),
            ("Six Pc Ensuite Bath", "SixPcEnsuiteBath"),
            ("Three Pc Ensuite Bath", "ThreePcEnsuiteBath"),
            ("Two Pc Ensuite Bath", "TwoPcEnsuiteBath")
        ]),
        ("LIVING AREA", [
            ("Living Area (SF)", "LivingAreaSF"),
            ("Above Grade Finished Area (SF)", "AboveGradeFinishedAreaSF"),
            ("Below Grade Finished Area (SF)", "BelowGradeFinishedAreaSF"),
            ("Main Level Finished Area (SF)", "MainLevelFinishedAreaSF"),
            ("Lower Level Finished Area (SF)", "LowerFinishedAreaSF"),
            ("Upper Level Finished Area (SF)", "UpperLevelFinishedAreaSF")
        ]),
        ("BASEMENT", [
            ("Basement", "Basement"),
            ("Basement Development", "BasementDev")
        ]),
        ("GARAGE & PARKING", [
            ("Garage", "GarageYN"),
            ("Garage Spaces", "GarageSpaces"),
            ("Garage Dimensions", "GarageDim"),
            ("Parking Type", "ParkingType"),
            ("Total Parking", "ParkingTotal")
        ]),
        ("INTERIOR", [
            ("Flooring", "Flooring"),
            ("Interior Features", "InteriorFeatures"),
            ("Laundry Features", "LaundryFeatures"),
            ("Cooling", "Cooling")
        ]),
        ("FIREPLACE", [
            ("Fireplaces Total", "FireplacesTotal"),
            ("Fireplace Fuel", "FireplaceFuel"),
            ("Fireplace Features", "FireplaceFeatures"),
            ("Fireplace Location", "FireplaceLocation")
        ]),
        ("EXTERIOR & LOT", [
            ("Lot Features", "LotFeatures"),
            ("Lot Size (Sq Ft)", "LotSizeSquareFeet"),
        ] + ([("Lot Size (Acres)", "LotSizeAcres")] if lot_size_acres else [])),
        ("ADDITIONAL", [
            ("Suite", "Suite"),
            ("Other Equipment", "OtherEquipment"),
            ("Association Amenities", "AssociationAmenities"),
            ("Community Features", "CommunityFeatures"),
            ("Warranty", "Warranty")
        ])
    ]

    result = "\n".join(filter(None, (section(title, fields) for title, fields in sections)))
    return result.strip()

def clean_and_parse_json(raw_content: str) -> dict:
    """
    Cleans and parses raw JSON content.
    :param raw_content: Raw content to be cleaned and parsed
    :return: Parsed dictionary
    """
    raw_content = raw_content.strip()
    
    if raw_content.startswith("```json"):
        raw_content = raw_content[len("```json"):].strip()
    elif raw_content.startswith("```"):
        raw_content = raw_content[len("```"):].strip()

    if raw_content.endswith("```"):
        raw_content = raw_content[:-3].strip()

    
    try:
        return json.loads(raw_content)
    except json.JSONDecodeError as e:
        print("JSON parse error:", e)
        print("Raw content:", raw_content)
        return {}

def convert_property_input(new_data: PropertyInputModel) -> dict:
    """
    Convert property input model to dictionary for output.
    :param new_data: Property input model
    :return: Converted dictionary output
    """
    input_dict = new_data.input
    output_text = new_data.output

    input_str_parts = []
    for k, v in input_dict.items():
        if isinstance(v, list):
            input_str_parts.append(f"{k}: {v}")
        elif isinstance(v, bool):  
            input_str_parts.append(f"{k}: {1 if v else 0}")
        else:
            input_str_parts.append(f"{k}: {v}")

    formatted_input_str = ", ".join(input_str_parts)
    return {"input": formatted_input_str, "output": output_text}

def serialize_doc(doc):
    """
    Recursively convert MongoDB documents into JSON-serializable dicts.
    :param doc: MongoDB document
    :return: JSON-serializable dict representing the document
    """
    if isinstance(doc, ObjectId):
        return str(doc)
    if isinstance(doc, datetime):
        return doc.isoformat()
    if isinstance(doc, list):
        return [serialize_doc(x) for x in doc]
    if isinstance(doc, dict):
        return {k: serialize_doc(v) for k, v in doc.items()}
    return doc