import json
import random

from bridge import parse_message
from demo import DAY, DEVICE_ID, history, reading

NOW = 1762171200


def test_bridge_accepts_every_reading_of_a_day():
    for ts in range(NOW, NOW + DAY, 60):
        payload = json.dumps(reading(ts, random.Random(ts))).encode()
        parsed = parse_message(f"devices/{DEVICE_ID}/telemetry", payload, NOW)
        assert parsed["ts"] == ts


def test_readings_vary_over_the_day():
    temperatures = [r["temperature"] for r in history(NOW, 24, 300, random.Random(1))]
    assert max(temperatures) - min(temperatures) > 5


def test_history_is_ordered_and_ends_before_now():
    past = history(NOW, 24, 300, random.Random(1))
    assert len(past) == 288
    assert [r["ts"] for r in past] == sorted(r["ts"] for r in past)
    assert past[0]["ts"] == NOW - DAY and past[-1]["ts"] < NOW


def test_device_is_marked_as_demo():
    assert DEVICE_ID.startswith("demo-")
