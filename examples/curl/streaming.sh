#!/bin/sh
curl -N http://127.0.0.1:8000/v1/chat/completions \
  -H 'Authorization: Bearer mocktopus' \
  -H 'Content-Type: application/json' \
  -d '{"model":"mocktopus/echo","stream":true,"messages":[{"role":"user","content":"Release the chunks."}]}'
