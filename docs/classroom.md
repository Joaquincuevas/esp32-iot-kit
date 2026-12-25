# 90-minute IoT classroom lab

[Leer en español](es/classroom.md)

## Who this is for

Teachers running a 90-minute lab on MQTT, a time-series database and Grafana without ESP32 boards. Each student runs the full stack locally with a simulated device (`demo-01`).

## What each student needs

- `git`
- Docker with Compose v2.20 or later (Docker Engine on Linux, Docker Desktop on macOS or Windows)
- `make` (on Ubuntu/Debian: `sudo apt install make`; on macOS: included with Command Line Tools via `xcode-select --install`; on Windows, see [Windows](#windows))
- **3.5 GB** of free disk space (measured on Linux amd64: 2.65 GB for images, 213 MB build cache, 238 MB container volumes)
- **1 GB** of free RAM for the containers (measured peak: 902 MiB across five containers — Grafana 592 MiB, InfluxDB 228 MiB, bridge 60 MiB, demo 13 MiB, Mosquitto 9 MiB; 2 GB recommended with Docker Desktop)

## Prepare the day before (teacher)

Pulling the images downloads **~685 MB** per machine on amd64 (~640 MB on arm64): Grafana 518 MB, InfluxDB 113 MB, Python 3.12 + packages 46 MB, Mosquitto 8 MB. A room of 20–30 laptops downloading at once will saturate the network and stall the start of class.

Have students (or your lab machine image) run this the day before:

```bash
git clone https://github.com/joaquincuevas/esp32-iot-kit.git
cd esp32-iot-kit
sh scripts/new_env.sh
docker compose --profile demo pull
docker compose --profile demo build
```

`scripts/new_env.sh` creates `.env` with random passwords; `docker compose` needs `.env` present even to pull images.

---

## Lesson plan (90 minutes)

### 0:00 — Start the stack and open the dashboard (15 min)

If you did not clone yesterday, clone first:

```bash
git clone https://github.com/joaquincuevas/esp32-iot-kit.git && cd esp32-iot-kit
```

Start Mosquitto, InfluxDB, Grafana, the Python bridge and the simulated device:

```bash
make demo
```

Expected output (shortened):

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

Read your generated Grafana login from `.env`:

```bash
grep '^GRAFANA_ADMIN_' .env
```

Expected output:

```text
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=<random-48-hex-chars>
```

Open <http://localhost:3000/d/esp32-climate> and sign in. Both charts already show 24 hours of temperature and humidity for `demo-01`.

**Question:** You just started the containers seconds ago. Where did 24 hours of data come from?

<details>
<summary>Answer (teacher)</summary>

On startup, [bridge/demo.py](../bridge/demo.py) publishes 288 backdated readings (one every 5 minutes for the last 24 hours) with past `ts` Unix timestamps, then sends one new reading every 10 seconds.

</details>

---

### 0:15 — Follow one reading through the system (20 min)

Trace one reading from MQTT to the bridge log, InfluxDB and Grafana. Never put passwords on the command line: the commands below reuse the variables already inside each container.

1. Wait for one reading on the MQTT topic:

```bash
docker compose exec mosquitto sh -c 'mosquitto_sub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t "devices/+/telemetry" -v -C 1'
```

Expected output (your numbers and timestamp will differ):

```text
devices/demo-01/telemetry {"temperature": 21.75, "humidity": 50.19, "rssi": -57, "uptime_s": 90420, "ts": 1798233360}
```

2. Find the same reading in the bridge log:

```bash
docker compose logs --tail 5 bridge
```

Expected output:

```text
bridge-1  | 2026-12-25 21:15:50,757 INFO bridge: demo-01 temperature=21.50 humidity=51.08 rssi=-60 uptime_s=90410 ts=1798233350
bridge-1  | 2026-12-25 21:16:00,758 INFO bridge: demo-01 temperature=21.75 humidity=50.19 rssi=-57 uptime_s=90420 ts=1798233360
```

3. Find the same reading in InfluxDB:

```bash
make readings
```

Expected output (shortened, `rssi` and `uptime_s` have tables of their own):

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

4. In Grafana, refresh the dashboard and hover the rightmost point on **Temperature** and **Humidity** to see the same values plotted.

**Question:** Compare the MQTT message with the InfluxDB table. What did the bridge change?

<details>
<summary>Answer (teacher)</summary>

The bridge extracted `demo-01` from the topic `devices/demo-01/telemetry` into the `device_id` tag, split the single JSON object into one field per value (`temperature`, `humidity`, `rssi` and `uptime_s`) under measurement `climate`, and turned the Unix epoch `ts` into an ISO-8601 UTC timestamp (`_time`).

</details>

---

### 0:35 — Send your own reading and find it on the dashboard (15 min)

Publish one reading as a new device (`student-01`):

```bash
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 24.5, \"humidity\": 55.0}"'
```

Check the bridge log and InfluxDB (wait ~1 second for the bridge batch flush):

```bash
docker compose logs --tail 3 bridge
make readings
```

Expected output (shortened):

```text
bridge-1  | 2026-12-25 21:16:18,447 INFO bridge: student-01 temperature=24.50 humidity=55.00 ts=1798233378
```

```text
              humidity              student-01  2026-12-25T21:16:18.000000000Z                            55
           temperature              student-01  2026-12-25T21:16:18.000000000Z                          24.5
```

Reload Grafana (<http://localhost:3000/d/esp32-climate>). With the default **All** devices and **Last 24 hours**, `student-01` appears in the legend, but one reading does not draw a line. Select `student-01` in **Device** **and** switch the time range to **Last 15 minutes** to see your reading as a dot on both charts.

Send three more readings with different values a few seconds apart so a line appears:

```bash
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 25.1, \"humidity\": 53.0}"'
sleep 3
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 26.0, \"humidity\": 50.5}"'
sleep 3
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 25.4, \"humidity\": 52.0}"'
```

Click **Refresh** in Grafana to see the line for `student-01`. Switch **Device** back to **All** and the time range back to **Last 24 hours** before the next steps.

**Question:** You did not send a `ts` field, yet both the bridge log and InfluxDB show a timestamp. Where did it come from, and why does the bridge allow omitting it?

<details>
<summary>Answer (teacher)</summary>

In [bridge/bridge.py](../bridge/bridge.py), `parse_message` falls back to `int(time.time())` (the server receive time) when `ts` is missing. Real ESP32 boards omit `ts` until NTP syncs (or on networks that block UDP port 123), so data keeps flowing instead of being dropped.

</details>

---

### 0:50 — Send a broken reading: where does it stop? (15 min)

Send two invalid messages — one outside the DHT22 temperature range (`-40` to `80` °C) and one that is not JSON — then check the bridge log:

```bash
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "{\"temperature\": 999, \"humidity\": 50}"'
docker compose exec mosquitto sh -c 'mosquitto_pub -u "$MQTT_USER" -P "$MQTT_PASSWORD" -t devices/student-01/telemetry -m "not-json"'
docker compose logs --tail 5 bridge
```

Expected output (shortened):

```text
bridge-1  | 2026-12-25 21:16:26,628 WARNING bridge: Dropped message on devices/student-01/telemetry: temperature=999 outside [-40.0, 80.0]
bridge-1  | 2026-12-25 21:16:26,730 WARNING bridge: Dropped message on devices/student-01/telemetry: invalid JSON: Expecting value: line 1 column 1 (char 0)
```

Run `make readings` to confirm `999` was never written to InfluxDB.

**Question:** Which component rejected these messages — Mosquitto, the bridge or InfluxDB — and why did `mosquitto_pub` return without an error?

<details>
<summary>Answer (teacher)</summary>

The **bridge** rejected them (`parse_message` in [bridge/bridge.py](../bridge/bridge.py) checks JSON syntax and DHT22 datasheet limits: `-40` to `80` °C and `0` to `100` % RH). Mosquitto treats payloads as opaque bytes and only checks credentials and topic syntax, so `mosquitto_pub` succeeds as soon as the broker accepts the message.

</details>

---

### 1:05 — Change the dashboard: add the daily maximum (15 min)

First run the Flux query against InfluxDB to see the numbers you expect:

```bash
docker compose exec influxdb sh -c 'influx query --org "$DOCKER_INFLUXDB_INIT_ORG" --token "$DOCKER_INFLUXDB_INIT_ADMIN_TOKEN" "from(bucket: \"$DOCKER_INFLUXDB_INIT_BUCKET\") |> range(start: -24h) |> filter(fn: (r) => r._measurement == \"climate\" and r._field == \"temperature\") |> aggregateWindow(every: 1d, fn: max, createEmpty: false) |> keep(columns: [\"_time\", \"device_id\", \"_value\"])"'
```

Expected output (shortened):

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

Now add the panel in Grafana (<http://localhost:3000/d/esp32-climate>, tested on Grafana 13.4.0):

1. Click **Edit** (top right).
2. Click the blue **+** (**Add**) button in the toolbar on the right, then click **Panel** (the **+** next to **Device** only adds dashboard controls such as Variable, Filter, Annotation and Link).
3. In the right **Panel** sidebar, click **Edit visualization**.
4. Confirm **InfluxDB** is selected as the data source for query `A`, paste this Flux query into the editor, and click **Refresh** (the circular arrow next to `1m`):

```flux
from(bucket: v.defaultBucket)
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._measurement == "climate" and r._field == "temperature")
  |> filter(fn: (r) => contains(value: r.device_id, set: ${device:json}))
  |> aggregateWindow(every: 1d, fn: max, createEmpty: false)
```

5. In the right sidebar, open the **All visualizations** tab, search for **Stat** and click **Stat**.
6. Under **Panel options**, set **Title** to `Daily max temperature`. Click **Search options** (magnifying glass) or scroll to **Standard options**, then set **Unit** to **Celsius (°C)**.
7. Click **Back** (top right) and scroll down to see the new panel. With **Device** set to **All** and **Last 24 hours**, the panel shows one value per device (`temperature demo-01` and `temperature student-01`) — each device's maximum for the latest UTC day, with a sparkline for `demo-01` across the two UTC days in the 24-hour window. Select `demo-01` in **Device** if you want only `demo-01`.
8. Click **Save** (top right): because [infra/grafana/dashboards/climate.json](../infra/grafana/dashboards/climate.json) is provisioned read-only, Grafana opens the **Save dashboard** drawer with **Save JSON to file** and **Copy JSON to clipboard**. To keep the panel inside Grafana without editing `climate.json`, click **Cancel**, then click the arrow next to **Save** → **Save as copy** → **Save**. Clicking **Exit edit** without saving a copy discards the new panel.

![ESP32 Climate dashboard showing Temperature, Humidity and the Daily max temperature Stat panel for demo-01 and student-01](img/classroom-dashboard.png)

**Question:** Why did the `influx query` output return two rows for `demo-01` over a 24-hour range?

<details>
<summary>Answer (teacher)</summary>

`aggregateWindow(every: 1d, ...)` aligns windows to UTC midnight (`00:00:00Z`). Any rolling 24-hour range that does not start at UTC midnight crosses midnight and spans two UTC calendar days, producing one maximum per day.

</details>

---

### 1:20 — Discussion (10 min)

1. **What is lost if the network goes down?**

<details>
<summary>Answer (teacher)</summary>

- If WiFi or Mosquitto goes down between an ESP32 and the broker, every reading during the outage is lost: the firmware has no offline buffer (see [Limitations](../README.md#limitations)).
- If InfluxDB goes down briefly while Mosquitto and the bridge stay up, the bridge batches and retries writes with backoff (`WriteOptions` in [bridge/bridge.py](../bridge/bridge.py)), so short database outages lose nothing unless the bridge restarts or retries exhaust.

</details>

2. **What does MQTT without TLS expose?**

<details>
<summary>Answer (teacher)</summary>

Anyone who can sniff traffic on port 1883 sees `MQTT_USER`, `MQTT_PASSWORD` and every sensor reading in plain text. Because all devices share one MQTT user with no per-device ACL, anyone with those credentials can also publish fake readings for any `device_id` (and add or remove Home Assistant entities if `HA_DISCOVERY=1`). Keep port 1883 on a trusted local network.

</details>

---

## Windows

The commands on this page were run on Linux, not on macOS or Windows.

On Windows use WSL 2: open an Ubuntu shell in Windows Terminal, with Docker Desktop's WSL 2 integration on, and install `make` and `git` there (`sudo apt install make git`). The commands are meant to be pasted in that shell. Do not paste them in PowerShell, which treats the quotes inside them differently. Try the whole class once on one of the student machines before the day.

## With boards

To swap the simulated device for a real ESP32 and DHT22:

1. Stop `demo-01` while leaving the rest of the stack running:
   ```bash
   make demo-stop
   ```
2. Wire the DHT22 to the ESP32 (`3V3`, `GPIO4`, `GND`) following [docs/hardware.md](hardware.md).
3. Configure `firmware/include/config.h` with your 2.4 GHz WiFi, your machine's local IP (`MQTT_HOST`) and the MQTT credentials from `.env`, then flash with PlatformIO following the [Quick start](../README.md#quick-start).
4. If USB upload, WiFi or MQTT fails, see [docs/troubleshooting.md](troubleshooting.md).

## Clean up

Stop all containers and delete all volumes:

```bash
docker compose --profile demo down -v
```

**Warning:** `-v` permanently deletes **every** reading stored in InfluxDB, all Grafana users and dashboard edits, and Mosquitto's data. Your `.env` file stays on disk (delete it manually if you want fresh random passwords on the next `make demo`).
