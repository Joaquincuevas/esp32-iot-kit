#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <esp_timer.h>
#include <time.h>

#include "backoff.h"

#if defined(USE_WOKWI_CONFIG)
#include "config.wokwi.h"
#elif defined(USE_EXAMPLE_CONFIG)
#warning "include/config.h not found: building with config.example.h placeholders"
#include "config.example.h"
#else
#include "config.h"
#endif

// Off unless config.h turns it on, so a config.h written before this option builds and behaves as before.
#ifndef HA_DISCOVERY
#define HA_DISCOVERY 0
#endif
#if HA_DISCOVERY
#include "ha_discovery.h"
#endif

static const char TOPIC[] = "devices/" DEVICE_ID "/telemetry";
static const uint32_t WIFI_CONNECT_TIMEOUT_MS = 15000;
static const time_t MIN_VALID_EPOCH = 1700000000;  // anything earlier means NTP has not synced

// True while config.h still has the placeholders from config.example.h (or empty credentials).
// An empty WIFI_PASSWORD is allowed: open networks (and the Wokwi simulator's "Wokwi-GUEST") have none.
static bool configIsPlaceholder() {
  const char *placeholders[] = {"your-wifi-ssid", "your-wifi-password", "your-mqtt-user", "your-mqtt-password"};
  const char *values[] = {WIFI_SSID, WIFI_PASSWORD, MQTT_USER, MQTT_PASSWORD};
  const bool mayBeEmpty[] = {false, true, false, false};
  for (size_t i = 0; i < 4; i++) {
    if ((values[i][0] == '\0' && !mayBeEmpty[i]) || strcmp(values[i], placeholders[i]) == 0) return true;
  }
  return false;
}

DHT dht(DHT_PIN, DHT22);
WiFiClient net;
PubSubClient mqtt(net);
Backoff wifiBackoff, mqttBackoff;
uint32_t lastReadMs;
bool readPending = true;
bool configInvalid = false;

bool ensureWifi() {
  if (WiFi.status() == WL_CONNECTED) return true;
  if (!wifiBackoff.due(millis())) return false;

  Serial.printf("[wifi] connecting to %s\n", WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  if (WiFi.waitForConnectResult(WIFI_CONNECT_TIMEOUT_MS) == WL_CONNECTED) {
    Serial.printf("[wifi] connected, ip=%s\n", WiFi.localIP().toString().c_str());
    wifiBackoff.reset();
    return true;
  }
  WiFi.disconnect();
  wifiBackoff.failed(millis());
  Serial.printf("[wifi] failed, retry in %u ms\n", wifiBackoff.waitMs);
  return false;
}

#if HA_DISCOVERY
// PubSubClient's default 256-byte packet is too small for a discovery config:
// fixed header (up to 5 bytes) + topic length (2) + topic + payload.
static const uint16_t MQTT_BUFFER_SIZE = 5 + 2 + HA_TOPIC_MAX + HA_PAYLOAD_MAX;
bool mqttBufferOk = false;

// Retained configs that make Home Assistant create the sensors, reading the telemetry topic.
void publishDiscovery() {
  if (!mqttBufferOk) {
    Serial.println("[ha] MQTT buffer too small, Home Assistant discovery not published");
    return;
  }
  static char topic[HA_TOPIC_MAX], payload[HA_PAYLOAD_MAX];
  for (const HaSensor &sensor : HA_SENSORS) {
    if (!haDiscoveryTopic(topic, sizeof(topic), DEVICE_ID, sensor) ||
        !haDiscoveryPayload(payload, sizeof(payload), DEVICE_ID, TOPIC, sensor, haExpireAfterS(READ_INTERVAL_MS))) {
      Serial.printf("[ha] %s discovery config does not fit in %u bytes (check DEVICE_ID), not published\n", sensor.key,
                    (unsigned)HA_PAYLOAD_MAX);
      continue;
    }
    bool ok = mqtt.publish(topic, payload, true);
    Serial.printf("[ha] %s %s\n", ok ? "published" : "publish failed", topic);
  }
}
#endif

bool ensureMqtt() {
  if (mqtt.connected()) return true;
  if (!mqttBackoff.due(millis())) return false;

  Serial.printf("[mqtt] connecting to %s:%d\n", MQTT_HOST, MQTT_PORT);
  if (mqtt.connect(DEVICE_ID, MQTT_USER, MQTT_PASSWORD)) {
    Serial.println("[mqtt] connected");
    mqttBackoff.reset();
#if HA_DISCOVERY
    publishDiscovery();
#endif
    return true;
  }
  mqttBackoff.failed(millis());
  Serial.printf("[mqtt] failed, state=%d, retry in %u ms\n", mqtt.state(), mqttBackoff.waitMs);
  return false;
}

void publishReading() {
  float t = dht.readTemperature();
  float h = dht.readHumidity();
  if (isnan(t) || isnan(h)) {
    Serial.println("[dht] read failed, check wiring");
    return;
  }

  int rssi = WiFi.RSSI();
  // 64-bit monotonic clock; millis() wraps every 49.7 days.
  long long uptimeS = esp_timer_get_time() / 1000000LL;

  char payload[160];
  time_t now = time(nullptr);
  // Without NTP the timestamp is omitted and the bridge uses its receive time.
  if (now >= MIN_VALID_EPOCH) {
    snprintf(payload, sizeof(payload),
             "{\"temperature\":%.2f,\"humidity\":%.2f,\"rssi\":%d,\"uptime_s\":%lld,\"ts\":%ld}",
             t + TEMP_OFFSET_C, h + HUMIDITY_OFFSET, rssi, uptimeS, (long)now);
  } else {
    snprintf(payload, sizeof(payload),
             "{\"temperature\":%.2f,\"humidity\":%.2f,\"rssi\":%d,\"uptime_s\":%lld}",
             t + TEMP_OFFSET_C, h + HUMIDITY_OFFSET, rssi, uptimeS);
  }

  bool ok = mqtt.publish(TOPIC, payload);
  Serial.printf("[mqtt] %s %s %s\n", ok ? "published" : "publish failed", TOPIC, payload);
}

void setup() {
  Serial.begin(115200);
  configInvalid = configIsPlaceholder();
  if (configInvalid) return;  // loop() keeps explaining what to fix
  dht.begin();
  WiFi.mode(WIFI_STA);
  configTime(0, 0, NTP_SERVER);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
#if HA_DISCOVERY
  mqttBufferOk = mqtt.setBufferSize(MQTT_BUFFER_SIZE);
  if (!mqttBufferOk) Serial.printf("[ha] could not allocate a %u-byte MQTT buffer\n", (unsigned)MQTT_BUFFER_SIZE);
#endif
}

void loop() {
  if (configInvalid) {
    Serial.println("[config] WIFI_SSID, WIFI_PASSWORD, MQTT_USER or MQTT_PASSWORD still has its example value.");
    Serial.println("[config] Copy firmware/include/config.example.h to config.h, fill it in and flash again.");
    delay(5000);
    return;
  }
  if (!ensureWifi() || !ensureMqtt()) return;
  mqtt.loop();

  if (readPending || millis() - lastReadMs >= READ_INTERVAL_MS) {
    readPending = false;
    lastReadMs = millis();
    publishReading();
  }
}
