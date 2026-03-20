from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, date


class VegetationIndices(BaseModel):
    ndvi: float
    evi: float
    ndwi: float
    savi: float


class SoilIndices(BaseModel):
    bsi: float
    ndsi: float
    msi: float
    bi: float
    ri: float


class SoilMoisture(BaseModel):
    vv: float
    vh: float
    estimated_moisture: float


class AnalysisResult(BaseModel):
    date: date
    vegetation_indices: VegetationIndices
    soil_indices: SoilIndices
    soil_moisture: Optional[SoilMoisture] = None
    cloud_coverage: Optional[float] = None  # ✅ CHANGED: Now optional
    recommendation: Optional[str] = None
    
    class Config:
        json_encoders = {
            date: lambda v: v.isoformat() if v else None,
        }


class AnalysisCreate(BaseModel):
    field_id: str
    user_id: str
    start_date: date
    end_date: date
    include_soil_moisture: bool = False


class AnalysisResponse(BaseModel):
    id: str
    field_id: str
    user_id: str
    start_date: date
    end_date: date
    results: List[dict]
    created_at: datetime
    recommendations: List[str] = []

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
            date: lambda v: v.isoformat() if v else None,
        }
