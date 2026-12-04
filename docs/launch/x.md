# X (thread)

```
1/ Every ESP32 → Grafana tutorial ends with an anonymous MQTT broker and admin/admin.
I built the template I wanted: secure by default, one docker compose, and it builds/simulates without hardware. 🧵
```

```
2/ ESP32 + DHT22 → MQTT (backoff reconnect, NTP timestamps) → Mosquitto with auth → Python bridge that validates →
InfluxDB 2 → provisioned Grafana dashboard. Services refuse to start while a credential still says change-me.
```

```
3/ No board? `make test` builds the firmware and runs the tests; there's a Wokwi simulator build too.
Good first issues: DS18B20/BME280, ESP32-C3/S3, status LED, Home Assistant discovery.
https://github.com/Joaquincuevas/esp32-iot-kit #ESP32 #IoT
```
