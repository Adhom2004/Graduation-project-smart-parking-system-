#include <Arduino.h>
#include <WiFi.h>
#include "config.h"
#include "SharedData.h"
#include "servo.h"

const int echoPins[8] = {PIN_ECHO_0, PIN_ECHO_1, PIN_ECHO_2, PIN_ECHO_3, PIN_ECHO_4, PIN_ECHO_5, PIN_ECHO_6, PIN_ECHO_7};

float distances[8] = {0.0};
volatile bool distances_ready = false;
volatile bool slotGateOpenRequested[8] = {false};
volatile bool slotGateOpen[8] = {false}; 

volatile unsigned long startTime[8] = {0};
volatile unsigned long echoDuration[8] = {0};
SemaphoreHandle_t echoSem[8];

QueueHandle_t serialQueue;

void printLog(const char* msg) {
    if (serialQueue != NULL) {
        LogMessage_t logMsg;
        strncpy(logMsg.text, msg, sizeof(logMsg.text) - 1);
        logMsg.text[sizeof(logMsg.text) - 1] = '\0';
        xQueueSend(serialQueue, &logMsg, 0);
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

void loggerTask(void *pv) {
    LogMessage_t logMsg;
    for (;;) {
        if (xQueueReceive(serialQueue, &logMsg, portMAX_DELAY)) {
            Serial.println(logMsg.text);
        }
    }
}

void measurementTask(void *pv) {
    const TickType_t xFrequency = pdMS_TO_TICKS(MEASURE_FREQ_MS);
    TickType_t xLastWakeTime = xTaskGetTickCount();

    for (;;) {
        for (int i = 0; i < 8; ++i) {
            xSemaphoreTake(echoSem[i], 0);
        }

        digitalWrite(PIN_TRIGGER, HIGH);
        delayMicroseconds(TRIGGER_PULSE_US);
        digitalWrite(PIN_TRIGGER, LOW);

        for (int i = 0; i < 8; ++i) {
            if (xSemaphoreTake(echoSem[i], pdMS_TO_TICKS(SEMAPHORE_TIMEOUT_MS)) == pdTRUE) {
                distances[i] = (echoDuration[i] * SPEED_OF_SOUND_CM_US) / 2.0;
            } else {
                distances[i] = -1.0;
            }
        }
        
        distances_ready = true;
        vTaskDelayUntil(&xLastWakeTime, xFrequency);
    }
}

void wifiTask(void *pv) {
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    vTaskDelay(pdMS_TO_TICKS(2000));
    
    for (;;) {
        if (WiFi.status() != WL_CONNECTED) {
            printLog("[WIFI] Reconnecting...");
            WiFi.disconnect();
            WiFi.begin(WIFI_SSID, WIFI_PASS);
            vTaskDelay(pdMS_TO_TICKS(WIFI_RECONNECT_DELAY));
        }
        vTaskDelay(pdMS_TO_TICKS(WIFI_CHECK_DELAY));
    }
}

void communicationTask(void *pv) {
    while (WiFi.status() != WL_CONNECTED) vTaskDelay(pdMS_TO_TICKS(500));
    mqtt_setup();
    for (;;) {
        mqtt_loop();
        vTaskDelay(pdMS_TO_TICKS(COMMS_LOOP_DELAY_MS));
    }
}

void setup() {
    Serial.begin(SERIAL_BAUD_RATE);
    serialQueue = xQueueCreate(LOG_QUEUE_SIZE, sizeof(LogMessage_t));
    
    pinMode(PIN_TRIGGER, OUTPUT);
    for (int i = 0; i < 8; ++i) {
        pinMode(echoPins[i], INPUT);
        echoSem[i] = xSemaphoreCreateBinary();
        attachInterruptArg(echoPins[i], echoISR, (void *)i, CHANGE);
    }
    
    servo_setup();

    xTaskCreatePinnedToCore(loggerTask, "Log", TASK_LOG_STACK, NULL, TASK_LOG_PRIORITY, NULL, 0);
    xTaskCreatePinnedToCore(wifiTask, "WiFi", TASK_WIFI_STACK, NULL, TASK_WIFI_PRIORITY, NULL, 0);
    xTaskCreatePinnedToCore(communicationTask, "Comms", TASK_COMM_STACK, NULL, TASK_COMM_PRIORITY, NULL, 0);
    xTaskCreatePinnedToCore(measurementTask, "Meas", TASK_MEAS_STACK, NULL, TASK_MEAS_PRIORITY, NULL, 1);
    xTaskCreatePinnedToCore(gateTask, "Gate", TASK_GATE_STACK, NULL, TASK_GATE_PRIORITY, NULL, 1);
}

void loop() {
    vTaskDelete(NULL);
}