# Changelog

[Read in English](../../CHANGELOG.md)

Todos los cambios relevantes de este proyecto se documentan aquí.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el proyecto usa [Semantic Versioning](https://semver.org/lang/es/).

## [Unreleased]

### Added

- Campos opcionales `rssi` (dBm) y `uptime_s` de 64 bits en la telemetría, validación en el bridge (descartando solo el campo inválido), dispositivo demo, sensores de diagnóstico en Home Assistant y una fila **Device health** en Grafana con documentación de troubleshooting EN/ES (#40).
- Guía de laboratorio de 90 minutos para clases ([docs/es/classroom.md](classroom.md) e [inglés](../classroom.md)) sin hardware, más un atajo `make readings` para consultar InfluxDB.
- Descubrimiento MQTT de Home Assistant: con `HA_DISCOVERY` activado (por defecto no) el firmware, y `make demo` con `HA_DISCOVERY=1`, publican configuraciones retenidas para que temperatura y humedad aparezcan en Home Assistant sin YAML; un perfil `homeassistant` opcional de compose para probarlo (#45).
- Modo demostración: `make demo` levanta todo el stack con un dispositivo simulado (`demo-01`, 24 horas de historial), sin ESP32. Crea `.env` con contraseñas aleatorias si no existe; `make demo-stop` detiene el dispositivo. El CI lo ejecuta de punta a punta (#23).
- Soluciones en ambos README para errores de configuración, credenciales de ejemplo, puertos ocupados, carga por USB y WiFi durante el inicio rápido.
- Build para el simulador Wokwi (`pio run -e wokwi`, `firmware/diagram.json`, `firmware/wokwi.toml`) y un job de CI que
  corre la simulación (DHT22 → WiFi → publicación MQTT) cuando existe el secret `WOKWI_CLI_TOKEN`.
- `make test`: un solo comando que compila el firmware, corre las pruebas del bridge y valida la configuración de compose.
- Devcontainer / Codespaces con PlatformIO, Docker y las pruebas listas; un camino de cero al primer PR y la
  arquitectura en una página en CONTRIBUTING; ROADMAP; mensaje de bienvenida para quien contribuye por primera vez;
  tabla de all-contributors; guías de triage y mantención con un script de reporte semanal.
- Un [código de conducta](../../CODE_OF_CONDUCT.md) con un contacto para reportes privados.
- Test de integración del bridge contra el Mosquitto real del stack (entrega, mensajes descartados, re-suscripción tras una desconexión, credenciales rechazadas), ejecutado en CI.
- Una [política de seguridad](../../SECURITY.md) con las versiones soportadas y cómo reportar vulnerabilidades en privado.
- `MOSQUITTO_PORT`, `INFLUX_PORT` y `GRAFANA_PORT` en `.env` cambian los puertos publicados en el host (por defecto `1883`, `8086` y `3000`).

### Changed

- Dependabot ya no propone saltos menores ni mayores de Python para la imagen del bridge, que se mantiene en Python 3.12.
- El firmware acepta un `WIFI_PASSWORD` vacío, para redes abiertas (las demás credenciales siguen siendo obligatorias).
- El Roadmap del README enlaza cada hito planificado con su issue (#25, #26, #27), añade el catálogo de sensores en YAML (a partir de #17 y #22) y lista alertas y anomalías, deep sleep, buffer offline y OTA firmado como hitos futuros.
- La [guía de hardware](hardware.md) ya no asigna una versión al deep sleep; remite al roadmap.
- Grafana se publica en `127.0.0.1` por defecto; define `GRAFANA_BIND=0.0.0.0` para abrirlo a la red local.

## [0.1.1] - 2026-11-24

### Added

- El firmware se detiene con un mensaje `[config]` claro si `config.h` conserva las credenciales de ejemplo.
- Tests del bridge para la reconexión (re-suscripción), credenciales rechazadas, mensajes descartados y la escritura a InfluxDB.
- Job de CI que valida el archivo de Docker Compose con `.env.example` y ejecuta el test de shell del entrypoint de Mosquitto.
- Mosquitto y el bridge se niegan a arrancar si un valor conserva el prefijo `change-me` de `.env.example`, con un mensaje claro.

### Changed

- El bridge informa de una sola vez todas las variables de entorno que faltan y valida `MQTT_PORT`, en lugar de fallar con la primera o con un traceback.
- `docker compose up` sin `.env` indica copiar `.env.example` en lugar de un error de ruta.
- La documentación (hardware, troubleshooting, CONTRIBUTING y CHANGELOG) está en inglés; las versiones en español están en `docs/es/`.

## [0.1.0] - 2026-11-03

### Added

- Firmware ESP32 (PlatformIO, Arduino): lectura de DHT22 con intervalo configurable y publicación JSON en `devices/{device_id}/telemetry`.
- Reconexión WiFi y MQTT con backoff exponencial (1 s a 60 s).
- Timestamp por NTP; si no hay sincronización, el mensaje se envía sin `ts`.
- Offsets de calibración de temperatura y humedad.
- Bridge Python 3.12 de MQTT a InfluxDB 2 con validación de mensajes, reconexión y tests con pytest.
- Docker Compose con Mosquitto (autenticación obligatoria), InfluxDB 2, Grafana y el bridge.
- Grafana con datasource y dashboard de temperatura y humedad por dispositivo provisionados automáticamente.
- Documentación de hardware y troubleshooting, y CI con GitHub Actions.

[Unreleased]: https://github.com/joaquincuevas/esp32-iot-kit/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/joaquincuevas/esp32-iot-kit/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/joaquincuevas/esp32-iot-kit/releases/tag/v0.1.0
