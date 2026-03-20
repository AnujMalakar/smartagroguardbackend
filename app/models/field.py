from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class Coordinate(BaseModel):
    """Geographic coordinate"""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)

class FieldCreate(BaseModel):
    """Schema for creating a new field"""
    name: str = Field(..., min_length=1, max_length=100)
    location: Coordinate
    area: float = Field(..., gt=0)
    crop_type: Optional[str] = None
    boundary: List[Coordinate]  # This should be 'boundary', not 'polygon'

class Field(BaseModel):
    """Field model with all fields"""
    id: str
    user_id: str
    name: str
    location: Coordinate
    area: float
    crop_type: Optional[str] = None
    boundary: List[Coordinate]  # This should be 'boundary', not 'polygon'
    created_at: datetime
    updated_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "user_id": "507f1f77bcf86cd799439012",
                "name": "North Field",
                "location": {
                    "latitude": 28.6139,
                    "longitude": 77.2090
                },
                "area": 5.5,
                "crop_type": "Rice",
                "boundary": [
                    {"latitude": 28.6139, "longitude": 77.2090},
                    {"latitude": 28.6140, "longitude": 77.2091},
                    {"latitude": 28.6141, "longitude": 77.2090}
                ],
                "created_at": "2025-12-08T10:00:00",
                "updated_at": "2025-12-08T10:00:00"
            }
        }
