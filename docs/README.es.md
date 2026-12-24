# esp32-iot-kit

Plantilla IoT lista para usar: un ESP32 con DHT22 publica temperatura y humedad por MQTT y las ves en Grafana en minutos.

[Read in English](../README.md)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](../LICENSE)
[![CI](https://github.com/joaquincuevas/esp32-iot-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/joaquincuevas/esp32-iot-kit/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/joaquincuevas/esp32-iot-kit)](https://github.com/joaquincuevas/esp32-iot-kit/releases)
[![Good first issues](https://img.shields.io/github/issues/Joaquincuevas/esp32-iot-kit/good%20first%20issue?color=7057ff&label=good%20first%20issues)](https://github.com/Joaquincuevas/esp32-iot-kit/labels/good%20first%20issue)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](es/CONTRIBUTING.md)
<!-- ALL-CONTRIBUTORS-BADGE:START - Do not remove or modify this section -->
[![All Contributors](https://img.shields.io/badge/all_contributors-4-orange.svg?style=flat-square)](#contributors-)
<!-- ALL-CONTRIBUTORS-BADGE:END -->

![Dashboard de Grafana con paneles de temperatura y humedad](img/dashboard.png)

## Contribuye

No necesitas un ESP32 para ayudar: `make test` compila el firmware (y una versión para el simulador
[Wokwi](https://wokwi.com)) y corre las pruebas del bridge en cualquier computador. Cuentan el firmware, el bridge,
Grafana, la documentación, las traducciones y las fotos de tu montaje, y cada persona que aporta aparece
[más abajo](#colaboradores).

- 🟢 [Good first issues](https://github.com/Joaquincuevas/esp32-iot-kit/labels/good%20first%20issue), cada uno con
  los archivos a tocar, criterios de aceptación y una pista
- ⚡ [![Abrir en GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/esp32-iot-kit?quickstart=1):
  PlatformIO, Docker y las pruebas listos al iniciar
- 🗺️ [ROADMAP.md](../ROADMAP.md) · [CONTRIBUTING.md](es/CONTRIBUTING.md) ·
  [Discussions](https://github.com/Joaquincuevas/esp32-iot-kit/discussions)

## Pruébalo sin hardware

¿Todavía no tienes un ESP32? Con Docker y `make`, un comando levanta todo el stack y un dispositivo simulado:

```bash
git clone https://github.com/joaquincuevas/esp32-iot-kit.git && cd esp32-iot-kit && make demo
```

Abre <http://localhost:3000/d/esp32-climate> (usuario y contraseña: `GRAFANA_ADMIN_USER`/`GRAFANA_ADMIN_PASSWORD` del `.env` que creó). `demo-01` llega con 24 horas de historial simulado y una lectura nueva cada 10 segundos, por el mismo tópico MQTT que usa una placa real.

`make demo-stop` detiene el dispositivo simulado. Para borrar también sus datos, ejecuta `docker compose --profile demo down -v`, que elimina **todas** las lecturas guardadas.

## Inicio rápido

Necesitas un ESP32 DevKit con un sensor DHT22 ([cableado](#hardware-requerido)), Docker con Compose v2.20+ y [PlatformIO](https://platformio.org/install/cli).

1. Clona el repositorio:
   ```bash
   git clone https://github.com/joaquincuevas/esp32-iot-kit.git && cd esp32-iot-kit
   ```
2. Crea `.env` y cambia **todos** los valores `change-me-*` (por ejemplo con `openssl rand -hex 24`). Mosquitto y el bridge se niegan a arrancar mientras algún valor empiece con `change-me`:
   ```bash
   cp .env.example .env
   ```
3. Levanta Mosquitto, InfluxDB, Grafana y el bridge, y espera a que estén listos:
   ```bash
   docker compose up -d --wait
   ```
4. Crea la configuración del firmware y completa WiFi, `MQTT_HOST` (la IP de tu equipo en la red local) y las credenciales MQTT de `.env`:
   ```bash
   cp firmware/include/config.example.h firmware/include/config.h
   ```
5. Conecta el ESP32 por USB, súbele el firmware y mira el log serie:
   ```bash
   cd firmware && pio run -t upload && pio device monitor
   ```

Abre <http://localhost:3000/d/esp32-climate> (usuario y contraseña: `GRAFANA_ADMIN_USER`/`GRAFANA_ADMIN_PASSWORD`). La primera lectura llega al conectar.

## Errores comunes

- **[`... is missing - copy .env.example to .env`](es/troubleshooting.md#docker-compose-up-dice--is-missing---copy-envexample-to-env).** Compose no encuentra un valor obligatorio. Si falta `.env`, ejecuta `cp .env.example .env` en la raíz del repositorio. Completa los valores vacíos y reemplaza todos los `change-me-*`.
- **[Mosquitto o el bridge se reinician en bucle](es/troubleshooting.md#mosquitto-o-el-bridge-no-arrancan-still-has-its-example-value).** Una contraseña o un token todavía empieza con `change-me`. Revisa `docker compose logs mosquitto bridge`, reemplaza los valores de ejemplo en `.env` y vuelve a ejecutar `docker compose up -d --wait`.
- **`bind: address already in use` en el puerto 3000.** Otra aplicación usa el puerto de Grafana en el host. Si el 3001 está libre, pon `GRAFANA_PORT=3001` en `.env`, ejecuta `docker compose up -d --wait` y abre <http://localhost:3001/d/esp32-climate>. Consulta [Puertos](#puertos).
- **[No aparece el puerto serie/COM o falla `pio run -t upload`](es/troubleshooting.md#el-esp32-no-aparece-como-puerto-serie--pio-run--t-upload-falla).** Si el cable solo sirve para cargar o falta el controlador USB, el sistema puede no detectar la placa. Usa un cable de datos, instala el controlador del chip USB de la placa y revisa `pio device list`. Si el puerto está ocupado, cierra el monitor serie antes de reintentar.
- **[`[wifi] failed, retry in ... ms`](es/troubleshooting.md#wifi-no-conecta-wifi-failed-retry-in--ms).** Este ESP32 no puede conectarse a una red que solo ofrece 5 GHz. Configura `WIFI_SSID` y `WIFI_PASSWORD` en `firmware/include/config.h` para una red de 2,4 GHz y vuelve a subir el firmware.

## Arquitectura

```mermaid
flowchart LR
    subgraph Dispositivo
        DHT[DHT22] -->|GPIO4| ESP[ESP32]
    end
    subgraph "Docker Compose"
        MQ[(Mosquitto<br/>:1883)]
        BR[bridge<br/>Python]
        IN[(InfluxDB 2<br/>:8086)]
        GR[Grafana<br/>:3000]
    end
    ESP -->|"WiFi · MQTT<br/>devices/{id}/telemetry"| MQ
    MQ -->|"suscribe devices/+/telemetry"| BR
    BR -->|"measurement climate"| IN
    IN -->|Flux| GR
```

El ESP32 lee el sensor cada 60 s y publica en `devices/{device_id}/telemetry`:

```json
{"temperature": 23.40, "humidity": 45.10, "ts": 1762171200}
```

El bridge valida cada mensaje y lo escribe en InfluxDB (measurement `climate`, tag `device_id`, fields `temperature` y `humidity`). Grafana arranca con el datasource y el dashboard ya configurados.

## Hardware requerido

| Componente | Cantidad |
|---|---|
| ESP32 DevKit (ESP32-WROOM-32) | 1 |
| Sensor DHT22 (AM2302), idealmente en módulo de 3 pines | 1 |
| Resistencia 10 kΩ (solo si el DHT22 no viene en módulo) | 1 |
| Cable USB de datos y 3 cables dupont | — |

| DHT22 | ESP32 |
|---|---|
| VCC (`+`) | `3V3` |
| DATA (`out`) | `GPIO4` |
| GND (`-`) | `GND` |

Diagrama del sensor suelto, alimentación y calibración en [docs/es/hardware.md](es/hardware.md).

**Software:** Docker con Compose v2.20 o superior y [PlatformIO](https://platformio.org/install/cli) (CLI o extensión de VS Code). El firmware fija la plataforma `espressif32@6.9.0` (core Arduino-ESP32 2.0.17, ESP-IDF 4.4.7) en [platformio.ini](../firmware/platformio.ini).

## Configuración

### Servidor (`.env`)

| Variable | Descripción | Ejemplo |
|---|---|---|
| `MQTT_USER` | Usuario MQTT para el ESP32 y el bridge | `esp32` |
| `MQTT_PASSWORD` | Contraseña MQTT | — |
| `INFLUX_ADMIN_USER` | Usuario admin de la UI de InfluxDB | `admin` |
| `INFLUX_ADMIN_PASSWORD` | Contraseña admin de InfluxDB (mín. 8 caracteres) | — |
| `INFLUX_ORG` | Organización de InfluxDB | `esp32-iot-kit` |
| `INFLUX_BUCKET` | Bucket donde se guardan las lecturas | `telemetry` |
| `INFLUX_TOKEN` | Token admin, usado por el bridge y Grafana | — |
| `GRAFANA_ADMIN_USER` | Usuario admin de Grafana | `admin` |
| `GRAFANA_ADMIN_PASSWORD` | Contraseña admin de Grafana | — |
| `MOSQUITTO_PORT` | Puerto del host publicado para Mosquitto (opcional) | `1883` |
| `INFLUX_PORT` | Puerto del host publicado para InfluxDB, solo en `127.0.0.1` (opcional) | `8086` |
| `GRAFANA_PORT` | Puerto del host publicado para Grafana (opcional) | `3000` |
| `GRAFANA_BIND` | Dirección del host en la que escucha Grafana (opcional) | `127.0.0.1` |

Las variables `INFLUX_*` solo se aplican en el primer arranque (ver [troubleshooting](es/troubleshooting.md#influxdb-rechaza-el-token-después-de-editar-env)). El bridge también puede correr fuera de Docker leyendo `MQTT_HOST`, `MQTT_PORT` (por defecto `1883`) e `INFLUX_URL` del entorno. Si falta alguna variable obligatoria, el bridge termina al arrancar y las lista todas.

### Firmware (`firmware/include/config.h`)

| Constante | Descripción | Por defecto |
|---|---|---|
| `WIFI_SSID` / `WIFI_PASSWORD` | Red WiFi de **2,4 GHz** | — |
| `MQTT_HOST` | IP local del equipo con Docker | `192.168.1.100` |
| `MQTT_PORT` | Puerto de Mosquitto | `1883` |
| `MQTT_USER` / `MQTT_PASSWORD` | Mismos valores que en `.env` | — |
| `DEVICE_ID` | Identificador único; va en el topic y en el tag de InfluxDB | `esp32-01` |
| `DHT_PIN` | GPIO de datos del DHT22 | `4` |
| `READ_INTERVAL_MS` | Intervalo entre lecturas | `60000` |
| `TEMP_OFFSET_C` / `HUMIDITY_OFFSET` | Calibración que se suma a cada lectura | `0.0` |
| `NTP_SERVER` | Servidor de hora para el campo `ts` | `pool.ntp.org` |

`config.h` está en `.gitignore`. Sin él, `pio run` compila con los valores de ejemplo y muestra un aviso. Si las credenciales WiFi o MQTT conservan su valor de ejemplo, el firmware no se conecta y imprime un mensaje `[config]` cada 5 s.

## Puertos

| Servicio | Puerto | Accesible desde |
|---|---|---|
| Mosquitto | `1883` (`MOSQUITTO_PORT`) | Red local (lo usan los ESP32) |
| Grafana | `3000` (`GRAFANA_PORT`) | Solo `localhost`, salvo que cambies `GRAFANA_BIND` |
| InfluxDB | `8086` (`INFLUX_PORT`) | Solo `localhost` |

Si cambias `MOSQUITTO_PORT`, pon el mismo valor en `MQTT_PORT` del `config.h` del firmware. Si cambias `GRAFANA_PORT`, úsalo en la URL del dashboard: `http://localhost:<GRAFANA_PORT>/d/esp32-climate`.

### Abrir Grafana a la red local

Por defecto Grafana solo acepta conexiones desde el equipo que corre Docker. Para abrirlo desde otros dispositivos de tu red, define esto en `.env` y aplícalo:

```bash
GRAFANA_BIND=0.0.0.0
```

```bash
docker compose up -d --wait
```

Luego abre `http://<ip-del-equipo>:3000/d/esp32-climate`, donde `<ip-del-equipo>` es la misma IP local que usas como `MQTT_HOST`. Antes, usa una `GRAFANA_ADMIN_PASSWORD` robusta, y no expongas este puerto a internet. Para permitir solo una interfaz, usa su IP en lugar de `0.0.0.0`.

## Limitaciones

- **v0.1 no almacena lecturas sin conexión MQTT.** Si el WiFi o el broker caen, esas lecturas se pierden.
- MQTT viaja sin TLS: pensado para una red local de confianza, no para exponer el puerto 1883 a internet.
- Todos los dispositivos y el bridge comparten un único usuario MQTT, sin ACL por dispositivo.
- Solo soporta el sensor DHT22 y redes WiFi de 2,4 GHz.
- Si el ESP32 no logra sincronizar NTP, el bridge usa la hora de recepción como timestamp.

## Troubleshooting

Los problemas más comunes (puerto serie, WiFi de 5 GHz, credenciales MQTT, NTP sin sincronizar o la ausencia de datos en Grafana) están en [docs/es/troubleshooting.md](es/troubleshooting.md).

## Roadmap

Planificado, cada punto con su issue:

- Flashear el firmware desde el navegador con Web Serial ([#25](https://github.com/Joaquincuevas/esp32-iot-kit/issues/25)).
- Portal cautivo para configurar WiFi y el broker, sin recompilar ([#26](https://github.com/Joaquincuevas/esp32-iot-kit/issues/26)).
- Descubrimiento automático de dispositivos en el dashboard ([#27](https://github.com/Joaquincuevas/esp32-iot-kit/issues/27)).
- Catálogo de sensores en YAML (DHT22, BME280, DS18B20, humedad de suelo, PIR) que genera el firmware y los paneles de Grafana. El trabajo previo de drivers de DS18B20 ([#17](https://github.com/Joaquincuevas/esp32-iot-kit/issues/17)) y BME280 ([#22](https://github.com/Joaquincuevas/esp32-iot-kit/issues/22)) se portará al catálogo.

Temas grandes, abiertos a discusión de diseño:

- Descubrimiento MQTT de Home Assistant ([#45](https://github.com/Joaquincuevas/esp32-iot-kit/issues/45)).
- Alertas y detección de anomalías ([#44](https://github.com/Joaquincuevas/esp32-iot-kit/issues/44)).
- Deep sleep para funcionar con batería ([#41](https://github.com/Joaquincuevas/esp32-iot-kit/issues/41)).
- Buffer offline que guarda las lecturas mientras WiFi o MQTT no están disponibles ([#42](https://github.com/Joaquincuevas/esp32-iot-kit/issues/42)).
- Actualizaciones OTA firmadas ([#43](https://github.com/Joaquincuevas/esp32-iot-kit/issues/43)).

El plan completo está en [ROADMAP.md](../ROADMAP.md).

## Contribuir

Los issues y PR son bienvenidos. Lee [CONTRIBUTING.md](es/CONTRIBUTING.md) para preparar el entorno y ejecutar los tests.

## Colaboradores

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Joaquincuevas"><img src="https://avatars.githubusercontent.com/u/104908303?v=4&size=80" width="80px" height="80px" alt="Joaquín Cuevas"/><br /><sub><b>Joaquín Cuevas</b></sub></a><br /><a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=Joaquincuevas" title="Code">💻</a> <a href="#example-Joaquincuevas" title="Examples">💡</a> <a href="#infra-Joaquincuevas" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a> <a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=Joaquincuevas" title="Documentation">📖</a> <a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=Joaquincuevas" title="Tests">⚠️</a> <a href="#maintenance-Joaquincuevas" title="Maintenance">🚧</a> <a href="#translation-Joaquincuevas" title="Translation">🌍</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/NginxL"><img src="https://avatars.githubusercontent.com/u/8777777?v=4&size=80" width="80px" height="80px" alt="NginxL"/><br /><sub><b>NginxL</b></sub></a><br /><a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=NginxL" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/haseemajaz"><img src="https://avatars.githubusercontent.com/u/41672065?v=4&size=80" width="80px" height="80px" alt="Haseem Ajaz"/><br /><sub><b>Haseem Ajaz</b></sub></a><br /><a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=haseemajaz" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mahdi-taghi"><img src="https://avatars.githubusercontent.com/u/106886609?v=4&size=80" width="80px" height="80px" alt="Mahdi Taghi"/><br /><sub><b>Mahdi Taghi</b></sub></a><br /><a href="https://github.com/Joaquincuevas/esp32-iot-kit/commits?author=mahdi-taghi" title="Documentation">📖</a></td>
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->

## Proyectos hermanos

- [**ridgehop**](https://github.com/Joaquincuevas/ridgehop): un servidor MCP que le dice a un agente de IA si un
  enlace LoRa / Meshtastic llega sobre terreno real, y dónde poner un repetidor.
- [**clarent**](https://github.com/Joaquincuevas/clarent): métodos clásicos de decisión e ingeniería (ACH de la CIA,
  Kepner-Tregoe, TRIZ, gráficos de control) como herramientas que calculan.

## Licencia

[MIT](../LICENSE) © 2026 Joaquin
