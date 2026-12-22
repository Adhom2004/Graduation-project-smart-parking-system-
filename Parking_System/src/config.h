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

#define PARK_DOC_ID "gizaSmartPark"
#define PUSH_INTERVAL 5000 

#define PARK_LAT 29.9792
#define PARK_LON 31.1342

#define MQTT_BROKER "9af67cc278c1431bbadb4806ff268815.s1.eu.hivemq.cloud"
#define MQTT_PORT   8883
#define MQTT_USER   "gizaSmartPark_sensors_User"
#define MQTT_PASS   "gizaSmartPark_sensors_Password_12345678"
#define MQTT_TOPIC  "parks/gizaSmartPark/status"
#define MQTT_CMD_TOPIC "parks/gizaSmartPark/slots/cmd"
#define MQTT_BUFFER_SIZE 1024

#define NTP_SERVER "pool.ntp.org"
#define NTP_OFFSET 0
#define NTP_UPDATE 60000

#define OCCUPANCY_THRESHOLD 9.0
#define SENSOR_MIN_DISTANCE 2.0
#define SERVO_OPEN_ANGLE    90
#define SERVO_CLOSE_ANGLE   0
#define PARK_DELAY_MS       5000
#define LEAVE_DELAY_MS      3000
#define GATE_TIMEOUT_MS     60000

#if defined(CONFIG_IDF_TARGET_ESP32S3)
  #define PIN_TRIGGER 4
  #define PIN_ECHO_0  6
  #define PIN_ECHO_1  7
  #define PIN_ECHO_2  8
  #define PIN_ECHO_3  9
  #define PIN_ECHO_4  10
  #define PIN_ECHO_5  11
  #define PIN_ECHO_6  12
  #define PIN_ECHO_7  13
  
  #define PIN_SERVO_0 14
  #define PIN_SERVO_1 15
  #define PIN_SERVO_2 16
  #define PIN_SERVO_3 17
  #define PIN_SERVO_4 18
  #define PIN_SERVO_5 40
  #define PIN_SERVO_6 41
  #define PIN_SERVO_7 42
#else
  #define PIN_TRIGGER 5
  #define PIN_ECHO_0  18
  #define PIN_ECHO_1  19
  #define PIN_ECHO_2  21
  #define PIN_ECHO_3  22
  #define PIN_ECHO_4  23
  #define PIN_ECHO_5  25
  #define PIN_ECHO_6  26
  #define PIN_ECHO_7  2
  
  #define PIN_SERVO_0 13
  #define PIN_SERVO_1 12
  #define PIN_SERVO_2 14
  #define PIN_SERVO_3 27
  #define PIN_SERVO_4 4
  #define PIN_SERVO_5 16
  #define PIN_SERVO_6 17
  #define PIN_SERVO_7 32
#endif

#define SERIAL_BAUD_RATE 115200
#define LOG_QUEUE_SIZE   20

#define TASK_LOG_STACK       2048
#define TASK_LOG_PRIORITY    1
#define TASK_WIFI_STACK      3072
#define TASK_WIFI_PRIORITY   1
#define TASK_COMM_STACK      8192
#define TASK_COMM_PRIORITY   1
#define TASK_MEAS_STACK      4096
#define TASK_MEAS_PRIORITY   3
#define TASK_GATE_STACK      3072
#define TASK_GATE_PRIORITY   2

#define WIFI_RECONNECT_DELAY 4000
#define WIFI_CHECK_DELAY     1000
#define MEASURE_FREQ_MS      200
#define SEMAPHORE_TIMEOUT_MS 60
#define COMMS_LOOP_DELAY_MS  20
#define TRIGGER_PULSE_US     10

#define SPEED_OF_SOUND_CM_US 0.0343

#endif