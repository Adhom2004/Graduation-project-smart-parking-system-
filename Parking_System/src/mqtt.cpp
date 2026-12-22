#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <time.h>
#include "config.h"
#include "SharedData.h"

WiFiClientSecure mqttWifiClient;
PubSubClient mqttClient(mqttWifiClient);

bool lastKnownOccupied[8] = {false, false, false, false, false, false, false, false};
bool lastKnownGateOpen[8] = {false, false, false, false, false, false, false, false}; 
volatile bool forcePublish = false;

void mqtt_callback(char* topic, byte* payload, unsigned int length) {
    JsonDocument doc;
    if (!deserializeJson(doc, payload, length)) {
        if (doc["slot"].is<int>() && doc["open"].is<bool>()) {
            int slotId = doc["slot"].as<int>() - 1;
            bool openCmd = doc["open"].as<bool>();
            if (slotId >= 0 && slotId < 8 && openCmd) {
                slotGateOpenRequested[slotId] = true;
                printLog("[MQTT] Slot Gate Open Requested");
            }
            if (slotId >= 0 && slotId < 8 && openCmd && slotGateOpen[slotId]==true) {
                forcePublish = true;
                printLog("[MQTT] Gate is already Opened");
            }
        }
        if (doc["send_state"].is<bool>() && doc["send_state"].as<bool>()) {
            forcePublish = true;
            printLog("[MQTT] State Publish Requested");
        }
    }
}

void syncTime() {
    configTime(NTP_OFFSET, 0, NTP_SERVER, "time.google.com");
    printLog("[NTP] Syncing...");
    time_t now = time(nullptr);
    while (now < 8 * 3600 * 2) {
        vTaskDelay(pdMS_TO_TICKS(500));
        now = time(nullptr);
    }
    printLog("[NTP] Done");
}

void mqtt_setup() {
    syncTime();
    mqttWifiClient.setInsecure();
    mqttClient.setServer(MQTT_BROKER, MQTT_PORT); 
    mqttClient.setCallback(mqtt_callback);
    mqttClient.setBufferSize(MQTT_BUFFER_SIZE);
    printLog("[MQTT] Ready");
}

void reconnect_mqtt() {
    while (!mqttClient.connected()) {
        if (WiFi.status() != WL_CONNECTED) return;
        printLog("[MQTT] Connecting...");
        char clientId[32];
        snprintf(clientId, sizeof(clientId), "ESP32-Park-%04x", (uint16_t)random(0xffff));
        
        if (mqttClient.connect(clientId, MQTT_USER, MQTT_PASS)) {
            printLog("[MQTT] Connected");
            mqttClient.subscribe(MQTT_CMD_TOPIC);
        } else {
            char err[32];
            snprintf(err, sizeof(err), "[MQTT] Fail rc=%d", mqttClient.state());
            printLog(err);
            vTaskDelay(pdMS_TO_TICKS(5000));
        }
    }
}

void publishZone(const char* zoneName, int startIdx, int endIdx, bool silent) {
    JsonDocument doc;
    doc["parkId"] = PARK_DOC_ID;
    doc["zone"] = zoneName;

    JsonObject location = doc["location"].to<JsonObject>();
    location["lat"] = PARK_LAT;
    location["lon"] = PARK_LON;

    JsonArray spots = doc["spots"].to<JsonArray>();
    
    for (int i = startIdx; i < endIdx; ++i) {
        float d = distances[i];
        bool isOccupied = (d > SENSOR_MIN_DISTANCE && d < OCCUPANCY_THRESHOLD);
        lastKnownOccupied[i] = isOccupied;
        lastKnownGateOpen[i] = slotGateOpen[i];
        
        JsonObject spot = spots.add<JsonObject>();
        spot["id"] = i + 1;
        spot["status"] = isOccupied ? "occupied" : "empty";
        spot["cm"] = round(d * 10.0) / 10.0;
        spot["gate"] = slotGateOpen[i]; 
    }

    char buffer[512];
    serializeJson(doc, buffer);
    
    char topic[128];
    snprintf(topic, sizeof(topic), "%s/%s", MQTT_TOPIC, zoneName);
    
    if (mqttClient.publish(topic, buffer) && !silent) {
        char logMsg[64];
        snprintf(logMsg, sizeof(logMsg), "[MQTT] Sent");
        printLog(logMsg);
    }
}

void mqtt_loop() {
    static unsigned long lastPeriodicMillis = 0;
    
    if (WiFi.status() == WL_CONNECTED) {
        if (!mqttClient.connected()) reconnect_mqtt();
        mqttClient.loop();

        bool force = forcePublish;
        if (force) forcePublish = false;

        if (distances_ready || force) {
            bool zoneAChanged = false;
            bool zoneBChanged = false;

            for (int i = 0; i < 4; i++) {
                bool currentOcc = (distances[i] > SENSOR_MIN_DISTANCE && distances[i] < OCCUPANCY_THRESHOLD);
                if (currentOcc != lastKnownOccupied[i] || slotGateOpen[i] != lastKnownGateOpen[i]) {
                    zoneAChanged = true;
                    break;
                }
            }
            for (int i = 4; i < 8; i++) {
                bool currentOcc = (distances[i] > SENSOR_MIN_DISTANCE && distances[i] < OCCUPANCY_THRESHOLD);
                if (currentOcc != lastKnownOccupied[i] || slotGateOpen[i] != lastKnownGateOpen[i]) {
                    zoneBChanged = true;
                    break;
                }
            }

            if (zoneAChanged || force) publishZone("zoneA", 0, 4, false);
            if (zoneBChanged || force) publishZone("zoneB", 4, 8, false);

            if (millis() - lastPeriodicMillis > PUSH_INTERVAL) {
                lastPeriodicMillis = millis();
                if (!zoneAChanged && !force) publishZone("zoneA", 0, 4, true);
                if (!zoneBChanged && !force) publishZone("zoneB", 4, 8, true);
            }
            distances_ready = false; 
        }
    }
}