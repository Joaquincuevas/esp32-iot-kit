#include <unity.h>

#include <stdio.h>
#include <string.h>

#include "ha_discovery.h"

// Expected topics and payloads of the simulated device (bridge/demo.py), shared with bridge/test_demo.py.
static const char GOLDEN_FILE[] = "test/test_ha_discovery/demo-01.expected";
static const char TELEMETRY[] = "devices/esp32-01/telemetry";

void setUp(void) {}

void tearDown(void) {}

// Minimal JSON validator: enough to prove a payload parses, without a JSON library on the device.
static const char *skipSpace(const char *p) {
  while (*p == ' ' || *p == '\n' || *p == '\r' || *p == '\t') p++;
  return p;
}

static const char *parseValue(const char *p);

static const char *parseString(const char *p) {
  if (*p++ != '"') return nullptr;
  while (*p != '"') {
    if ((unsigned char)*p < 0x20) return nullptr;
    if (*p == '\\') {
      p++;
      if (*p == 'u') {
        for (int i = 1; i <= 4; i++) {
          if (!strchr("0123456789abcdefABCDEF", p[i]) || p[i] == '\0') return nullptr;
        }
        p += 4;
      } else if (!*p || !strchr("\"\\/bfnrt", *p)) {
        return nullptr;
      }
    }
    p++;
  }
  return p + 1;
}

static const char *parseNumber(const char *p) {
  const char *start = p;
  if (*p == '-') p++;
  while (*p >= '0' && *p <= '9') p++;
  if (*p == '.') {
    p++;
    while (*p >= '0' && *p <= '9') p++;
  }
  return p == start ? nullptr : p;
}

static const char *parseContainer(const char *p, char close, bool object) {
  p = skipSpace(p + 1);
  if (*p == close) return p + 1;
  while (true) {
    if (object) {
      p = parseString(skipSpace(p));
      if (!p) return nullptr;
      p = skipSpace(p);
      if (*p++ != ':') return nullptr;
    }
    p = parseValue(p);
    if (!p) return nullptr;
    p = skipSpace(p);
    if (*p == close) return p + 1;
    if (*p++ != ',') return nullptr;
  }
}

static const char *parseValue(const char *p) {
  p = skipSpace(p);
  if (*p == '{') return parseContainer(p, '}', true);
  if (*p == '[') return parseContainer(p, ']', false);
  if (*p == '"') return parseString(p);
  if (!strncmp(p, "true", 4)) return p + 4;
  if (!strncmp(p, "false", 5)) return p + 5;
  if (!strncmp(p, "null", 4)) return p + 4;
  return parseNumber(p);
}

static bool isJson(const char *s) {
  const char *end = parseValue(s);
  return end && *skipSpace(end) == '\0';
}

// Value of a top-level string member, as written by the builder (no escapes in the fields read here).
static void stringMember(const char *payload, const char *key, char *out, size_t size) {
  char needle[48];
  snprintf(needle, sizeof(needle), "\"%s\":\"", key);
  const char *start = strstr(payload, needle);
  TEST_ASSERT_NOT_NULL_MESSAGE(start, needle);
  start += strlen(needle);
  const char *end = strchr(start, '"');
  TEST_ASSERT_NOT_NULL(end);
  TEST_ASSERT_LESS_THAN(size, (size_t)(end - start));
  memcpy(out, start, end - start);
  out[end - start] = '\0';
}

static void build(const char *deviceId, const HaSensor &sensor, char *topic, char *payload) {
  TEST_ASSERT_TRUE(haDiscoveryTopic(topic, HA_TOPIC_MAX, deviceId, sensor));
  TEST_ASSERT_TRUE(haDiscoveryPayload(payload, HA_PAYLOAD_MAX, deviceId, TELEMETRY, sensor, 180));
}

void test_topics_follow_the_discovery_format(void) {
  char topic[HA_TOPIC_MAX];
  TEST_ASSERT_TRUE(haDiscoveryTopic(topic, sizeof(topic), "esp32-01", HA_SENSORS[0]));
  TEST_ASSERT_EQUAL_STRING("homeassistant/sensor/esp32-01_temperature/config", topic);
  TEST_ASSERT_TRUE(haDiscoveryTopic(topic, sizeof(topic), "esp32-01", HA_SENSORS[1]));
  TEST_ASSERT_EQUAL_STRING("homeassistant/sensor/esp32-01_humidity/config", topic);
  TEST_ASSERT_TRUE(haDiscoveryTopic(topic, sizeof(topic), "esp32-01", HA_SENSORS[2]));
  TEST_ASSERT_EQUAL_STRING("homeassistant/sensor/esp32-01_rssi/config", topic);
  TEST_ASSERT_TRUE(haDiscoveryTopic(topic, sizeof(topic), "esp32-01", HA_SENSORS[3]));
  TEST_ASSERT_EQUAL_STRING("homeassistant/sensor/esp32-01_uptime_s/config", topic);
}

