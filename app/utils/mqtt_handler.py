# app/utils/mqtt_handler.py
import asyncio
import json
from paho.mqtt import client as mqtt_client
from app.config import settings
from app.services.iot_service import save_iot_reading

mqtt_client_instance = None
loop = None

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("MQTT Connected to broker!")
        # Subscribe to pattern: farm/{farm_id}/field/{field_id}/soil
        topic_pattern = f"{settings.mqtt_base_topic}/+/field/+/soil"
        client.subscribe(topic_pattern)
        print(f"Subscribed to: {topic_pattern}")
    else:
        print(f"MQTT connection failed, code {rc}")

def on_message(client, userdata, msg):
    try:
        payload_str = msg.payload.decode('utf-8')
        payload = json.loads(payload_str)
        topic = msg.topic

        # Parse topic: farm/64a.../field/507.../soil
        parts = topic.split('/')
        if len(parts) != 5:
            raise ValueError("Invalid topic format")

        farm_id = parts[1]
        field_id = parts[3]

        # Run async save in the event loop
        asyncio.run_coroutine_threadsafe(
            save_iot_reading(farm_id, field_id, payload),
            loop
        )
    except Exception as e:
        print(f"MQTT message processing error: {e} | topic: {msg.topic} | payload: {msg.payload}")

def start_mqtt():
    global mqtt_client_instance, loop
    loop = asyncio.get_event_loop()

    client = mqtt_client.Client(client_id=f"backend-{id(loop)}")
    client.on_connect = on_connect
    client.on_message = on_message

    if settings.mqtt_username:
        client.username_pw_set(settings.mqtt_username, settings.mqtt_password)

    client.connect(settings.mqtt_broker, settings.mqtt_port, 60)
    client.loop_start()  # background thread for MQTT

    mqtt_client_instance = client
    print("MQTT background listener started")

def stop_mqtt():
    if mqtt_client_instance:
        mqtt_client_instance.loop_stop()
        mqtt_client_instance.disconnect()
        print("MQTT listener stopped")