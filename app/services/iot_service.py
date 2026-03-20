# app/services/iot_service.py
import json
from datetime import datetime
from typing import Dict, Any
from app.database import get_database

async def save_iot_reading(farm_id: str, field_id: str, payload: Dict[str, Any]):
    """
    Validate and save incoming sensor reading to time-series collection
    """
    try:
        # Basic validation (you can make it stricter later)
        required = ["device_id", "timestamp", "moisture_percent", "temperature_c"]
        for key in required:
            if key not in payload:
                raise ValueError(f"Missing required field: {key}")

        reading = {
            "farm_id": farm_id,
            "field_id": field_id,
            "device_id": payload["device_id"],
            "timestamp": datetime.fromisoformat(payload["timestamp"].replace("Z", "+00:00")),
            "moisture_percent": float(payload["moisture_percent"]),
            "temperature_c": float(payload["temperature_c"]),
            # Optional fields
            "battery": float(payload.get("battery", 0.0)),
            "rssi": int(payload.get("rssi", -100)),
            "created_at": datetime.utcnow()
        }

        db = get_database()
        collection = db["sensor_readings"]  # time series collection

        await collection.insert_one(reading)
        print(f"[IoT] Saved reading for field {field_id} - moisture: {reading['moisture_percent']}%")

        # Optional: simple alert logic (expand later)
        if reading["moisture_percent"] < 20:
            print(f"[ALERT] Low moisture in field {field_id}!")

    except Exception as e:
        print(f"[IoT Error] Failed to save reading: {e}")