void test_payloads_are_json_and_read_the_telemetry_topic(void) {
  char topic[HA_TOPIC_MAX], payload[HA_PAYLOAD_MAX], field[96];
  const char *templates[] = {
      "{{ value_json.temperature }}",
      "{{ value_json.humidity }}",
      "{{ value_json.rssi }}",
      "{{ value_json.uptime_s }}",
  };
  for (size_t i = 0; i < 4; i++) {
    build("esp32-01", HA_SENSORS[i], topic, payload);
    TEST_ASSERT_TRUE_MESSAGE(isJson(payload), payload);
    stringMember(payload, "state_topic", field, sizeof(field));
    TEST_ASSERT_EQUAL_STRING(TELEMETRY, field);
    stringMember(payload, "value_template", field, sizeof(field));
    TEST_ASSERT_EQUAL_STRING(templates[i], field);
    stringMember(payload, "state_class", field, sizeof(field));
    TEST_ASSERT_EQUAL_STRING("measurement", field);
    if (i >= 2) {
      stringMember(payload, "entity_category", field, sizeof(field));
      TEST_ASSERT_EQUAL_STRING("diagnostic", field);
    } else {
      TEST_ASSERT_NULL(strstr(payload, "\"entity_category\""));
    }
    TEST_ASSERT_NOT_NULL(strstr(payload, "\"expire_after\":180,"));
    TEST_ASSERT_NOT_NULL(strstr(payload, "\"device\":{\"identifiers\":[\"esp32-01\"],\"name\":\"esp32-01\""));
  }
}

void test_unique_ids_differ_and_match_the_topic(void) {
  char topic[HA_TOPIC_MAX], payload[HA_PAYLOAD_MAX], ids[4][64], expectedTopic[HA_TOPIC_MAX];
  for (size_t i = 0; i < 4; i++) {
    build("esp32-01", HA_SENSORS[i], topic, payload);
    stringMember(payload, "unique_id", ids[i], sizeof(ids[i]));
    snprintf(expectedTopic, sizeof(expectedTopic), "homeassistant/sensor/%s/config", ids[i]);
    TEST_ASSERT_EQUAL_STRING(expectedTopic, topic);
  }
  TEST_ASSERT_EQUAL_STRING("esp32-01_temperature", ids[0]);
  TEST_ASSERT_EQUAL_STRING("esp32-01_humidity", ids[1]);
  TEST_ASSERT_EQUAL_STRING("esp32-01_rssi", ids[2]);
  TEST_ASSERT_EQUAL_STRING("esp32-01_uptime_s", ids[3]);
}

void test_disallowed_characters_become_underscores_in_topic_and_unique_id(void) {
  char topic[HA_TOPIC_MAX], payload[HA_PAYLOAD_MAX], field[64];
  build("Living room.2#a+b", HA_SENSORS[0], topic, payload);
  TEST_ASSERT_EQUAL_STRING("homeassistant/sensor/Living_room_2_a_b_temperature/config", topic);
  TEST_ASSERT_TRUE_MESSAGE(isJson(payload), payload);
  stringMember(payload, "unique_id", field, sizeof(field));
  TEST_ASSERT_EQUAL_STRING("Living_room_2_a_b_temperature", field);
  // The device keeps its real id and name.
  TEST_ASSERT_NOT_NULL(strstr(payload, "\"identifiers\":[\"Living room.2#a+b\"],\"name\":\"Living room.2#a+b\""));
}

void test_quotes_backslashes_and_control_characters_are_escaped(void) {
  char topic[HA_TOPIC_MAX], payload[HA_PAYLOAD_MAX];
  build("say \"hi\"\\\t", HA_SENSORS[1], topic, payload);
  TEST_ASSERT_EQUAL_STRING("homeassistant/sensor/say__hi____humidity/config", topic);
  TEST_ASSERT_TRUE_MESSAGE(isJson(payload), payload);
  TEST_ASSERT_NOT_NULL(strstr(payload, "\"identifiers\":[\"say \\\"hi\\\"\\\\\\u0009\"]"));
}

void test_non_ascii_device_id_is_kept_in_the_payload_only(void) {
  char topic[HA_TOPIC_MAX], payload[HA_PAYLOAD_MAX];
  build("cocina-\xC3\xB1", HA_SENSORS[0], topic, payload);
  TEST_ASSERT_EQUAL_STRING("homeassistant/sensor/cocina-___temperature/config", topic);
  TEST_ASSERT_TRUE(isJson(payload));
  TEST_ASSERT_NOT_NULL(strstr(payload, "\"name\":\"cocina-\xC3\xB1\""));
}

void test_empty_or_too_long_device_id_is_refused(void) {
  char topic[HA_TOPIC_MAX], payload[HA_PAYLOAD_MAX];
  TEST_ASSERT_FALSE(haDiscoveryTopic(topic, sizeof(topic), "", HA_SENSORS[0]));
  TEST_ASSERT_FALSE(haDiscoveryPayload(payload, sizeof(payload), "", TELEMETRY, HA_SENSORS[0], 180));

  char longId[200];
  memset(longId, 'x', sizeof(longId) - 1);
  longId[sizeof(longId) - 1] = '\0';
  TEST_ASSERT_FALSE(haDiscoveryTopic(topic, sizeof(topic), longId, HA_SENSORS[0]));
  TEST_ASSERT_FALSE(haDiscoveryPayload(payload, sizeof(payload), longId, TELEMETRY, HA_SENSORS[0], 180));
}

