# Laboratorio IoT de 90 minutos

[Read in English](../classroom.md)

## Para quién es

Docentes que dictan un laboratorio de 90 minutos sobre MQTT, una base de datos de series de tiempo y Grafana sin placas ESP32. Cada estudiante corre todo el stack en su equipo con un dispositivo simulado (`demo-01`).

## Qué necesita cada estudiante

- `git`
- Docker con Compose v2.20 o superior (Docker Engine en Linux, Docker Desktop en macOS o Windows)
- `make` (en Ubuntu/Debian: `sudo apt install make`; en macOS: viene con las Command Line Tools mediante `xcode-select --install`; en Windows, ver [Windows](#windows))
- **3,5 GB** de espacio libre en disco (medido en Linux amd64: 2,65 GB en imágenes, 213 MB de caché de build, 238 MB en volúmenes)
- **1 GB** de RAM libre para los contenedores (pico medido: 902 MiB entre los cinco contenedores — Grafana 592 MiB, InfluxDB 228 MiB, bridge 60 MiB, demo 13 MiB, Mosquitto 9 MiB; se recomiendan 2 GB con Docker Desktop)

## Preparar el día antes (docente)

Descargar las imágenes consume **~685 MB** por equipo en amd64 (~640 MB en arm64): Grafana 518 MB, InfluxDB 113 MB, Python 3.12 + paquetes 46 MB, Mosquitto 8 MB. Si 20 o 30 notebooks descargan al mismo tiempo, la red de la sala se satura y frena el inicio de la clase.

Pide a los estudiantes (o incluye en la imagen del laboratorio) ejecutar esto el día anterior:

```bash
git clone https://github.com/joaquincuevas/esp32-iot-kit.git
cd esp32-iot-kit
sh scripts/new_env.sh
docker compose --profile demo pull
docker compose --profile demo build
```

`scripts/new_env.sh` crea `.env` con contraseñas aleatorias; `docker compose` necesita `.env` incluso para descargar imágenes.

---

## Plan de la clase (90 minutos)

### 0:00 — Levantar el stack y abrir el dashboard (15 min)

Si no clonaste ayer, clona primero:

```bash
git clone https://github.com/joaquincuevas/esp32-iot-kit.git && cd esp32-iot-kit
```

Levanta Mosquitto, InfluxDB, Grafana, el bridge en Python y el dispositivo simulado:

```bash
make demo
```

Salida esperada (resumida):

```text
Created .env with random passwords
...
 Container esp32-iot-kit-mosquitto-1 Healthy
 Container esp32-iot-kit-influxdb-1 Healthy
 Container esp32-iot-kit-bridge-1 Healthy
 Container esp32-iot-kit-demo-1 Healthy
 Container esp32-iot-kit-grafana-1 Healthy
Open http://localhost:3000/d/esp32-climate (user and password: GRAFANA_ADMIN_* in .env)
```

Lee las credenciales de Grafana generadas en `.env`:

```bash
grep '^GRAFANA_ADMIN_' .env
```

Salida esperada:

```text
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=<48-caracteres-hex-aleatorios>
```

Abre <http://localhost:3000/d/esp32-climate> e inicia sesión. Ambos gráficos ya muestran 24 horas de temperatura y humedad de `demo-01`.

**Pregunta:** Acabas de levantar los contenedores hace segundos. ¿De dónde salieron 24 horas de datos?

<details>
<summary>Respuesta (docente)</summary>

Al arrancar, [bridge/demo.py](../../bridge/demo.py) publica 288 lecturas con fecha pasada (una cada 5 minutos para las últimas 24 horas) usando timestamps Unix `ts`, y luego envía una lectura nueva cada 10 segundos.

</details>

---

### 0:15 — Seguir una lectura por todo el sistema (20 min)

Sigue una lectura desde MQTT hasta el log del bridge, InfluxDB y Grafana. Nunca escribas contraseñas en la línea de comandos: los comandos de abajo reutilizan las variables que ya existen dentro de cada contenedor.

1. Espera una lectura en el tópico MQTT:

```bash
docker compose exec mosquitto sh -c 'mosquitto_sub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t "devices/+/telemetry" -v -C 1'
```

Salida esperada (tus números y timestamp cambiarán):

```text
devices/demo-01/telemetry {"temperature": 21.75, "humidity": 50.19, "rssi": -57, "uptime_s": 90420, "ts": 1798233360}
```

2. Encuentra la misma lectura en el log del bridge:

```bash
docker compose logs --tail 5 bridge
```

Salida esperada:

```text
bridge-1  | 2026-12-25 21:15:50,757 INFO bridge: demo-01 temperature=21.50 humidity=51.08 rssi=-60 uptime_s=90410 ts=1798233350
bridge-1  | 2026-12-25 21:16:00,758 INFO bridge: demo-01 temperature=21.75 humidity=50.19 rssi=-57 uptime_s=90420 ts=1798233360
```

3. Encuentra la misma lectura en InfluxDB:

```bash
make readings
```

Salida esperada (resumida, `rssi` y `uptime_s` tienen tablas propias):

```text
Table: keys: [_field, device_id]
         _field:string        device_id:string                      _time:time                  _value:float
----------------------  ----------------------  ------------------------------  ----------------------------
              humidity                 demo-01  2026-12-25T21:16:00.000000000Z                         50.19
Table: keys: [_field, device_id]
         _field:string        device_id:string                      _time:time                  _value:float
----------------------  ----------------------  ------------------------------  ----------------------------
           temperature                 demo-01  2026-12-25T21:16:00.000000000Z                         21.75
```

4. En Grafana, refresca el dashboard y pasa el cursor sobre el último punto de **Temperature** y **Humidity** para ver los mismos valores graficados.

**Pregunta:** Compara el mensaje MQTT con la tabla de InfluxDB. ¿Qué transformó el bridge?

<details>
<summary>Respuesta (docente)</summary>

El bridge extrajo `demo-01` del tópico `devices/demo-01/telemetry` como tag `device_id`, separó el objeto JSON en un campo por valor (`temperature`, `humidity`, `rssi` y `uptime_s`) dentro del measurement `climate`, y convirtió el epoch Unix `ts` en una marca de tiempo UTC ISO-8601 (`_time`).

</details>

---

### 0:35 — Enviar tu propia lectura y encontrarla en el dashboard (15 min)

Publica una lectura como un dispositivo nuevo (`student-01`):

```bash
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 24.5, \"humidity\": 55.0}"'
```

Revisa el log del bridge e InfluxDB (espera ~1 segundo para que el bridge vacíe el lote):

```bash
docker compose logs --tail 3 bridge
make readings
```

Salida esperada (resumida):

```text
bridge-1  | 2026-12-25 21:16:18,447 INFO bridge: student-01 temperature=24.50 humidity=55.00 ts=1798233378
```

```text
              humidity              student-01  2026-12-25T21:16:18.000000000Z                            55
           temperature              student-01  2026-12-25T21:16:18.000000000Z                          24.5
```

Recarga Grafana (<http://localhost:3000/d/esp32-climate>). Con los valores por defecto (**All** en **Device** y **Last 24 hours**), `student-01` aparece en la leyenda, pero una sola lectura no dibuja una línea. Elige `student-01` en **Device** **y** cambia el rango de tiempo a **Last 15 minutes** para ver tu lectura como un punto en ambos gráficos.

Envía tres lecturas más con valores distintos separadas por unos segundos para que aparezca una línea:

```bash
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 25.1, \"humidity\": 53.0}"'
sleep 3
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 26.0, \"humidity\": 50.5}"'
sleep 3
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 25.4, \"humidity\": 52.0}"'
```

Haz clic en **Refresh** en Grafana para ver la línea de `student-01`. Vuelve a poner **Device** en **All** y el rango de tiempo en **Last 24 hours** antes de seguir.

**Pregunta:** No enviaste el campo `ts`, pero tanto el log del bridge como InfluxDB muestran una marca de tiempo. ¿De dónde salió y por qué el bridge permite omitirlo?

<details>
<summary>Respuesta (docente)</summary>

En [bridge/bridge.py](../../bridge/bridge.py), `parse_message` usa `int(time.time())` (la hora de recepción del servidor) cuando falta `ts`. Las placas ESP32 reales omiten `ts` mientras sincronizan NTP (o en redes que bloquean el puerto UDP 123), así los datos siguen llegando en vez de perderse.

</details>

---

### 0:50 — Enviar una lectura rota: ¿dónde se detiene? (15 min)

Envía dos mensajes inválidos — uno fuera del rango del DHT22 (`-40` a `80` °C) y otro que no es JSON — y revisa el log del bridge:

```bash
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 999, \"humidity\": 50}"'
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "not-json"'
docker compose logs --tail 5 bridge
```

Salida esperada (resumida):

```text
bridge-1  | 2026-12-25 21:16:26,628 WARNING bridge: Dropped message on devices/student-01/telemetry: temperature=999 outside [-40.0, 80.0]
bridge-1  | 2026-12-25 21:16:26,730 WARNING bridge: Dropped message on devices/student-01/telemetry: invalid JSON: Expecting value: line 1 column 1 (char 0)
```

Ejecuta `make readings` para confirmar que `999` nunca se guardó en InfluxDB.

**Pregunta:** ¿Qué componente rechazó estos mensajes — Mosquitto, el bridge o InfluxDB — y por qué `mosquitto_pub` terminó sin error?

<details>
<summary>Respuesta (docente)</summary>

Los rechazó el **bridge** (`parse_message` en [bridge/bridge.py](../../bridge/bridge.py) valida el JSON y los límites de hoja de datos del DHT22: `-40` a `80` °C y `0` a `100` % HR). Mosquitto trata los payloads como bytes opacos y solo revisa credenciales y sintaxis del tópico, así que `mosquitto_pub` termina bien apenas el broker acepta el mensaje.

</details>

---

### 1:05 — Cambiar el dashboard: agregar el máximo diario (15 min)

Primero ejecuta la consulta Flux en InfluxDB para ver los números esperados:

```bash
docker compose exec influxdb sh -c 'influx query --org "$DOCKER_INFLUXDB_INIT_ORG" --token "$DOCKER_INFLUXDB_INIT_ADMIN_TOKEN" "from(bucket: \"$DOCKER_INFLUXDB_INIT_BUCKET\") |> range(start: -24h) |> filter(fn: (r) => r._measurement == \"climate\" and r._field == \"temperature\") |> aggregateWindow(every: 1d, fn: max, createEmpty: false) |> keep(columns: [\"_time\", \"device_id\", \"_value\"])"'
```

Salida esperada (resumida):

```text
Table: keys: [device_id]
      device_id:string                      _time:time                  _value:float
----------------------  ------------------------------  ----------------------------
               demo-01  2026-12-25T00:00:00.000000000Z                         21.83
               demo-01  2026-12-25T21:16:39.200870610Z                         26.16
Table: keys: [device_id]
      device_id:string                      _time:time                  _value:float
----------------------  ------------------------------  ----------------------------
            student-01  2026-12-25T21:16:39.200870610Z                          24.5
```

Ahora agrega el panel en Grafana (<http://localhost:3000/d/esp32-climate>, probado en Grafana 13.4.0):

1. Haz clic en **Edit** (arriba a la derecha).
2. Haz clic en el botón azul **+** (**Add**) en la barra vertical de la derecha y elige **Panel** (el **+** junto a **Device** solo agrega controles del dashboard como Variable, Filter, Annotation y Link).
3. En la barra lateral derecha **Panel**, haz clic en **Edit visualization**.
4. Confirma que **InfluxDB** está seleccionado como fuente de datos para la consulta `A`, pega esta consulta Flux en el editor y haz clic en **Refresh** (la flecha circular junto a `1m`):

```flux
from(bucket: v.defaultBucket)
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "climate" and r._field == "temperature")
  |> filter(fn: (r) => contains(value: r.device_id, set: ${device:json}))
  |> aggregateWindow(every: 1d, fn: max, createEmpty: false)
```

5. En la barra lateral derecha, abre la pestaña **All visualizations**, busca **Stat** y haz clic en **Stat**.
6. En **Panel options**, pon **Title** en `Daily max temperature`. Haz clic en **Search options** (la lupa) o baja hasta **Standard options**, y cambia **Unit** a **Celsius (°C)**.
7. Haz clic en **Back** (arriba a la derecha) y baja para ver el panel nuevo. Con **Device** en **All** y **Last 24 hours**, el panel muestra un valor por dispositivo (`temperature demo-01` y `temperature student-01`): el máximo del último día UTC para cada uno, con una línea de tendencia para `demo-01` entre los dos días UTC dentro de la ventana de 24 horas. Elige `demo-01` en **Device** si quieres ver solo `demo-01`.
8. Haz clic en **Save** (arriba a la derecha): como [infra/grafana/dashboards/climate.json](../../infra/grafana/dashboards/climate.json) está provisionado en modo solo lectura, Grafana abre el panel **Save dashboard** con **Save JSON to file** y **Copy JSON to clipboard**. Para conservar el panel dentro de Grafana sin editar `climate.json`, haz clic en **Cancel**, luego en la flecha junto a **Save** → **Save as copy** → **Save**. Hacer clic en **Exit edit** sin guardar una copia descarta el panel nuevo.

![Dashboard ESP32 Climate con los gráficos Temperature y Humidity y el panel Stat Daily max temperature para demo-01 y student-01](../img/classroom-dashboard.png)

**Pregunta:** ¿Por qué la salida de `influx query` devolvió dos filas para `demo-01` en un rango de 24 horas?

<details>
<summary>Respuesta (docente)</summary>

`aggregateWindow(every: 1d, ...)` alinea las ventanas a la medianoche UTC (`00:00:00Z`). Cualquier ventana móvil de 24 horas que no empiece a medianoche UTC cruza la medianoche y abarca dos días calendario UTC, produciendo un máximo por día.

</details>

---

### 1:20 — Discusión (10 min)

1. **¿Qué se pierde si se cae la red?**

<details>
<summary>Respuesta (docente)</summary>

- Si cae el WiFi o Mosquitto entre un ESP32 y el broker, todas las lecturas tomadas durante el corte se pierden: el firmware no tiene buffer offline (ver [Limitaciones](../README.es.md#limitaciones)).
- Si InfluxDB cae brevemente mientras Mosquitto y el bridge siguen arriba, el bridge agrupa y reintenta las escrituras con backoff (`WriteOptions` en [bridge/bridge.py](../../bridge/bridge.py)), así que un corte corto de la base no pierde datos salvo que el bridge se reinicie o se agoten los reintentos.

</details>

2. **¿Qué expone MQTT sin TLS?**

<details>
<summary>Respuesta (docente)</summary>

Cualquiera que capture tráfico en el puerto 1883 ve `MQTT_USER`, `MQTT_PASSWORD` y cada lectura en texto plano. Como todos los dispositivos comparten un único usuario MQTT sin ACL por dispositivo, quien obtenga esas credenciales también puede publicar lecturas falsas para cualquier `device_id` (y crear o borrar entidades en Home Assistant si `HA_DISCOVERY=1`). Mantén el puerto 1883 en una red local de confianza.

</details>

---

## Windows

Los comandos de esta página se ejecutaron en Linux, no en macOS ni en Windows.

En Windows usa WSL 2: abre una consola Ubuntu en Windows Terminal, con la integración WSL 2 de Docker Desktop activada, e instala ahí `make` y `git` (`sudo apt install make git`). Los comandos están pensados para pegarse en esa consola. No los pegues en PowerShell, que trata de otra forma las comillas que llevan dentro. Prueba la clase completa una vez en uno de los equipos de los alumnos antes del día.

## Con placas

Para cambiar el dispositivo simulado por un ESP32 y un DHT22 reales:

1. Detén `demo-01` dejando el resto del stack corriendo:
   ```bash
   make demo-stop
   ```
2. Conecta el DHT22 al ESP32 (`3V3`, `GPIO4`, `GND`) siguiendo [docs/es/hardware.md](hardware.md).
3. Configura `firmware/include/config.h` con tu WiFi de 2,4 GHz, la IP local de tu equipo (`MQTT_HOST`) y las credenciales MQTT de `.env`, y sube el firmware con PlatformIO siguiendo el [Inicio rápido](../README.es.md#inicio-rápido).
4. Si falla la carga por USB, el WiFi o MQTT, revisa [docs/es/troubleshooting.md](troubleshooting.md).

## Limpieza

Detén todos los contenedores y elimina todos los volúmenes:

```bash
docker compose --profile demo down -v
```

**Aviso:** `-v` borra de forma permanente **todas** las lecturas guardadas en InfluxDB, todos los usuarios y cambios de paneles en Grafana, y los datos de Mosquitto. Tu archivo `.env` sigue en disco (bórralo manualmente si quieres contraseñas aleatorias nuevas en el próximo `make demo`).
