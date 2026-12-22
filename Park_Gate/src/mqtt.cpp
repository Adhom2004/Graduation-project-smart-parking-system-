#include "SharedData.h"
#include "config.h"
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

void sendStatusUpdate();
void sendMeasurementReport();

WiFiClientSecure mqttWifiClient;
PubSubClient mqttClient(mqttWifiClient);

void onMqttCommand(char* topic, byte* payload, unsigned int length) {
    JsonDocument doc;
    DeserializationError error = deserializeJson(doc, payload, length);
    if (error) {
        printGateLog("[MQTT] JSON Parse Error");
        return;
    }

    if (doc["measure"].is<bool>() && doc["measure"].as<bool>()) {
        forceMeasure = true;
    }
    
    if (doc["send_state"].is<bool>() && doc["send_state"].as<bool>()) {
        measurementReady = true;
    }
    
    if (doc["entry"].is<bool>()) {
        bool cmdOpen = doc["entry"].as<bool>();
        if (entryOpen != cmdOpen) {
            entryOpen = cmdOpen;
            entryServo.write(entryOpen ? SERVO_OPEN_ANGLE : SERVO_CLOSE_ANGLE);
            if (entryOpen) entryOpenTime = millis();
            printGateLog(entryOpen ? "[GATE] Entry Opened" : "[GATE] Entry Closed");
            sendStatusUpdate();
        }
    }

    if (doc["exit"].is<bool>()) {
        bool cmdOpen = doc["exit"].as<bool>();
        if (exitOpen != cmdOpen) {
            exitOpen = cmdOpen;
            exitServo.write(exitOpen ? SERVO_OPEN_ANGLE : SERVO_CLOSE_ANGLE);
            if (exitOpen) exitOpenTime = millis();
            printGateLog(exitOpen ? "[GATE] Exit Opened" : "[GATE] Exit Closed");
            sendStatusUpdate();
        }
    }
}

void sendStatusUpdate() {
    if (!mqttClient.connected()) return;
    
    JsonDocument doc;
    doc["vehicle"] = getVehicleTypeString(vehicleType);
    doc["entry"] = entryOpen ? "Open" : "Closed";
    doc["exit"] = exitOpen ? "Open" : "Closed";
    
    JsonArray sens = doc["sensors"].to<JsonArray>();
    for(int i = 0; i < 3; i++) {
        sens.add(round(gateDistances[i] * 10.0) / 10.0);
    }
    
    char buffer[JSON_STATUS_BUFFER_SIZE];
    serializeJson(doc, buffer);
    mqttClient.publish(GATE_STATUS_TOPIC, buffer);
}

void sendMeasurementReport() {
    if (!mqttClient.connected()) return;

    JsonDocument doc;
    doc["timestamp"] = millis();
    doc["report_type"] = "CarSizeAnalysis";
    doc["detected_type"] = getVehicleTypeString(vehicleType);
    
    JsonObject dimensions = doc["dimensions"].to<JsonObject>();
    dimensions["sensor_left"] = round(gateDistances[0] * 10.0) / 10.0;
    dimensions["sensor_mid"] = round(gateDistances[1] * 10.0) / 10.0;
    dimensions["sensor_right"] = round(gateDistances[2] * 10.0) / 10.0;
    
    if (vehicleType == VEHICLE_BIG_CAR) doc["size_category"] = "Large/SUV";
    else if (vehicleType == VEHICLE_SMALL_CAR) doc["size_category"] = "Compact/Sedan";
    else doc["size_category"] = "Object/None";

    char buffer[JSON_REPORT_BUFFER_SIZE];
    serializeJson(doc, buffer);
    mqttClient.publish(GATE_REPORT_TOPIC, buffer);
}

void mqtt_gate_setup() {
    mqttWifiClient.setInsecure();
    mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
    mqttClient.setCallback(onMqttCommand);
    mqttClient.setBufferSize(MQTT_BUFFER_SIZE);
}

void mqtt_gate_loop() {
    if (!mqttClient.connected()) {
        char clientId[32];
        snprintf(clientId, sizeof(clientId), "Gate-%04x", (uint16_t)random(0xffff));
        
        if (mqttClient.connect(clientId, MQTT_USER, MQTT_PASS)) {
            mqttClient.subscribe(GATE_COMMAND_TOPIC);
            printGateLog("[MQTT] Connected to Broker");
        }
    }
    
    mqttClient.loop();
    
    static unsigned long lastPeriodicUpdate = millis();
    
    if (measurementReady) {
        measurementReady = false; 
        sendMeasurementReport();
        sendStatusUpdate();
        lastPeriodicUpdate = millis(); 
    }

    if (millis() - lastPeriodicUpdate >= PERIODIC_UPDATE_INTERVAL_MS) {
        lastPeriodicUpdate = millis();
        sendMeasurementReport();
        sendStatusUpdate();
    }
}