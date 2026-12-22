#include <Arduino.h>
#include <WiFi.h>
#include <ESP32Servo.h>
#include "config.h"
#include "SharedData.h"

const int echoPins[3] = {PIN_ECHO_1, PIN_ECHO_2, PIN_ECHO_3};
const int TriggerPin[3]= {PIN_TRIGGER1, PIN_TRIGGER2, PIN_TRIGGER3};

float gateDistances[3] = {0, 0, 0};
VehicleType vehicleType = VEHICLE_NONE;
bool entryOpen = false;
bool exitOpen = false;
unsigned long entryOpenTime = 0;
unsigned long exitOpenTime = 0;

volatile bool forceMeasure = false;
volatile bool measurementReady = false;

volatile unsigned long startTime[3] = {0, 0, 0};
volatile unsigned long echoDuration[3] = {0, 0, 0};
SemaphoreHandle_t echoSem[3];
QueueHandle_t gateLogQueue;
Servo entryServo;
Servo exitServo;

void sendStatusUpdate();
void sendMeasurementReport();

const char* getVehicleTypeString(VehicleType type) {
    switch(type) {
        case VEHICLE_BIG_CAR: return "Big Car";
        case VEHICLE_SMALL_CAR: return "Small Car";
        default: return "None";
    }
}

void printGateLog(const char* msg) {
    if (gateLogQueue != NULL) {
        LogMessage_t logMsg;
        strncpy(logMsg.text, msg, sizeof(logMsg.text) - 1);
        logMsg.text[sizeof(logMsg.text) - 1] = '\0'; 
        xQueueSend(gateLogQueue, &logMsg, 0);
    }
}

void IRAM_ATTR echoISR(void *arg) {
    int s = (int)arg;
    if (digitalRead(echoPins[s]) == HIGH) {
        startTime[s] = micros();
    } else {
        echoDuration[s] = micros() - startTime[s];
        BaseType_t xHigherPriorityTaskWoken = pdFALSE;
        xSemaphoreGiveFromISR(echoSem[s], &xHigherPriorityTaskWoken);
        if (xHigherPriorityTaskWoken) portYIELD_FROM_ISR();
    }
}

void wifiTask(void *pv) {
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    
    for (;;) {
        if (WiFi.status() != WL_CONNECTED) {
            WiFi.disconnect();
            WiFi.begin(WIFI_SSID, WIFI_PASS);
            vTaskDelay(pdMS_TO_TICKS(WIFI_RECONNECT_DELAY));
        }
        vTaskDelay(pdMS_TO_TICKS(WIFI_CHECK_DELAY));
    }
}

void measurementTask(void *pv) {
    const TickType_t xFrequency = pdMS_TO_TICKS(MEASURE_FREQ_MS); 
    TickType_t xLastWakeTime = xTaskGetTickCount();

    for (;;) {
        for (int i = 0; i < 3; i++) {
            xSemaphoreTake(echoSem[i], 0); 
        }

        for (int i = 0; i < 3; i++) {
            digitalWrite(TriggerPin[i], HIGH);
        }
        delayMicroseconds(TRIGGER_PULSE_US);
        for (int i = 0; i < 3; i++) {
            digitalWrite(TriggerPin[i], LOW);
        }

        int hits = 0;
        for (int i = 0; i < 3; i++) {
            if (xSemaphoreTake(echoSem[i], pdMS_TO_TICKS(SEMAPHORE_TIMEOUT_MS)) == pdTRUE) {
                gateDistances[i] = (echoDuration[i] * SPEED_OF_SOUND_CM_US) / 2.0; 
                if (gateDistances[i] > SENSOR_MIN_DISTANCE && gateDistances[i] < CAR_DETECT_THRESHOLD) {
                    hits++;
                }
            } else {
                gateDistances[i] = -1.0; 
            }
        }

        VehicleType newType = VEHICLE_NONE;
        if (hits >= 2) newType = (hits == 3) ? VEHICLE_BIG_CAR : VEHICLE_SMALL_CAR;
        
        if (newType != vehicleType || forceMeasure) {
            vehicleType = newType;
            measurementReady = true;  
            
            if (forceMeasure) {
                forceMeasure = false; 
            }
        } else {
            vehicleType = newType; 
        }

        vTaskDelayUntil(&xLastWakeTime, xFrequency);
    }
}

void commsTask(void *pv) {
    mqtt_gate_setup();
    for (;;) {
        if (WiFi.status() == WL_CONNECTED) {
            mqtt_gate_loop();

            if (entryOpen && (millis() - entryOpenTime > AUTO_CLOSE_DELAY)) {
                entryOpen = false;
                entryServo.write(SERVO_CLOSE_ANGLE);
                sendStatusUpdate();
            }
            if (exitOpen && (millis() - exitOpenTime > AUTO_CLOSE_DELAY)) {
                exitOpen = false;
                exitServo.write(SERVO_CLOSE_ANGLE);
                sendStatusUpdate();
            }
        }
        vTaskDelay(pdMS_TO_TICKS(COMMS_LOOP_DELAY_MS));
    }
}

void loggerTask(void *pv) {
    LogMessage_t logMsg;
    for (;;) {
        if (xQueueReceive(gateLogQueue, &logMsg, portMAX_DELAY)) {
            Serial.println(logMsg.text);
        }
    }
}

void setup() {
    Serial.begin(SERIAL_BAUD_RATE);
    
    gateLogQueue = xQueueCreate(LOG_QUEUE_SIZE, sizeof(LogMessage_t));
    
    for (int i = 0; i < 3; i++) {
        pinMode(TriggerPin[i], OUTPUT);
        pinMode(echoPins[i], INPUT);
        echoSem[i] = xSemaphoreCreateBinary();
        attachInterruptArg(echoPins[i], echoISR, (void *)i, CHANGE);
    }
    
    entryServo.attach(PIN_SERVO_ENTRY);
    exitServo.attach(PIN_SERVO_EXIT);
    entryServo.write(SERVO_CLOSE_ANGLE);
    exitServo.write(SERVO_CLOSE_ANGLE);

    xTaskCreatePinnedToCore(loggerTask, "Log", TASK_LOG_STACK, NULL, TASK_LOG_PRIORITY, NULL, 0);
    xTaskCreatePinnedToCore(wifiTask, "WiFi", TASK_WIFI_STACK, NULL, TASK_WIFI_PRIORITY, NULL, 0);
    xTaskCreatePinnedToCore(commsTask, "Comm", TASK_COMM_STACK, NULL, TASK_COMM_PRIORITY, NULL, 0); 
    
    xTaskCreatePinnedToCore(measurementTask, "Meas", TASK_MEAS_STACK, NULL, TASK_MEAS_PRIORITY, NULL, 1);
}

void loop() { 
    vTaskDelete(NULL); 
}