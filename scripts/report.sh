#!/usr/bin/env bash
set -euo pipefail
APP_URL=${APP_URL:-http://localhost:8080}
PROM_URL=${PROM_URL:-http://localhost:9090}
COMPOSE_FILE=${COMPOSE_FILE:-monitoring/compose.yaml}
fail=0
check() { name=$1; shift; if "$@"; then printf "PASS %s\\n" "$name"; else printf "FAIL %s\\n" "$name"; fail=1; fi; }
check app-health curl -fsS "$APP_URL/healthz"
check prometheus-up curl -fsSG --data-urlencode "query=up" "$PROM_URL/api/v1/query"
check compose-config docker compose -f "$COMPOSE_FILE" config -q
exit "$fail"
