#!/bin/sh
# Checks a running `make demo`: asks Grafana, as the dashboard does, for demo-01's last day. Needs curl and python3.
set -eu
cd "$(dirname "$0")/.."
value() { sed -n "s/^$1=//p" .env; }
url="http://localhost:$(value GRAFANA_PORT)"
login="$(value GRAFANA_ADMIN_USER):$(value GRAFANA_ADMIN_PASSWORD)"

curl -fsS -u "$login" -o /dev/null "$url/api/dashboards/uid/esp32-climate"

body=$(python3 - "$(value INFLUX_BUCKET)" <<'PY'
import json, sys
bucket = sys.argv[1]
flux = (f'from(bucket: "{bucket}") |> range(start: -25h) |> filter(fn: (r) => r._measurement == "climate"'
        ' and r._field == "temperature" and r.device_id == "demo-01") |> group() |> count()')
print(json.dumps({"from": "now-25h", "to": "now", "queries": [{"refId": "A", "datasource": {"uid": "influxdb"}, "query": flux}]}))
PY
)
i=0
while [ "$i" -lt 30 ]; do
  n=$(curl -fsS -u "$login" -H 'Content-Type: application/json' -d "$body" "$url/api/ds/query" |
    python3 -c 'import json, sys
frames = json.load(sys.stdin)["results"]["A"].get("frames", [])
print(int(sum(c for f in frames for c in f["data"]["values"][-1])) if frames else 0)')
  if [ "$n" -gt 288 ]; then
    echo "demo-01 has $n readings in the last day: 288 of history plus new ones"
    exit 0
  fi
  i=$((i + 1))
  sleep 2
done
echo "demo-01 has only $n readings after a minute" >&2
exit 1
