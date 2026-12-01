#!/bin/sh

mosquitto_sub -h 127.0.0.1 -V mqttv5 -t _healthcheck -C 1 -W 3 >/dev/null 2>&1
status=$?

# A "Not authorized" CONNACK means the broker answered MQTT and disallows anonymous connections.
[ "$status" -eq 135 ] && exit 0
printf 'Expected MQTT authorization refusal, got exit %s\n' "$status" >&2
exit 1
