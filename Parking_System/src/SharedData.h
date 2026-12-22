#ifndef SHARED_DATA_H
#define SHARED_DATA_H

#include <Arduino.h>

extern float distances[8];
extern volatile bool distances_ready;
extern volatile bool slotGateOpenRequested[8];
extern volatile bool slotGateOpen[8]; 

typedef struct {
    char text[128];
} LogMessage_t;

extern QueueHandle_t serialQueue;

void mqtt_setup();
void mqtt_loop();
void printLog(const char* msg);

#endif