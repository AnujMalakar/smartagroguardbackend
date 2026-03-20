# app/routers/iot.py
from fastapi import APIRouter, HTTPException
from typing import List, Dict
from app.database import get_database
from datetime import datetime, timedelta
from bson import ObjectId
import random

router = APIRouter(prefix="/iot", tags=["IoT Sensors"])

@router.get("/fields/{field_id}/recent")
async def get_recent_sensor_readings(
    field_id: str,
    limit: int = 20,
    hours: int = 24
):
    db = get_database()
    collection = db["sensor_readings"]

    since = datetime.utcnow() - timedelta(hours=hours)

    cursor = collection.find({
        "field_id": field_id,
        "timestamp": {"$gte": since}
    }).sort("timestamp", -1).limit(limit)

    readings = await cursor.to_list(length=limit)

    # Convert ObjectId to str and datetime to ISO string
    for r in readings:
        if "_id" in r:
            r["_id"] = str(r["_id"])
        if "timestamp" in r and isinstance(r["timestamp"], datetime):
            r["timestamp"] = r["timestamp"].isoformat() + "Z"
        if "created_at" in r and isinstance(r["created_at"], datetime):
            r["created_at"] = r["created_at"].isoformat() + "Z"

    return {
        "field_id": field_id,
        "readings": readings,
        "count": len(readings)
    }

@router.get("/fields/{field_id}/summary")
async def get_sensor_summary(field_id: str, hours: int = 24):
    db = get_database()
    collection = db["sensor_readings"]

    since = datetime.utcnow() - timedelta(hours=hours)

    pipeline = [
        {"$match": {"field_id": field_id, "timestamp": {"$gte": since}}},
        {"$group": {
            "_id": None,
            "avg_moisture": {"$avg": "$moisture_percent"},
            "avg_temperature": {"$avg": "$temperature_c"},
            "min_moisture": {"$min": "$moisture_percent"},
            "max_moisture": {"$max": "$moisture_percent"},
            "readings_count": {"$sum": 1}
        }}
    ]

    result = await collection.aggregate(pipeline).to_list(1)

    if not result:
        return {"message": "No data in last period"}

    summary = result[0]
    summary.pop("_id", None)
    return summary


# ───────────────────────────────────────────────
# NEW ROUTE: Insert dummy/test data
# ───────────────────────────────────────────────
@router.post("/test/insert-dummy/{field_id}")
async def insert_dummy_readings(
    field_id: str,
    count: int = 10,
    max_hours_back: int = 48
):
    """
    Temporary route to insert dummy sensor readings for testing.
    
    Example usage:
    POST /iot/test/insert-dummy/507f1f77bcf86cd799439011?count=15&max_hours_back=24
    
    Returns the number of inserted documents and sample timestamps.
    """
    if count < 1 or count > 100:
        raise HTTPException(status_code=400, detail="Count must be between 1 and 100")

    db = get_database()
    collection = db["sensor_readings"]

    base_time = datetime.utcnow()
    inserted_timestamps = []

    for i in range(count):
        # Random realistic values
        moisture = round(random.uniform(15.0, 68.0), 1)
        temp = round(random.uniform(18.0, 38.0), 1)
        battery = round(random.uniform(3.1, 4.25), 2)
        rssi = random.randint(-98, -58)

        # Random time in the past
        minutes_back = random.randint(5, max_hours_back * 60)
        reading_time = base_time - timedelta(minutes=minutes_back)

        document = {
            "farm_id": "test-farm-dummy",
            "field_id": field_id,
            "device_id": f"ESP-DUMMY-{random.randint(1, 9):03d}",
            "timestamp": reading_time,               # native datetime → becomes BSON Date
            "moisture_percent": moisture,
            "temperature_c": temp,
            "battery": battery,
            "rssi": rssi,
            "created_at": datetime.utcnow()
        }

        await collection.insert_one(document)
        inserted_timestamps.append(reading_time.isoformat() + "Z")

    return {
        "status": "success",
        "inserted_count": count,
        "field_id": field_id,
        "sample_timestamps": inserted_timestamps[:3],  # show first 3
        "message": f"Inserted {count} dummy readings. You can now test /recent and /summary endpoints."
    }