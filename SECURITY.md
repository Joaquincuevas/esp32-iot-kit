# Security policy

## Supported versions

Security fixes target the `main` branch and the [latest release](https://github.com/Joaquincuevas/esp32-iot-kit/releases/latest). Older releases are not supported; upgrade before reporting an issue that only affects an older release.

## Report a vulnerability privately

Go to the repository's [Security tab](https://github.com/Joaquincuevas/esp32-iot-kit/security) and choose **Report a vulnerability** if the button is available. If private reporting is unavailable, email the maintainer at [jjcuevas@miuandes.cl](mailto:jjcuevas@miuandes.cl). Do not report suspected vulnerabilities in public issues, pull requests, or discussions.

Include the affected version or commit, component, expected impact, and enough detail to reproduce the issue in a test setup. Redact passwords, tokens, and sensitive telemetry from logs or configuration. Do not send your `.env` or `firmware/include/config.h`.

The maintainer aims to acknowledge reports within seven calendar days. If you have not heard back after that, please follow up privately. The fix timeline depends on severity and complexity. Please coordinate public disclosure with the maintainer so users have a chance to apply a fix or mitigation before details are published.

## Scope and deployment assumptions

Report vulnerabilities in the ESP32 firmware, the MQTT-to-InfluxDB bridge, and the provided Docker Compose stack, including Mosquitto and the InfluxDB and Grafana provisioning.

The stack is intended for a trusted local network. Mosquitto requires authentication, but MQTT is not encrypted, and the devices and bridge share one MQTT user without per-device access controls. Keep Mosquitto and Grafana off the public internet, and replace all example credentials before deployment. These documented limitations are not vulnerabilities on their own. Please report authentication bypasses, unexpected exposure, or other ways the supplied setup fails to meet its documented behavior.
