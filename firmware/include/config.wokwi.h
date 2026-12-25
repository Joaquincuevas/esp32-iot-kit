// Configuration for the Wokwi simulator (pio run -e wokwi). Not for real devices.
// Wokwi-GUEST is the simulator's open WiFi; test.mosquitto.org:1884 is a public broker that accepts the
// documented demo user "rw" / "readwrite" (https://test.mosquitto.org). Readings published there are public.
#pragma once

#define WIFI_SSID          "Wokwi-GUEST"
#define WIFI_PASSWORD      ""

#define MQTT_HOST          "test.mosquitto.org"
#define MQTT_PORT          1884
#define MQTT_USER          "rw"
#define MQTT_PASSWORD      "readwrite"

#define DEVICE_ID          "esp32-iot-kit-wokwi"

#define DHT_PIN            4
#define READ_INTERVAL_MS   5000

#define TEMP_OFFSET_C      0.0f
#define HUMIDITY_OFFSET    0.0f

#define NTP_SERVER         "pool.ntp.org"

// Off: on the public broker, retained discovery configs would stay there for anyone to read.
#define HA_DISCOVERY       0
