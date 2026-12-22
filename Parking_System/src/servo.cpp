#include "servo.h"
#include <ESP32Servo.h>
#include "config.h"
#include "SharedData.h"

enum SlotState {
    CLOSED_EMPTY,
    OPEN_EMPTY,
    CLOSED_OCCUPIED,
    OPEN_OCCUPIED
};

const int servoPins[8] = {PIN_SERVO_0, PIN_SERVO_1, PIN_SERVO_2, PIN_SERVO_3, PIN_SERVO_4, PIN_SERVO_5, PIN_SERVO_6, PIN_SERVO_7};
Servo slotServos[8];

void servo_setup() {
    for (int i = 0; i < 8; ++i) {
        slotServos[i].attach(servoPins[i]);
        slotServos[i].write(SERVO_CLOSE_ANGLE);
        slotGateOpen[i] = false;
    }
}

void gateTask(void *pv) {
    SlotState slotStates[8] = {CLOSED_EMPTY, CLOSED_EMPTY, CLOSED_EMPTY, CLOSED_EMPTY, CLOSED_EMPTY, CLOSED_EMPTY, CLOSED_EMPTY, CLOSED_EMPTY};
    unsigned long stateTimer[8] = {0};
    unsigned long timeoutTimer[8] = {0};

    for (;;) {
        unsigned long currentMillis = millis();
        for (int i = 0; i < 8; i++) {
            bool isOccupied = (distances[i] > SENSOR_MIN_DISTANCE && distances[i] < OCCUPANCY_THRESHOLD);

            if (slotGateOpenRequested[i]) {
                slotGateOpenRequested[i] = false;
                slotServos[i].write(SERVO_OPEN_ANGLE);
                slotGateOpen[i] = true;
                slotStates[i] = isOccupied ? OPEN_OCCUPIED : OPEN_EMPTY;
                stateTimer[i] = currentMillis;
                timeoutTimer[i] = currentMillis;
            }

            switch (slotStates[i]) {
                case CLOSED_EMPTY:
                    if (isOccupied) slotStates[i] = CLOSED_OCCUPIED;
                    break;
                case OPEN_EMPTY:
                    if (isOccupied) {
                        if (currentMillis - stateTimer[i] > PARK_DELAY_MS) {
                            slotServos[i].write(SERVO_CLOSE_ANGLE);
                            slotGateOpen[i] = false;
                            slotStates[i] = CLOSED_OCCUPIED;
                        }
                    } else {
                        stateTimer[i] = currentMillis; 
                        if (currentMillis - timeoutTimer[i] > GATE_TIMEOUT_MS) {
                            slotServos[i].write(SERVO_CLOSE_ANGLE);
                            slotGateOpen[i] = false;
                            slotStates[i] = CLOSED_EMPTY;
                        }
                    }
                    break;
                case CLOSED_OCCUPIED:
                    if (!isOccupied) slotStates[i] = CLOSED_EMPTY;
                    break;
                case OPEN_OCCUPIED:
                    if (!isOccupied) {
                        if (currentMillis - stateTimer[i] > LEAVE_DELAY_MS) {
                            slotServos[i].write(SERVO_CLOSE_ANGLE);
                            slotGateOpen[i] = false;
                            slotStates[i] = CLOSED_EMPTY;
                        }
                    } else {
                        stateTimer[i] = currentMillis;
                        if (currentMillis - timeoutTimer[i] > GATE_TIMEOUT_MS) {
                            slotServos[i].write(SERVO_CLOSE_ANGLE);
                            slotGateOpen[i] = false;
                            slotStates[i] = CLOSED_OCCUPIED;
                        }
                    }
                    break;
            }
        }
        vTaskDelay(pdMS_TO_TICKS(100));
    }
}