import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///parking.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # MQTT Configuration (hardware‑specific)
    MQTT_BROKER = "9af67cc278c1431bbadb4806ff268815.s1.eu.hivemq.cloud"
    MQTT_PORT = 8883
    MQTT_USER = "Desktop_APP_User"
    MQTT_PASS = "Desktop_APP_Password_12345678"
    MQTT_TLS = True

    # Topics
    TOPIC_ZONE_A = "parks/gizaSmartPark/status/zoneA"
    TOPIC_ZONE_B = "parks/gizaSmartPark/status/zoneB"
    TOPIC_GATE_STATUS = "parks/gizaSmartPark/gate/status"
    TOPIC_GATE_CMD = "parks/gizaSmartPark/gate/cmd"
    TOPIC_GATE_REPORT = "parks/gizaSmartPark/gate/report"
    TOPIC_SLOT_CMD = "parks/gizaSmartPark/slots/cmd"

    # Parking rates
    SMALL_CAR_RATE = 10   # $ per hour
    LARGE_CAR_RATE = 15   # $ per hour