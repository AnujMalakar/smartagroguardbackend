from fastapi import APIRouter, HTTPException, status, Query
from typing import List
from app.models.field import Field, FieldCreate, Coordinate
from app.database import get_database
from bson import ObjectId
from datetime import datetime

router = APIRouter(prefix="/fields", tags=["Fields"])

@router.post("", response_model=Field, status_code=status.HTTP_201_CREATED)
async def create_field(field: FieldCreate, user_id: str = Query(...)):
    """Create a new field"""
    
    db = get_database()
    
    field_dict = field.model_dump()
    field_dict["user_id"] = user_id
    field_dict["created_at"] = datetime.utcnow()
    field_dict["updated_at"] = datetime.utcnow()
    
    # Convert Coordinate objects to dicts
    field_dict["location"] = {
        "latitude": field.location.latitude,
        "longitude": field.location.longitude
    }
    field_dict["boundary"] = [
        {"latitude": coord.latitude, "longitude": coord.longitude}
        for coord in field.boundary
    ]
    
    result = await db.fields.insert_one(field_dict)
    created_field = await db.fields.find_one({"_id": result.inserted_id})
    
    # Convert to response format
    created_field["id"] = str(created_field.pop("_id"))
    
    # Convert location dict to Coordinate object
    if isinstance(created_field.get("location"), dict):
        created_field["location"] = Coordinate(**created_field["location"])
    
    # Convert boundary dicts to Coordinate objects
    if isinstance(created_field.get("boundary"), list):
        created_field["boundary"] = [
            Coordinate(**coord) if isinstance(coord, dict) else coord
            for coord in created_field["boundary"]
        ]
    
    return Field(**created_field)

@router.get("/user/{user_id}", response_model=List[Field])
async def get_user_fields(user_id: str):
    """Get all fields for a user"""
    
    db = get_database()
    
    fields = []
    cursor = db.fields.find({"user_id": user_id})
    
    async for field in cursor:
        field["id"] = str(field.pop("_id"))
        
        # Convert location dict to Coordinate object
        if isinstance(field.get("location"), dict):
            field["location"] = Coordinate(**field["location"])
        
        # Convert boundary dicts to Coordinate objects
        if isinstance(field.get("boundary"), list):
            field["boundary"] = [
                Coordinate(**coord) if isinstance(coord, dict) else coord
                for coord in field["boundary"]
            ]
        
        fields.append(Field(**field))
    
    return fields

@router.get("/{field_id}", response_model=Field)
async def get_field(field_id: str):
    """Get a specific field"""
    
    db = get_database()
    
    try:
        field = await db.fields.find_one({"_id": ObjectId(field_id)})
        if not field:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Field not found"
            )
        
        field["id"] = str(field.pop("_id"))
        
        # Convert location dict to Coordinate object
        if isinstance(field.get("location"), dict):
            field["location"] = Coordinate(**field["location"])
        
        # Convert boundary dicts to Coordinate objects
        if isinstance(field.get("boundary"), list):
            field["boundary"] = [
                Coordinate(**coord) if isinstance(coord, dict) else coord
                for coord in field["boundary"]
            ]
        
        return Field(**field)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid field ID: {str(e)}"
        )

@router.put("/{field_id}", response_model=Field)
async def update_field(field_id: str, field_update: FieldCreate):
    """Update a field"""
    
    db = get_database()
    
    try:
        existing_field = await db.fields.find_one({"_id": ObjectId(field_id)})
        if not existing_field:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Field not found"
            )
        
        update_dict = field_update.model_dump()
        update_dict["updated_at"] = datetime.utcnow()
        
        # Convert location and boundary
        update_dict["location"] = {
            "latitude": field_update.location.latitude,
            "longitude": field_update.location.longitude
        }
        update_dict["boundary"] = [
            {"latitude": coord.latitude, "longitude": coord.longitude}
            for coord in field_update.boundary
        ]
        
        await db.fields.update_one(
            {"_id": ObjectId(field_id)},
            {"$set": update_dict}
        )
        
        updated_field = await db.fields.find_one({"_id": ObjectId(field_id)})
        updated_field["id"] = str(updated_field.pop("_id"))
        
        # Convert location dict to Coordinate object
        if isinstance(updated_field.get("location"), dict):
            updated_field["location"] = Coordinate(**updated_field["location"])
        
        # Convert boundary dicts to Coordinate objects
        if isinstance(updated_field.get("boundary"), list):
            updated_field["boundary"] = [
                Coordinate(**coord) if isinstance(coord, dict) else coord
                for coord in updated_field["boundary"]
            ]
        
        return Field(**updated_field)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to update field: {str(e)}"
        )

@router.delete("/{field_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_field(field_id: str):
    """Delete a field"""
    
    db = get_database()
    
    try:
        result = await db.fields.delete_one({"_id": ObjectId(field_id)})
        if result.deleted_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Field not found"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to delete field: {str(e)}"
        )
