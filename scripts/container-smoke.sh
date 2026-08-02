#!/bin/sh
set -eu

image_name=${1:-mocktopus:test}
container_runtime=${CONTAINER_RUNTIME:-docker}
smoke_name=mocktopus-smoke-$$
smoke_port=${MOCKTOPUS_SMOKE_PORT:-18080}

cleanup() {
  "$container_runtime" rm -f "$smoke_name" >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

"$container_runtime" run --rm -d \
  --name "$smoke_name" \
  -p "127.0.0.1:${smoke_port}:8000" \
  "$image_name" >/dev/null

attempt=0
until curl -fsS "http://127.0.0.1:${smoke_port}/ready" >/dev/null; do
  attempt=$((attempt + 1))
  if [ "$attempt" -ge 50 ]; then
    "$container_runtime" logs "$smoke_name"
    exit 1
  fi
  sleep 0.1
done

curl -fsS "http://127.0.0.1:${smoke_port}/v1/models" \
  | grep -q 'mocktopus/eliza'

curl -fsS "http://127.0.0.1:${smoke_port}/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"model":"mocktopus/echo","messages":[{"role":"user","content":"container smoke"}]}' \
  | grep -q 'container smoke'

curl -fsS -N "http://127.0.0.1:${smoke_port}/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"model":"mocktopus/echo","stream":true,"messages":[{"role":"user","content":"stream smoke"}]}' \
  | grep -q 'data: \[DONE\]'

status=$(curl -sS -o /dev/null -w '%{http_code}' \
  "http://127.0.0.1:${smoke_port}/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"model":"mocktopus/error-429","messages":[{"role":"user","content":"fail"}]}')
test "$status" = 429
