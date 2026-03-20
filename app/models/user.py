from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

class UserCreate(BaseModel):
    """Schema for creating a new user"""
    email: EmailStr
    full_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = None

class User(BaseModel):
    """User model with all fields"""
    id: str
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "email": "farmer@example.com",
                "full_name": "John Doe",
                "phone": "+1234567890",
                "created_at": "2025-12-08T10:00:00",
                "updated_at": "2025-12-08T10:00:00"
            }
        }
   
   