void test_a_buffer_too_small_gives_no_payload_instead_of_a_truncated_one(void) {
  char full[HA_PAYLOAD_MAX];
  TEST_ASSERT_TRUE(haDiscoveryPayload(full, sizeof(full), "esp32-01", TELEMETRY, HA_SENSORS[0], 180));
  size_t needed = strlen(full) + 1;

  char small[HA_PAYLOAD_MAX];
  memset(small, 'z', sizeof(small));
  TEST_ASSERT_FALSE(haDiscoveryPayload(small, needed - 1, "esp32-01", TELEMETRY, HA_SENSORS[0], 180));
  TEST_ASSERT_EQUAL_STRING("", small);
  TEST_ASSERT_FALSE(haDiscoveryPayload(small, 0, "esp32-01", TELEMETRY, HA_SENSORS[0], 180));

  TEST_ASSERT_TRUE(haDiscoveryPayload(small, needed, "esp32-01", TELEMETRY, HA_SENSORS[0], 180));
  TEST_ASSERT_EQUAL_STRING(full, small);

  char topic[20];
  TEST_ASSERT_FALSE(haDiscoveryTopic(topic, sizeof(topic), "esp32-01", HA_SENSORS[0]));
}

void test_longest_documented_device_id_fits_the_mqtt_buffer(void) {
  // 32 characters, the longest MQTT 3.1 client id brokers must accept.
  const char id[] = "abcdefghijklmnopqrstuvwxyz012345";
  char topic[HA_TOPIC_MAX], payload[HA_PAYLOAD_MAX], telemetry[96];
  snprintf(telemetry, sizeof(telemetry), "devices/%s/telemetry", id);
  for (size_t i = 0; i < 4; i++) {
    TEST_ASSERT_TRUE(haDiscoveryTopic(topic, sizeof(topic), id, HA_SENSORS[i]));
    TEST_ASSERT_TRUE(haDiscoveryPayload(payload, sizeof(payload), id, telemetry, HA_SENSORS[i], 180));
  }
}

void test_expire_after_allows_two_missed_readings(void) {
  TEST_ASSERT_EQUAL_UINT32(180, haExpireAfterS(60000));
  TEST_ASSERT_EQUAL_UINT32(15, haExpireAfterS(5000));
  TEST_ASSERT_EQUAL_UINT32(30, haExpireAfterS(10000));
  TEST_ASSERT_EQUAL_UINT32(2, haExpireAfterS(500));
  TEST_ASSERT_EQUAL_UINT32(12884902, haExpireAfterS(UINT32_MAX));
}

static void readLine(FILE *f, char *out, size_t size) {
  TEST_ASSERT_NOT_NULL(fgets(out, (int)size, f));
  out[strcspn(out, "\n")] = '\0';
}

void test_matches_the_configs_of_the_simulated_device(void) {
  FILE *f = fopen(GOLDEN_FILE, "r");
  TEST_ASSERT_NOT_NULL_MESSAGE(f, GOLDEN_FILE);
  char expected[HA_PAYLOAD_MAX], topic[HA_TOPIC_MAX], payload[HA_PAYLOAD_MAX];
  for (size_t i = 0; i < 4; i++) {
    TEST_ASSERT_TRUE(haDiscoveryTopic(topic, sizeof(topic), "demo-01", HA_SENSORS[i]));
    TEST_ASSERT_TRUE(haDiscoveryPayload(payload, sizeof(payload), "demo-01", "devices/demo-01/telemetry",
                                        HA_SENSORS[i], haExpireAfterS(10000)));
    readLine(f, expected, sizeof(expected));
    TEST_ASSERT_EQUAL_STRING(expected, topic);
    readLine(f, expected, sizeof(expected));
    TEST_ASSERT_EQUAL_STRING(expected, payload);
  }
  fclose(f);
}

int main(int argc, char **argv) {
  (void)argc;
  (void)argv;
  UNITY_BEGIN();
  RUN_TEST(test_topics_follow_the_discovery_format);
  RUN_TEST(test_payloads_are_json_and_read_the_telemetry_topic);
  RUN_TEST(test_unique_ids_differ_and_match_the_topic);
  RUN_TEST(test_disallowed_characters_become_underscores_in_topic_and_unique_id);
  RUN_TEST(test_quotes_backslashes_and_control_characters_are_escaped);
  RUN_TEST(test_non_ascii_device_id_is_kept_in_the_payload_only);
  RUN_TEST(test_empty_or_too_long_device_id_is_refused);
  RUN_TEST(test_a_buffer_too_small_gives_no_payload_instead_of_a_truncated_one);
  RUN_TEST(test_longest_documented_device_id_fits_the_mqtt_buffer);
  RUN_TEST(test_expire_after_allows_two_missed_readings);
  RUN_TEST(test_matches_the_configs_of_the_simulated_device);
  return UNITY_END();
}
