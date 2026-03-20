from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import List
from app.models.analysis import AnalysisCreate, AnalysisResponse
from app.database import get_database
from app.services.satellite_service import satellite_service
from app.services.recommendation_service import recommendation_service
from bson import ObjectId
from datetime import datetime, date
from fastapi import status

router = APIRouter(prefix="/analysis", tags=["Satellite Analysis"])

@router.post("", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    analysis: AnalysisCreate,
    background_tasks: BackgroundTasks,
    db=Depends(get_database)
):
    """Request satellite analysis for a field"""
    field = await db.fields.find_one({"_id": ObjectId(analysis.field_id)})
    
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    
    field["id"] = str(field["_id"])
    
    try:
        print(f"🛰️ Starting analysis for field: {field['name']}")
        
        results = await satellite_service.calculate_indices(
            field=field,
            start_date=analysis.start_date,
            end_date=analysis.end_date,
            include_soil_moisture=analysis.include_soil_moisture
        )
        
        print(f"✅ Received {len(results)} results from satellite service")
        
        # ✅ Convert AnalysisResult Pydantic models to dicts for MongoDB
        results_dict = []
        for result in results:
            result_data = result.model_dump()
            
            # Convert date to ISO string
            if isinstance(result_data.get('date'), date):
                result_data['date'] = result_data['date'].isoformat()
            
            results_dict.append(result_data)
        
        # Generate recommendations (pass Pydantic models, not dicts)
        recommendations = recommendation_service.generate_recommendations(
            results,  # ✅ Pass original Pydantic models
            crop_type=field.get("crop_type")
        )
        
        print(f"📝 Generated {len(recommendations)} recommendations")
        
        # Store analysis in database
        analysis_dict = {
            "field_id": analysis.field_id,
            "user_id": analysis.user_id,
            "start_date": analysis.start_date.isoformat(),
            "end_date": analysis.end_date.isoformat(),
            "results": results_dict,  # ✅ Store as dicts
            "created_at": datetime.utcnow()
        }
        
        print(f"💾 Saving analysis to MongoDB...")
        result = await db.analyses.insert_one(analysis_dict)
        created_analysis = await db.analyses.find_one({"_id": result.inserted_id})
        created_analysis["id"] = str(created_analysis["_id"])
        
        print(f"✅ Analysis saved successfully with ID: {created_analysis['id']}")
        
        return AnalysisResponse(
            **created_analysis,
            recommendations=recommendations
        )
        
    except Exception as e:
        print(f"❌ Error processing satellite data: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing satellite data: {str(e)}")


@router.get("/field/{field_id}", response_model=List[AnalysisResponse])
async def get_field_analyses(field_id: str, db=Depends(get_database)):
    """Get all analyses for a specific field"""
    field = await db.fields.find_one({"_id": ObjectId(field_id)})
    
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    
    cursor = db.analyses.find({"field_id": field_id}).sort("created_at", -1)
    analyses = await cursor.to_list(length=50)
    
    response_list = []
    for analysis in analyses:
        analysis["id"] = str(analysis["_id"])
        
        # ✅ Convert date strings back to date objects
        if isinstance(analysis.get('start_date'), str):
            analysis['start_date'] = date.fromisoformat(analysis['start_date'])
        if isinstance(analysis.get('end_date'), str):
            analysis['end_date'] = date.fromisoformat(analysis['end_date'])
        
        # ✅ Convert result dates (keep as dicts for now)
        for result in analysis.get('results', []):
            if isinstance(result.get('date'), str):
                result['date'] = date.fromisoformat(result['date'])
        
        # ✅ Generate recommendations from dict results
        recommendations = recommendation_service.generate_recommendations(
            analysis["results"],  # ✅ Pass dicts (service now handles both)
            crop_type=field.get("crop_type")
        )
        
        response_list.append(AnalysisResponse(**analysis, recommendations=recommendations))
    
    return response_list


@router.get("/user/{user_id}", response_model=List[AnalysisResponse])
async def get_user_analyses(user_id: str, db=Depends(get_database)):
    """Get all analyses for a user"""
    cursor = db.analyses.find({"user_id": user_id}).sort("created_at", -1)
    analyses = await cursor.to_list(length=100)
    
    response_list = []
    for analysis in analyses:
        analysis["id"] = str(analysis["_id"])
        
        # Convert dates
        if isinstance(analysis.get('start_date'), str):
            analysis['start_date'] = date.fromisoformat(analysis['start_date'])
        if isinstance(analysis.get('end_date'), str):
            analysis['end_date'] = date.fromisoformat(analysis['end_date'])
        
        for result in analysis.get('results', []):
            if isinstance(result.get('date'), str):
                result['date'] = date.fromisoformat(result['date'])
        
        field = await db.fields.find_one({"_id": ObjectId(analysis["field_id"])})
        recommendations = recommendation_service.generate_recommendations(
            analysis["results"],
            crop_type=field.get("crop_type") if field else None
        )
        response_list.append(AnalysisResponse(**analysis, recommendations=recommendations))
    
    return response_list


@router.get("/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(analysis_id: str, db=Depends(get_database)):
    """Get a specific analysis"""
    analysis = await db.analyses.find_one({"_id": ObjectId(analysis_id)})
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    analysis["id"] = str(analysis["_id"])
    
    # Convert dates
    if isinstance(analysis.get('start_date'), str):
        analysis['start_date'] = date.fromisoformat(analysis['start_date'])
    if isinstance(analysis.get('end_date'), str):
        analysis['end_date'] = date.fromisoformat(analysis['end_date'])
    
    for result in analysis.get('results', []):
        if isinstance(result.get('date'), str):
            result['date'] = date.fromisoformat(result['date'])
    
    field = await db.fields.find_one({"_id": ObjectId(analysis["field_id"])})
    recommendations = recommendation_service.generate_recommendations(
        analysis["results"],
        crop_type=field.get("crop_type") if field else None
    )
    
    return AnalysisResponse(**analysis, recommendations=recommendations)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_analysis(analysis_id: str, db=Depends(get_database)):
    """Delete an analysis"""
    result = await db.analyses.delete_one({"_id": ObjectId(analysis_id)})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    return None
