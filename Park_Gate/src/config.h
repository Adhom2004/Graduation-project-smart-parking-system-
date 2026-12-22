#ifndef CONFIG_H
#define CONFIG_H

//#define SIMULATION_MODE 

#ifdef SIMULATION_MODE
  #define WIFI_SSID "Wokwi-GUEST"
  #define WIFI_PASS ""
#else
  #define WIFI_SSID "Adham"
  #define WIFI_PASS "12345678"
#endif

#define MQTT_BROKER "9af67cc278c1431bbadb4806ff268815.s1.eu.hivemq.cloud"
#define MQTT_PORT   8883
#define MQTT_USER   "gizaSmartPark_Gate_User"
#define MQTT_PASS   "gizaSmartPark_Gate_Password_12345678"
#define MQTT_BUFFER_SIZE 1024
#define JSON_STATUS_BUFFER_SIZE 256
#define JSON_REPORT_BUFFER_SIZE 384

#define GATE_STATUS_TOPIC  "parks/gizaSmartPark/gate/status"
#define GATE_COMMAND_TOPIC "parks/gizaSmartPark/gate/cmd"
#define GATE_REPORT_TOPIC  "parks/gizaSmartPark/gate/report"

#define CAR_DETECT_THRESHOLD 15.0  
#define SENSOR_MIN_DISTANCE  2.0
#define SERVO_OPEN_ANGLE     90
#define SERVO_CLOSE_ANGLE    0
#define AUTO_CLOSE_DELAY     10000 

#if defined(CONFIG_IDF_TARGET_ESP32S3)
  #define PIN_TRIGGER      4
  #define PIN_ECHO_1       6
  #define PIN_ECHO_2       7
  #define PIN_ECHO_3       8
  #define PIN_SERVO_ENTRY  9
  #define PIN_SERVO_EXIT   10
#else
  #define PIN_TRIGGER3     18 
  #define PIN_TRIGGER2     19
  #define PIN_TRIGGER1     12
  #define PIN_ECHO_3       5
  #define PIN_ECHO_2       21
  #define PIN_ECHO_1       13
  #define PIN_SERVO_ENTRY  22
  #define PIN_SERVO_EXIT   23
#endif

#define SERIAL_BAUD_RATE 115200
#define LOG_QUEUE_SIZE   20

#define TASK_LOG_STACK       2048
#define TASK_LOG_PRIORITY    1
#define TASK_WIFI_STACK      3072
#define TASK_WIFI_PRIORITY   1
#define TASK_COMM_STACK      8192
#define TASK_COMM_PRIORITY   1
#define TASK_MEAS_STACK      3072
#define TASK_MEAS_PRIORITY   3

#define WIFI_RECONNECT_DELAY 4000
#define WIFI_CHECK_DELAY     1000
#define MEASURE_FREQ_MS      1000
#define SEMAPHORE_TIMEOUT_MS 60
#define COMMS_LOOP_DELAY_MS  20
#define TRIGGER_PULSE_US     10

#define SPEED_OF_SOUND_CM_US 0.0343
#define PERIODIC_UPDATE_INTERVAL_MS 5000

#endif