from types import SimpleNamespace

import pytest

from bridge import Bridge, ConfigError, load_config, parse_message

TOPIC = "devices/esp32-01/telemetry"
NOW = 1762171200


def test_with_ts():
    r = parse_message(TOPIC, b'{"temperature":23.4,"humidity":45.1,"ts":1762170000}', NOW)
    assert r == {"device_id": "esp32-01", "temperature": 23.4, "humidity": 45.1, "ts": 1762170000}


def test_without_ts_uses_receive_time():
    r = parse_message(TOPIC, b'{"temperature":23,"humidity":45}', NOW)
    assert r["ts"] == NOW
    assert r["temperature"] == 23.0


@pytest.mark.parametrize("payload", [b"not json", b"\xff\xfe", b"[1,2]", b""])
def test_invalid_json(payload):
    with pytest.raises(ValueError):
        parse_message(TOPIC, payload, NOW)


@pytest.mark.parametrize(
    "payload",
    [
        b'{"temperature":81,"humidity":45}',
        b'{"temperature":-41,"humidity":45}',
        b'{"temperature":23,"humidity":100.1}',
        b'{"temperature":23,"humidity":-1}',
    ],
)
def test_out_of_range(payload):
    with pytest.raises(ValueError, match="outside"):
        parse_message(TOPIC, payload, NOW)


@pytest.mark.parametrize(
    "payload",
    [
        b'{"humidity":45}',
        b'{"temperature":"23","humidity":45}',
        b'{"temperature":true,"humidity":45}',
        b'{"temperature":23,"humidity":45,"ts":"1762170000"}',
        b'{"temperature":23,"humidity":45,"ts":-5}',
    ],
)
def test_bad_fields(payload):
    with pytest.raises(ValueError):
        parse_message(TOPIC, payload, NOW)


@pytest.mark.parametrize("topic", ["devices//telemetry", "devices/a/b/telemetry", "other/a/telemetry"])
def test_bad_topic(topic):
    with pytest.raises(ValueError, match="topic"):
        parse_message(topic, b'{"temperature":23,"humidity":45}', NOW)


# --- configuration -----------------------------------------------------------

FULL_ENV = {
    "MQTT_HOST": "mosquitto",
    "MQTT_USER": "esp32",
    "MQTT_PASSWORD": "x",
    "INFLUX_URL": "http://influxdb:8086",
    "INFLUX_TOKEN": "t",
    "INFLUX_ORG": "o",
    "INFLUX_BUCKET": "b",
}


def test_config_defaults_port():
    assert load_config(FULL_ENV)["MQTT_PORT"] == 1883


def test_config_reports_all_missing_variables():
    with pytest.raises(ConfigError) as exc:
        load_config({"MQTT_HOST": "h", "INFLUX_URL": ""})
    message = str(exc.value)
    for name in ("MQTT_USER", "MQTT_PASSWORD", "INFLUX_URL", "INFLUX_TOKEN", "INFLUX_ORG", "INFLUX_BUCKET"):
        assert name in message
    assert "MQTT_HOST" not in message
    assert ".env.example" in message


@pytest.mark.parametrize("name", ["MQTT_PASSWORD", "INFLUX_TOKEN"])
def test_config_rejects_example_values(name):
    with pytest.raises(ConfigError, match="example value") as exc:
        load_config({**FULL_ENV, name: "change-me-from-env-example"})
    assert name in str(exc.value)


def test_config_reports_every_example_value():
    env = {**FULL_ENV, "MQTT_PASSWORD": "change-me-mqtt", "INFLUX_TOKEN": "change-me-influx-token"}
    with pytest.raises(ConfigError) as exc:
        load_config(env)
    assert "MQTT_PASSWORD" in str(exc.value) and "INFLUX_TOKEN" in str(exc.value)


def test_config_defaults_log_level_to_info():
    import logging

    assert load_config(FULL_ENV)["LOG_LEVEL"] == logging.INFO


def test_config_reads_log_level_case_insensitively():
    import logging

    assert load_config({**FULL_ENV, "LOG_LEVEL": "debug"})["LOG_LEVEL"] == logging.DEBUG
    assert load_config({**FULL_ENV, "LOG_LEVEL": "WARNING"})["LOG_LEVEL"] == logging.WARNING


def test_config_rejects_bad_log_level():
    with pytest.raises(ConfigError, match="LOG_LEVEL"):
        load_config({**FULL_ENV, "LOG_LEVEL": "verbose"})


def test_config_rejects_bad_port():
    with pytest.raises(ConfigError, match="MQTT_PORT"):
        load_config({**FULL_ENV, "MQTT_PORT": "abc"})


# --- MQTT callbacks (no broker needed) ---------------------------------------


class Reason:
    def __init__(self, failure):
        self.is_failure = failure

    def __str__(self):
        return "Not authorized" if self.is_failure else "Success"


class FakeClient:
    def __init__(self):
        self.subscriptions = []

    def subscribe(self, topic, qos=0):
        self.subscriptions.append((topic, qos))


class FakeWriteApi:
    def __init__(self):
        self.records = []

    def write(self, bucket, record):
        self.records.append((bucket, record))


@pytest.fixture
def handlers():
    return Bridge(FakeWriteApi(), "telemetry")


def test_subscribes_again_after_every_reconnect(handlers):
    client = FakeClient()
    handlers.on_connect(client, None, None, Reason(False), None)
    handlers.on_disconnect(client, None, None, 7, None)  # connection lost, paho reconnects by itself
    handlers.on_connect(client, None, None, Reason(False), None)
    assert client.subscriptions == [("devices/+/telemetry", 1)] * 2


