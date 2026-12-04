# r/esp32

Check the flair/self-promotion rules. Post a dashboard screenshot or the Wokwi GIF.

**Title**

```
I made an ESP32 → MQTT → InfluxDB → Grafana template that's secure by default (and builds/simulates without hardware)
```

**Body**

```markdown
Every tutorial I followed left an anonymous MQTT broker and admin/admin Grafana, so I made the template I wanted:

- ESP32 + DHT22 publishes JSON over MQTT with exponential-backoff reconnects and NTP timestamps
- Mosquitto (password auth, no anonymous), a small Python bridge that validates readings, InfluxDB 2 and a
  provisioned Grafana dashboard, all in one `docker compose up -d --wait`
- Services refuse to start while any credential still says `change-me`
- `make test` builds the firmware and runs the tests on any machine; there's also a Wokwi simulator build

Repo: https://github.com/Joaquincuevas/esp32-iot-kit (MIT)

Looking for contributors: DS18B20 and BME280 support, ESP32-C3/S3 builds, a status LED, firmware unit tests, Home
Assistant discovery. All are scoped issues with hints, and none needs hardware to start.
```
