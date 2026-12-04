# LinkedIn (español)

```
Casi todos los tutoriales de ESP32 + MQTT + Grafana terminan con un broker sin contraseña y Grafana con admin/admin. Por eso armé esp32-iot-kit, una plantilla open source que es segura desde el primer `docker compose up`:

🔌 ESP32 + DHT22 que publica por MQTT, reconecta con backoff exponencial y marca la hora con NTP.
🔒 Mosquitto con autenticación y sin acceso anónimo. Los servicios no arrancan mientras quede una credencial "change-me".
📊 Un bridge en Python valida cada lectura, la guarda en InfluxDB y la muestra en Grafana.
🧪 `make test` compila el firmware y corre las pruebas sin hardware, y hay una versión para el simulador Wokwi.

Busco colaboradores: sensores DS18B20 y BME280, placas ESP32-C3 y S3, integración con Home Assistant, documentación y traducciones. Todos los issues traen pista y criterios de aceptación.

👉 https://github.com/Joaquincuevas/esp32-iot-kit

#IoT #ESP32 #OpenSource #Grafana #MQTT #Chile #UAndes
```

Short version for MeshChile / local IoT groups:

```
Hice una plantilla open source para llevar un ESP32 con sensor a Grafana (MQTT + InfluxDB) en un solo docker compose, segura por defecto. Sirve para monitorear nodos, salas o invernaderos. Busco feedback y colaboradores: https://github.com/Joaquincuevas/esp32-iot-kit
```
