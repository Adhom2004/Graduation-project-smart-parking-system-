#ifndef SHARED_DATA_H
#define SHARED_DATA_H

#include <Arduino.h>
#include <ESP32Servo.h>

enum VehicleType {
    VEHICLE_NONE,
    VEHICLE_SMALL_CAR,
    VEHICLE_BIG_CAR
};

extern float gateDistances[3];
extern VehicleType vehicleType;
extern bool entryOpen;
extern bool exitOpen;
extern unsigned long entryOpenTime;
extern unsigned long exitOpenTime;

extern volatile bool forceMeasure;
extern volatile bool measurementReady;

typedef struct {
    char text[64];
} LogMessage_t;

extern QueueHandle_t gateLogQueue;
extern Servo entryServo;
extern Servo exitServo;

void mqtt_gate_setup();
void mqtt_gate_loop();

void printGateLog(const char* msg);
const char* getVehicleTypeString(VehicleType type);

#endif