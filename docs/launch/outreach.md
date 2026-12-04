# Outreach: 10 projects and people to collaborate with

Real proposals only, one at a time, through each project's own channel.

| # | Who | Proposal |
|---|---|---|
| 1 | Home Assistant community (forum, Share your Projects) | Feedback on the MQTT discovery design (#45) before building it |
| 2 | Wokwi (Uri Shaked / wokwi team) | Feature the kit as an example project for "ESP32 + MQTT in CI"; ask about simulator best practices |
| 3 | PlatformIO community (forum) | Showcase as a template with native unit tests + a Wokwi CI job, once #29/#30 land |
| 4 | InfluxData community (Community Slack / forum) | A short "InfluxDB 2 + ESP32 secure starter" write-up with the kit |
| 5 | Grafana community dashboards | Publish the provisioned dashboard on grafana.com/dashboards and link back |
| 6 | Random Nerd Tutorials (ESP32 tutorials site) | Suggest a "secure by default" follow-up to their MQTT/InfluxDB tutorials, using the kit |
| 7 | Adafruit (DHT library maintainers) / Adafruit Learn | Offer the kit as a complete example using their DHT/Unified Sensor libraries |
| 8 | MeshChile / Chilean IoT and maker groups | Monitoring of nodes or rooms with the kit; ask for real deployments for the gallery (#38) |
| 9 | Universidad de los Andes (Ingeniería, IoT courses) | Use it as a lab template; good first issues as student exercises |
| 10 | Eclipse Mosquitto community | Feedback on the entrypoint that refuses `change-me` credentials; could become a documented pattern |

## Drafts

**1. Home Assistant forum**
> I maintain an open-source ESP32 climate template (MQTT + InfluxDB + Grafana). I'm adding HA MQTT discovery so the
> same device appears in HA automatically (issue #45). Before building it, would you expect discovery on or off by
> default, and are there discovery pitfalls I should design around (retained configs, payload size, device naming)?

**2. Wokwi**
> Hi! esp32-iot-kit now has a Wokwi simulator build (DHT22 → WiFi → MQTT to test.mosquitto.org) and a wokwi-ci job.
> If you collect example projects, it might be a nice "ESP32 + MQTT + CI" one. Any advice for making the CI
> scenario more robust against the public broker?

**3. PlatformIO forum**
> Sharing a template that builds two envs (board + Wokwi), runs host-side Unity tests and a simulator job in CI. Happy
> to hear how you'd structure it better; the repo is MIT.

**4. InfluxData**
> Would a short community post on a secure ESP32 → MQTT → InfluxDB 2 starter (auth, no anonymous broker, refusing
> placeholder credentials) be welcome? I'd write it around this MIT template.

**5. Grafana dashboards**
> Submit the dashboard JSON from `infra/grafana/dashboards/` on grafana.com (no message needed), with a link to the
> repo in the description.

**6. Random Nerd Tutorials**
> Your ESP32 MQTT/InfluxDB tutorials taught me a lot. I built an MIT template that adds the parts beginners often
> skip (broker auth, refusing default credentials, reconnect backoff, a validated bridge). Would a link or a
> guest "next step" article be useful to your readers?

**7. Adafruit**
> esp32-iot-kit uses your DHT sensor and Unified Sensor libraries in a complete MQTT → Grafana stack. If you collect
> community projects, I'd be glad to have it listed; happy to adapt it to Adafruit Feather ESP32 boards too.

**8. MeshChile (Spanish)**
> Hola: hice una plantilla open source para monitorear con ESP32 + MQTT + Grafana, segura por defecto. Si alguien
> monitorea nodos, salas de equipos o invernaderos, me encantaría sumarlo a la galería del proyecto (#38).

**9. UAndes (Spanish)**
> Propongo usar esp32-iot-kit como plantilla de laboratorio: el stack completo levanta con un comando, compila sin
> hardware y cada "good first issue" sirve como ejercicio con criterios de aceptación.

**10. Mosquitto**
> Our entrypoint creates users from .env and refuses to start while a password is still a `change-me` placeholder.
> Would that pattern be worth documenting for the official Docker image? Happy to contribute a docs PR.
