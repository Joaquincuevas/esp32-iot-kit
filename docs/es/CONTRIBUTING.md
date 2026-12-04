# Contribuir

[Read in English](../../CONTRIBUTING.md)

Gracias por tu interés. Esta plantilla prioriza ser **clara y fácil de usar**: un cambio que la vuelva más difícil de entender necesita una muy buena razón.

## De cero a tu primer PR (~15 minutos, sin ESP32)

1. **Elige un issue** entre los [good first issues](https://github.com/Joaquincuevas/esp32-iot-kit/labels/good%20first%20issue)
   y comenta para tomarlo. Cada uno trae los archivos a tocar, los criterios de aceptación y una pista.
2. **Prepara el entorno:** [![Abrir en GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/esp32-iot-kit?quickstart=1)
   (PlatformIO, Docker y las dependencias del bridge listos, y `make test` corre al iniciar), o en local con Python 3.12,
   Docker y PlatformIO.
3. **Un solo comando para los checks:** `make test` (compila el firmware para la placa y para el simulador Wokwi,
   corre las pruebas del bridge y valida la configuración de compose). `make help` muestra el resto.
4. **Cambia, prueba y commitea** en una rama; agrega una línea en `Unreleased` del CHANGELOG.
5. **Abre el PR** con `Closes #N`. La primera revisión llega en menos de 48 horas.

La arquitectura en una página (diagrama, archivos y pruebas por componente, y el simulador) está en el
[CONTRIBUTING en inglés](../../CONTRIBUTING.md#architecture-in-one-page).

## Antes de empezar

- Para bugs, abre un issue con: placa, versión del repo, log serie (`pio device monitor`) y/o `docker compose logs bridge`. **Borra contraseñas y tokens** antes de pegar logs.
- Para funcionalidades nuevas, abre primero un issue para conversarlo; revisa el [Roadmap](../README.es.md#roadmap).

## Entorno de desarrollo

```bash
# Firmware: debe compilar sin config.h (usa config.example.h)
cd firmware && pio run

# Bridge: tests con Python 3.12
cd bridge && pip install -r requirements.txt pytest && pytest -q
# o sin Python 3.12 local:
docker run --rm -v "$PWD/bridge:/app" -w /app python:3.12 sh -c "pip install -r requirements.txt pytest && pytest -q"
# Bridge contra un Mosquitto real (requiere .env con un MQTT_PASSWORD real). Usa un broker
# desechable en el puerto 18830 para que las lecturas de prueba nunca lleguen a un stack en marcha.
docker compose -p esp32-iot-kit-test run -d --rm --name esp32-iot-kit-test-broker -p 18830:1883 mosquitto
(set -a && . ./.env && cd bridge && MQTT_HOST=localhost MQTT_PORT=18830 pytest -q test_integration.py)
docker stop esp32-iot-kit-test-broker && docker volume rm esp32-iot-kit-test_mosquitto-data && docker network rm esp32-iot-kit-test_default

# Stack completo
cp .env.example .env && docker compose config -q   # valida sin levantar nada
sh infra/mosquitto/test_entrypoint.sh
docker compose up -d
```

## Pull requests

1. Crea una rama desde `main`.
2. Mantén el PR enfocado en un solo cambio.
3. Si cambias el formato del mensaje MQTT, actualiza `parse_message` en el bridge, sus tests y el README.
4. Si cambias configuración, actualiza `config.example.h` o `.env.example` y la tabla del README.
5. Añade una entrada en la sección `Unreleased` de [CHANGELOG.md](CHANGELOG.md).
6. CI (`pio run`, `pytest`, el test de integración del bridge contra Mosquitto, `docker compose config` y el test de shell de Mosquitto) debe pasar.

## Estilo

- **Firmware:** C++ del framework Arduino, sin dependencias nuevas si unas pocas líneas bastan. Comenta el *por qué*, no el *qué*.
- **Bridge:** Python 3.12, solo librería estándar más `paho-mqtt` e `influxdb-client`. Configuración únicamente por variables de entorno.
- **Secretos:** nunca en el código ni en commits. Usa placeholders en los archivos `*.example`.
- **Commits:** en inglés y en imperativo (`Add ...`, `Fix ...`).

Al contribuir, aceptas que tu código se publique bajo la [licencia MIT](../../LICENSE).
