import paho.mqtt.client as mqtt
import json
import threading
import ssl
from datetime import datetime
from config import Config

mqtt_client = None

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("MQTT connected")
        client.subscribe([
            (Config.TOPIC_ZONE_A, 0),
            (Config.TOPIC_ZONE_B, 0),
            (Config.TOPIC_GATE_STATUS, 0),
            (Config.TOPIC_GATE_REPORT, 0)
        ])
        # Request initial state
        sync_payload = json.dumps({"send_state": True})
        client.publish(Config.TOPIC_GATE_CMD, sync_payload)
        client.publish(Config.TOPIC_SLOT_CMD, sync_payload)
    else:
        print(f"MQTT connection failed with code {rc}")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        # userdata is the Flask app instance (set in start_mqtt)
        with userdata.app_context():
            from app import db
            from app.models import ParkingSlot, ParkingSession, ParkingRequest, GateLog

            if msg.topic == Config.TOPIC_GATE_REPORT:
                detected_type = payload.get('detected_type', '')
                size_category = payload.get('size_category', '')

                car_size = 'small'
                if 'Large' in detected_type or 'SUV' in size_category or 'Big' in detected_type:
                    car_size = 'large'

                # 1. Fetch the oldest pending request
                request = ParkingRequest.query.filter_by(status='pending').order_by(ParkingRequest.timestamp).first()
                
                if request:
                    # 2. TRULY ATOMIC UPDATE: Try to change status to 'processed' ONLY IF it is still 'pending'
                    updated_count = ParkingRequest.query.filter_by(
                        id=request.id, 
                        status='pending'
                    ).update({'status': 'processed'})
                    
                    db.session.commit()

                    # If updated_count is 0, another MQTT thread already processed this exact request milliseconds ago!
                    if updated_count == 0:
                        print("Duplicate MQTT message intercepted. Aborting.")
                        return

                    # Check if user already has an active session
                    existing_session = ParkingSession.query.filter_by(user_id=request.user_id, status='active').first()
                    if existing_session:
                        # Refund/cancel the duplicate request gracefully
                        return

                    # 3. ATOMIC SLOT FETCH: Use with_for_update() to lock the slot row 
                    # so two different users don't get assigned the same slot at the exact same time
                    slot = ParkingSlot.query.filter_by(status='available', size=car_size).with_for_update().first()
                    if not slot and car_size == 'small':
                        slot = ParkingSlot.query.filter_by(status='available', size='large').with_for_update().first()

                    if slot:
                        # Create session
                        session = ParkingSession(
                            user_id=request.user_id,
                            slot_id=slot.id,
                            start_time=datetime.utcnow(),
                            status='active'
                        )
                        db.session.add(session)
                        slot.status = 'occupied'
                        db.session.commit()

                        # 1. Open entry gate
                        client.publish(Config.TOPIC_GATE_CMD, json.dumps({"entry": True}))
                        
                        # 2. Open the specific parking slot gate 
                        client.publish(Config.TOPIC_SLOT_CMD, json.dumps({"slot": slot.id, "open": True}))

                        # Log
                        gate_log = GateLog(
                            session_id=session.id,
                            gate_type='entry',
                            command='open',
                            success=True
                        )
                        db.session.add(gate_log)
                        db.session.commit()
                    else:
                        # No slot available
                        request.status = 'cancelled'
                        db.session.commit()

            elif msg.topic in (Config.TOPIC_ZONE_A, Config.TOPIC_ZONE_B):
                if 'spots' in payload:
                    for spot in payload['spots']:
                        slot = ParkingSlot.query.filter_by(slot_number=spot['id']).first()
                        if slot:
                            if spot['status'] == 'empty':
                                # Check if the system recently assigned this slot to an active user
                                active_session = ParkingSession.query.filter_by(
                                    slot_id=slot.id, 
                                    status='active'
                                ).first()
                                
                                if active_session:
                                    # Someone is assigned to this spot and is likely driving to it
                                    new_status = 'occupied'
                                else:
                                    # The spot is genuinely empty and unassigned
                                    new_status = 'available'
                            else:
                                # Hardware physically detects a car
                                new_status = 'occupied'

                            if slot.status != new_status:
                                slot.status = new_status
                                db.session.commit()
            elif msg.topic == Config.TOPIC_GATE_STATUS:
                # Optional: update gate state (not used)
                pass
    except Exception as e:
        print(f"Error processing MQTT message: {e}")

def start_mqtt(app):
    global mqtt_client
    client = mqtt.Client(
        client_id=f"Flask_Parking_{threading.get_ident()}",
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2
    )
    client.user_data_set(app)          # Store Flask app in userdata
    client.username_pw_set(Config.MQTT_USER, Config.MQTT_PASS)
    if Config.MQTT_TLS:
        client.tls_set_context(ssl.create_default_context())
    client.on_connect = on_connect
    client.on_message = on_message

    def connect_and_loop():
        try:
            client.connect(Config.MQTT_BROKER, Config.MQTT_PORT, 60)
            client.loop_forever()
        except Exception as e:
            print(f"MQTT connection error: {e}")

    thread = threading.Thread(target=connect_and_loop, daemon=True)
    thread.start()
    mqtt_client = client

def mqtt_publish(topic, payload):
    if mqtt_client:
        mqtt_client.publish(topic, payload)
    else:
        print("MQTT client not initialized")