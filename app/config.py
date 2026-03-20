from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    mongodb_url: str
    database_name: str
    
    # Copernicus settings
    copernicus_client_id: Optional[str] = None
    copernicus_client_secret: Optional[str] = None
    openeo_url: str = "openeo.dataspace.copernicus.eu"
    
     # MQTT settings
    mqtt_broker: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: Optional[str] = None
    mqtt_password: Optional[str] = None
    mqtt_base_topic: str = "farm"

    use_mock_data: bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
    
    
settings = Settings()