def test_refused_connection_does_not_subscribe(handlers, caplog):
    client = FakeClient()
    with caplog.at_level("ERROR", logger="bridge"):
        handlers.on_connect(client, None, None, Reason(True), None)
    assert client.subscriptions == []
    assert "MQTT_USER" in caplog.text


def test_unexpected_disconnect_is_logged(handlers, caplog):
    with caplog.at_level("WARNING", logger="bridge"):
        handlers.on_disconnect(FakeClient(), None, None, 7, None)
    assert "reconnecting" in caplog.text


def test_readiness_follows_mqtt_subscription(tmp_path):
    ready_file = tmp_path / "bridge-ready"
    handlers = Bridge(FakeWriteApi(), "telemetry", ready_file)
    client = FakeClient()

    handlers.on_connect(client, None, None, Reason(False), None)
    assert not ready_file.exists()
    handlers.on_subscribe(client, None, 1, [Reason(True)], None)
    assert not ready_file.exists()
    handlers.on_subscribe(client, None, 2, [Reason(False)], None)
    assert ready_file.is_file()
    handlers.on_disconnect(client, None, None, 7, None)
    assert not ready_file.exists()
    handlers.on_connect(client, None, None, Reason(False), None)
    handlers.on_subscribe(client, None, 3, [Reason(False)], None)
    assert ready_file.is_file()


def test_valid_message_is_written(handlers):
    msg = SimpleNamespace(topic=TOPIC, payload=b'{"temperature":23.4,"humidity":45.1,"ts":1762170000}')
    handlers.on_message(None, None, msg)
    assert len(handlers.write_api.records) == 1
    bucket, point = handlers.write_api.records[0]
    assert bucket == "telemetry"
    line = point.to_line_protocol()
    assert line.startswith("climate,device_id=esp32-01 ")
    assert "temperature=23.4" in line and "humidity=45.1" in line


def test_invalid_message_is_dropped_not_fatal(handlers, caplog):
    msg = SimpleNamespace(topic=TOPIC, payload=b"not json")
    with caplog.at_level("WARNING", logger="bridge"):
        handlers.on_message(None, None, msg)
    assert handlers.write_api.records == []
    assert "Dropped message" in caplog.text


def test_with_rssi_and_uptime():
    payload = b'{"temperature":23.4,"humidity":45.1,"rssi":-62,"uptime_s":5000000,"ts":1762170000}'
    r = parse_message(TOPIC, payload, NOW)
    assert r == {
        "device_id": "esp32-01",
        "temperature": 23.4,
        "humidity": 45.1,
        "rssi": -62,
        "uptime_s": 5000000,
        "ts": 1762170000,
    }
    assert type(r["rssi"]) is int and type(r["uptime_s"]) is int


@pytest.mark.parametrize(
    ("payload", "dropped", "kept"),
    [
        (b'{"temperature":23.4,"humidity":45.1,"rssi":5,"uptime_s":100}', "rssi", "uptime_s"),
        (b'{"temperature":23.4,"humidity":45.1,"rssi":-121,"uptime_s":100}', "rssi", "uptime_s"),
        (b'{"temperature":23.4,"humidity":45.1,"rssi":-60.5,"uptime_s":100}', "rssi", "uptime_s"),
        (b'{"temperature":23.4,"humidity":45.1,"rssi":"-60","uptime_s":100}', "rssi", "uptime_s"),
        (b'{"temperature":23.4,"humidity":45.1,"rssi":true,"uptime_s":100}', "rssi", "uptime_s"),
        (b'{"temperature":23.4,"humidity":45.1,"rssi":-60,"uptime_s":-1}', "uptime_s", "rssi"),
        (b'{"temperature":23.4,"humidity":45.1,"rssi":-60,"uptime_s":12.5}', "uptime_s", "rssi"),
        (b'{"temperature":23.4,"humidity":45.1,"rssi":-60,"uptime_s":"100"}', "uptime_s", "rssi"),
        (b'{"temperature":23.4,"humidity":45.1,"rssi":-60,"uptime_s":false}', "uptime_s", "rssi"),
    ],
)
def test_bad_rssi_or_uptime_drops_only_that_field(payload, dropped, kept, caplog):
    with caplog.at_level("WARNING", logger="bridge"):
        r = parse_message(TOPIC, payload, NOW)
    assert r["temperature"] == 23.4 and r["humidity"] == 45.1
    assert dropped not in r
    assert kept in r
    assert f"Dropped {dropped}" in caplog.text


def test_rssi_and_uptime_are_written_as_influx_integers(handlers):
    payload = b'{"temperature":23.4,"humidity":45.1,"rssi":-62,"uptime_s":3600,"ts":1762170000}'
    handlers.on_message(None, None, SimpleNamespace(topic=TOPIC, payload=payload))
    _, point = handlers.write_api.records[0]
    line = point.to_line_protocol()
    assert "rssi=-62i" in line and "uptime_s=3600i" in line
    assert "temperature=23.4" in line and "humidity=45.1" in line


def test_bad_rssi_still_writes_temperature_and_humidity(handlers, caplog):
    payload = b'{"temperature":23.4,"humidity":45.1,"rssi":99,"uptime_s":3600,"ts":1762170000}'
    with caplog.at_level("WARNING", logger="bridge"):
        handlers.on_message(None, None, SimpleNamespace(topic=TOPIC, payload=payload))
    assert len(handlers.write_api.records) == 1
    line = handlers.write_api.records[0][1].to_line_protocol()
    assert "temperature=23.4" in line and "humidity=45.1" in line and "uptime_s=3600i" in line
    assert "rssi=" not in line
    assert "Dropped rssi" in caplog.text
