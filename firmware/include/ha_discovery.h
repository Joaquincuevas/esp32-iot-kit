#ifndef HA_DISCOVERY_H
#define HA_DISCOVERY_H

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

// Home Assistant MQTT discovery configs (single component discovery), one per reading. Plain C so the exact topics
// and payloads are tested on the host (pio test -e native); bridge/demo.py publishes the same bytes.
// https://www.home-assistant.io/integrations/mqtt/#mqtt-discovery

static const size_t HA_TOPIC_MAX = 128;
static const size_t HA_PAYLOAD_MAX = 640;

struct HaSensor {
  const char *key;  // field in the telemetry JSON, also the unique_id suffix
  const char *name;
  const char *deviceClass;
  const char *unit;
  const char *entityCategory;  // nullptr for primary sensors, "diagnostic" for device health
};

static const HaSensor HA_SENSORS[] = {
    {"temperature", "Temperature", "temperature", "\xC2\xB0" "C", nullptr},  // UTF-8 degree sign
    {"humidity", "Humidity", "humidity", "%", nullptr},
    {"rssi", "WiFi signal", "signal_strength", "dBm", "diagnostic"},
    {"uptime_s", "Uptime", "duration", "s", "diagnostic"},
};

// Readings may miss two intervals before Home Assistant shows the sensor as unavailable.
inline uint32_t haExpireAfterS(uint32_t readIntervalMs) { return (uint32_t)((3ULL * readIntervalMs + 999) / 1000); }

// Discovery topics only allow [a-zA-Z0-9_-]: every other character of the device id becomes '_'.
inline bool haObjectId(char *out, size_t size, const char *deviceId, const char *key) {
  size_t n = 0;
  for (const char *p = deviceId; *p; p++, n++) {
    if (n + 1 >= size) return false;
    char c = *p;
    bool allowed = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '-';
    out[n] = allowed ? c : '_';
  }
  if (n == 0) return false;
  int written = snprintf(out + n, size - n, "_%s", key);
  return written >= 0 && (size_t)written < size - n;
}

inline bool haDiscoveryTopic(char *out, size_t size, const char *deviceId, const HaSensor &sensor) {
  char objectId[HA_TOPIC_MAX];
  if (!haObjectId(objectId, sizeof(objectId), deviceId, sensor.key)) return false;
  int written = snprintf(out, size, "homeassistant/sensor/%s/config", objectId);
  return written >= 0 && (size_t)written < size;
}

// Appends to a fixed buffer and remembers whether anything did not fit, so the result is never a truncated payload.
struct HaJsonWriter {
  char *out;
  size_t size;
  size_t len;
  bool ok;

  void raw(const char *s) {
    for (; *s; s++) put(*s);
  }

  void put(char c) {
    if (!ok || len + 1 >= size) {
      ok = false;
      return;
    }
    out[len++] = c;
    out[len] = '\0';
  }

  void string(const char *s) {
    put('"');
    for (; *s; s++) {
      unsigned char c = (unsigned char)*s;
      if (c == '"' || c == '\\') {
        put('\\');
        put((char)c);
      } else if (c < 0x20) {
        char escaped[7];
        snprintf(escaped, sizeof(escaped), "\\u%04x", c);
        raw(escaped);
      } else {
        put((char)c);
      }
    }
    put('"');
  }

  void member(const char *key, const char *value) {
    string(key);
    put(':');
    string(value);
  }
};

// Builds the discovery config of one sensor. Returns false, leaving no usable payload, when it does not fit in `size`
// or the device id has no usable characters.
inline bool haDiscoveryPayload(char *out, size_t size, const char *deviceId, const char *stateTopic,
                               const HaSensor &sensor, uint32_t expireAfterS) {
  if (size == 0) return false;
  out[0] = '\0';
  char uniqueId[HA_TOPIC_MAX];
  char valueTemplate[64];
  char expire[16];
  if (!haObjectId(uniqueId, sizeof(uniqueId), deviceId, sensor.key)) return false;
  int written = snprintf(valueTemplate, sizeof(valueTemplate), "{{ value_json.%s }}", sensor.key);
  if (written < 0 || (size_t)written >= sizeof(valueTemplate)) return false;
  snprintf(expire, sizeof(expire), "%lu", (unsigned long)expireAfterS);

  HaJsonWriter w = {out, size, 0, true};
  w.put('{');
  w.member("name", sensor.name);
  w.put(',');
  w.member("unique_id", uniqueId);
  w.put(',');
  w.member("state_topic", stateTopic);
  w.put(',');
  w.member("value_template", valueTemplate);
  w.put(',');
  w.member("device_class", sensor.deviceClass);
  w.put(',');
  w.member("state_class", "measurement");
  w.put(',');
  w.member("unit_of_measurement", sensor.unit);
  if (sensor.entityCategory) {
    w.put(',');
    w.member("entity_category", sensor.entityCategory);
  }
  w.raw(",\"expire_after\":");
  w.raw(expire);
  w.raw(",\"device\":{\"identifiers\":[");
  w.string(deviceId);
  w.raw("],");
  w.member("name", deviceId);
  w.put(',');
  w.member("manufacturer", "esp32-iot-kit");
  w.put(',');
  w.member("model", "ESP32 + DHT22");
  w.raw("},\"origin\":{");
  w.member("name", "esp32-iot-kit");
  w.put(',');
  w.member("support_url", "https://github.com/Joaquincuevas/esp32-iot-kit");
  w.raw("}}");
  if (!w.ok) out[0] = '\0';
  return w.ok;
}

#endif
