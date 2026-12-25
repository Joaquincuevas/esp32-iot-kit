import json
import random
from pathlib import Path

import paho.mqtt.client as mqtt
import pytest

from bridge import TOPIC as BRIDGE_TOPIC
from bridge import parse_message
from demo import DAY, DEVICE_ID, discovery_configs, history, reading

NOW = 1762171200
GOLDEN = Path(__file__).resolve().parent.parent / "firmware/test/test_ha_discovery/demo-01.expected"


def test_bridge_accepts_every_reading_of_a_day():
    for ts in range(NOW, NOW + DAY, 60):
        payload = json.dumps(reading(ts, random.Random(ts))).encode()
        parsed = parse_message(f"devices/{DEVICE_ID}/telemetry", payload, NOW)
        assert parsed["ts"] == ts
        assert -120 <= parsed["rssi"] <= 0
        assert parsed["uptime_s"] >= 0


def test_readings_vary_over_the_day():
    temperatures = [r["temperature"] for r in history(NOW, 24, 300, random.Random(1))]
    assert max(temperatures) - min(temperatures) > 5


def test_history_is_ordered_and_ends_before_now():
    past = history(NOW, 24, 300, random.Random(1))
    assert len(past) == 288
    assert [r["ts"] for r in past] == sorted(r["ts"] for r in past)
    assert past[0]["ts"] == NOW - DAY and past[-1]["ts"] < NOW
    assert [r["uptime_s"] for r in past] == sorted(r["uptime_s"] for r in past)
    assert past[-1]["uptime_s"] > past[0]["uptime_s"]


def test_device_is_marked_as_demo():
    assert DEVICE_ID.startswith("demo-")


def test_discovery_configs_point_at_the_telemetry_topic():
    configs = discovery_configs(DEVICE_ID, 10)
    payloads = [json.loads(payload) for _, payload in configs]
    assert [p["device_class"] for p in payloads] == ["temperature", "humidity", "signal_strength", "duration"]
    assert len({p["unique_id"] for p in payloads}) == 4
    item = reading(NOW, random.Random(1))
    for (topic, _), p in zip(configs, payloads):
        assert topic == f"homeassistant/sensor/{p['unique_id']}/config"
        assert p["state_topic"] == f"devices/{DEVICE_ID}/telemetry"
        field = p["value_template"].removeprefix("{{ value_json.").removesuffix(" }}")
        assert field in item
        assert p["state_class"] == "measurement"
        assert p["expire_after"] == 30
        assert p["device"]["identifiers"] == [DEVICE_ID]
    assert [p["unit_of_measurement"] for p in payloads] == ["°C", "%", "dBm", "s"]
    assert [p.get("entity_category") for p in payloads] == [None, None, "diagnostic", "diagnostic"]


def test_discovery_configs_match_the_firmware_byte_for_byte():
    # The native firmware test (firmware/test/test_ha_discovery) checks its own output against the same file.
    if not GOLDEN.exists():
        pytest.skip("needs the whole repository, not only bridge/")
    lines = GOLDEN.read_text(encoding="utf-8").splitlines()
    assert [line for config in discovery_configs(DEVICE_ID, 10) for line in config] == lines


@pytest.mark.parametrize(
    ("device_id", "object_id"),
    [("esp32-01", "esp32-01"), ("Living room.2#a+b", "Living_room_2_a_b"), ("cocina-ñ", "cocina-_")],
)
def test_discovery_topic_only_uses_allowed_characters(device_id, object_id):
    topic, payload = discovery_configs(device_id, 10)[0]
    assert topic == f"homeassistant/sensor/{object_id}_temperature/config"
    assert json.loads(payload)["device"]["name"] == device_id


def test_discovery_needs_a_device_id():
    with pytest.raises(ValueError):
        discovery_configs("", 10)


def test_bridge_ignores_discovery_topics():
    for topic, payload in discovery_configs(DEVICE_ID, 10):
        assert not mqtt.topic_matches_sub(BRIDGE_TOPIC, topic)
        with pytest.raises(ValueError, match="unexpected topic"):
            parse_message(topic, payload.encode(), NOW)
