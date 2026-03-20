import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timedelta
import random

async def insert_dummy_data():
    """Insert dummy data into agrisat_db"""
    
    try:
        # Connect to MongoDB
        MONGODB_URL = "mongodb://localhost:27017"
        DATABASE_NAME = "agrisat_db"
        
        client = AsyncIOMotorClient(MONGODB_URL)
        db = client[DATABASE_NAME]
        
        # Test connection
        await client.admin.command('ping')
        print("✅ Successfully connected to MongoDB!")
        
        # Clear existing data (optional - comment out if you want to keep existing data)
        print("\n🗑️  Clearing existing data...")
        await db.users.delete_many({})
        await db.fields.delete_many({})
        await db.analyses.delete_many({})
        print("✅ Existing data cleared!")
        
        # Insert Dummy Users
        print("\n👥 Inserting dummy users...")
        users = [
            {
                "email": "john.farmer@example.com",
                "full_name": "John Farmer",
                "phone": "+91-9876543210",
                "created_at": datetime.utcnow() - timedelta(days=30),
                "updated_at": datetime.utcnow() - timedelta(days=30)
            },
            {
                "email": "sarah.agriculture@example.com",
                "full_name": "Sarah Agriculture",
                "phone": "+91-9876543211",
                "created_at": datetime.utcnow() - timedelta(days=25),
                "updated_at": datetime.utcnow() - timedelta(days=25)
            },
            {
                "email": "mike.crops@example.com",
                "full_name": "Mike Crops",
                "phone": "+91-9876543212",
                "created_at": datetime.utcnow() - timedelta(days=20),
                "updated_at": datetime.utcnow() - timedelta(days=20)
            },
            {
                "email": "anuj@example.com",
                "full_name": "Anuj Kumar",
                "phone": "+91-9876543213",
                "created_at": datetime.utcnow() - timedelta(days=15),
                "updated_at": datetime.utcnow() - timedelta(days=15)
            },
            {
                "email": "test@example.com",
                "full_name": "Test User",
                "phone": None,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
        ]
        
        result = await db.users.insert_many(users)
        user_ids = result.inserted_ids
        print(f"✅ Inserted {len(user_ids)} users")
        
        # Insert Dummy Fields
        print("\n🌾 Inserting dummy fields...")
        fields = [
            {
                "user_id": str(user_ids[0]),
                "name": "North Rice Field",
                "location": {
                    "latitude": 28.6139,
                    "longitude": 77.2090
                },
                "area": 5.5,
                "crop_type": "Rice",
                "boundary": [
                    {"latitude": 28.6139, "longitude": 77.2090},
                    {"latitude": 28.6149, "longitude": 77.2090},
                    {"latitude": 28.6149, "longitude": 77.2100},
                    {"latitude": 28.6139, "longitude": 77.2100}
                ],
                "created_at": datetime.utcnow() - timedelta(days=30),
                "updated_at": datetime.utcnow() - timedelta(days=30)
            },
            {
                "user_id": str(user_ids[0]),
                "name": "South Wheat Field",
                "location": {
                    "latitude": 28.6100,
                    "longitude": 77.2050
                },
                "area": 8.2,
                "crop_type": "Wheat",
                "boundary": [
                    {"latitude": 28.6100, "longitude": 77.2050},
                    {"latitude": 28.6115, "longitude": 77.2050},
                    {"latitude": 28.6115, "longitude": 77.2070},
                    {"latitude": 28.6100, "longitude": 77.2070}
                ],
                "created_at": datetime.utcnow() - timedelta(days=28),
                "updated_at": datetime.utcnow() - timedelta(days=28)
            },
            {
                "user_id": str(user_ids[1]),
                "name": "East Corn Field",
                "location": {
                    "latitude": 28.6200,
                    "longitude": 77.2200
                },
                "area": 6.8,
                "crop_type": "Corn",
                "boundary": [
                    {"latitude": 28.6200, "longitude": 77.2200},
                    {"latitude": 28.6210, "longitude": 77.2200},
                    {"latitude": 28.6210, "longitude": 77.2215},
                    {"latitude": 28.6200, "longitude": 77.2215}
                ],
                "created_at": datetime.utcnow() - timedelta(days=25),
                "updated_at": datetime.utcnow() - timedelta(days=25)
            },
            {
                "user_id": str(user_ids[1]),
                "name": "West Vegetable Farm",
                "location": {
                    "latitude": 28.6050,
                    "longitude": 77.2000
                },
                "area": 3.5,
                "crop_type": "Vegetables",
                "boundary": [
                    {"latitude": 28.6050, "longitude": 77.2000},
                    {"latitude": 28.6060, "longitude": 77.2000},
                    {"latitude": 28.6060, "longitude": 77.2012},
                    {"latitude": 28.6050, "longitude": 77.2012}
                ],
                "created_at": datetime.utcnow() - timedelta(days=22),
                "updated_at": datetime.utcnow() - timedelta(days=22)
            },
            {
                "user_id": str(user_ids[2]),
                "name": "Central Soybean Field",
                "location": {
                    "latitude": 28.6150,
                    "longitude": 77.2120
                },
                "area": 10.0,
                "crop_type": "Soybean",
                "boundary": [
                    {"latitude": 28.6150, "longitude": 77.2120},
                    {"latitude": 28.6170, "longitude": 77.2120},
                    {"latitude": 28.6170, "longitude": 77.2145},
                    {"latitude": 28.6150, "longitude": 77.2145}
                ],
                "created_at": datetime.utcnow() - timedelta(days=20),
                "updated_at": datetime.utcnow() - timedelta(days=20)
            }
        ]
        
        result = await db.fields.insert_many(fields)
        field_ids = result.inserted_ids
        print(f"✅ Inserted {len(field_ids)} fields")
        
        # Insert Dummy Analyses
        print("\n📊 Inserting dummy analyses...")
        analyses = []
        
        for i, field_id in enumerate(field_ids[:3]):  # Create analyses for first 3 fields
            # Generate multiple analysis results
            results = []
            for days_ago in range(30, 0, -5):  # Every 5 days for last 30 days
                date = datetime.utcnow() - timedelta(days=days_ago)
                
                # Generate random but realistic values
                ndvi = round(random.uniform(0.4, 0.9), 3)
                
                result = {
                    "date": date.date().isoformat(),
                    "vegetation_indices": {
                        "ndvi": ndvi,
                        "evi": round(ndvi * 0.85, 3),
                        "ndwi": round(random.uniform(0.2, 0.5), 3),
                        "savi": round(ndvi * 0.92, 3)
                    },
                    "soil_indices": {
                        "bsi": round(random.uniform(0.1, 0.4), 3),
                        "ndsi": round(random.uniform(0.1, 0.3), 3),
                        "msi": round(random.uniform(0.3, 0.6), 3),
                        "bi": round(random.uniform(0.15, 0.35), 3),
                        "ri": round(random.uniform(0.2, 0.4), 3)
                    },
                    "soil_moisture": {
                        "vh": round(random.uniform(-15, -10), 2),
                        "vv": round(random.uniform(-10, -5), 2),
                        "estimated_moisture": round(random.uniform(25, 45), 2)
                    },
                    "cloud_coverage": round(random.uniform(0, 30), 1),
                    "recommendation": _get_recommendation(ndvi)
                }
                results.append(result)
            
            analysis = {
                "field_id": str(field_id),
                "user_id": str(user_ids[i]),
                "start_date": (datetime.utcnow() - timedelta(days=30)).date().isoformat(),
                "end_date": datetime.utcnow().date().isoformat(),
                "results": results,
                "created_at": datetime.utcnow() - timedelta(days=30),
                "updated_at": datetime.utcnow()
            }
            analyses.append(analysis)
        
        if analyses:
            result = await db.analyses.insert_many(analyses)
            print(f"✅ Inserted {len(result.inserted_ids)} analyses")
        
        # Print Summary
        print("\n" + "="*50)
        print("📈 DATABASE SUMMARY")
        print("="*50)
        
        user_count = await db.users.count_documents({})
        field_count = await db.fields.count_documents({})
        analysis_count = await db.analyses.count_documents({})
        
        print(f"👥 Total Users: {user_count}")
        print(f"🌾 Total Fields: {field_count}")
        print(f"📊 Total Analyses: {analysis_count}")
        print("="*50)
        
        print("\n✅ Dummy data insertion completed successfully!")
        print("\n📝 Sample User Credentials:")
        print("   Email: john.farmer@example.com")
        print("   Email: sarah.agriculture@example.com")
        print("   Email: anuj@example.com")
        print("   Email: test@example.com")
        
        # Close connection
        client.close()
        
    except Exception as e:
        print(f"❌ Error inserting dummy data: {e}")
        import traceback
        traceback.print_exc()

def _get_recommendation(ndvi):
    """Generate recommendation based on NDVI value"""
    if ndvi >= 0.8:
        return "Excellent crop health. Maintain current practices."
    elif ndvi >= 0.6:
        return "Good crop health. Continue monitoring."
    elif ndvi >= 0.4:
        return "Fair crop health. Consider increasing irrigation and fertilization."
    else:
        return "Poor crop health. Immediate attention required. Check for pest/disease."

if __name__ == "__main__":
    print("🚀 Starting dummy data insertion...")
    asyncio.run(insert_dummy_data())
