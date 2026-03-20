from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import connect_to_mongo, close_mongo_connection
from app.routers import auth, fields, analysis
from app.routers import iot
from app.utils.mqtt_handler import start_mqtt, stop_mqtt

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    start_mqtt()   # ← starts MQTT in background
    print("🚀 Agricultural Satellite Analysis API + IoT started!")
    yield
    # Shutdown
    stop_mqtt()
    await close_mongo_connection()

app = FastAPI(
    title="Agricultural Satellite Analysis API",
    description="Complete API for field management and satellite-based crop & soil analysis using Copernicus data",
    version="2.0.0",
    redirect_slashes=False  # Add this line
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Event handlers
@app.on_event("startup")
async def startup_event():
    await connect_to_mongo()
    print("🚀 Agricultural Satellite Analysis API started successfully!")

@app.on_event("shutdown")
async def shutdown_event():
    await close_mongo_connection()

# Include routers
app.include_router(auth.router)
app.include_router(fields.router)
app.include_router(analysis.router)
app.include_router(iot.router)

@app.get("/")
async def root():
    return {
        "message": "Agricultural Satellite Analysis API with Soil Indices",
        "version": "2.0.0",
        "features": [
            "Vegetation indices (NDVI, EVI, NDWI, SAVI)",
            "Soil indices (BSI, NDSI, MSI, BI, RI)",
            "Soil moisture from Sentinel-1 SAR",
            "AI-powered recommendations",
            "Multi-temporal analysis"
        ],
        "docs": "/docs",
        "data_sources": [
            "Copernicus Sentinel-2 (optical)",
            "Copernicus Sentinel-1 (radar)"
        ]
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "api_version": "2.0.0",
        "satellite_service": "connected"
    }

# Dummy test routes
@app.get("/test/dummy-data")
async def get_dummy_data():
    """Test endpoint to verify Flutter-Backend connection"""
    return {
        "status": "success",
        "message": "Backend connection successful! 🎉",
        "timestamp": "2025-12-08T15:00:00",
        "data": {
            "total_fields": 5,
            "total_area": 45.75,
            "recent_analyses": [
                {
                    "id": "test_001",
                    "field_name": "North Field",
                    "date": "2025-12-08",
                    "ndvi": 0.756,
                    "soil_health": "Good",
                    "recommendation": "Continue current irrigation schedule"
                },
                {
                    "id": "test_002",
                    "field_name": "South Field",
                    "date": "2025-12-07",
                    "ndvi": 0.543,
                    "soil_health": "Fair",
                    "recommendation": "Increase fertilizer application"
                },
                {
                    "id": "test_003",
                    "field_name": "East Field",
                    "date": "2025-12-06",
                    "ndvi": 0.823,
                    "soil_health": "Excellent",
                    "recommendation": "Maintain current practices"
                }
            ],
            "weather": {
                "temperature": 28.5,
                "humidity": 65,
                "condition": "Partly Cloudy"
            },
            "alerts": [
                "Low soil moisture detected in Field 3",
                "Optimal planting conditions for next week"
            ]
        }
    }

@app.get("/test/simple")
async def simple_test():
    """Simplest possible test endpoint"""
    return {"message": "Hello from Backend!", "status": "working"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
