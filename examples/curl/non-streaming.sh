#!/bin/sh
curl http://127.0.0.1:8000/v1/chat/completions \
  -H 'Authorization: Bearer cuttlefish' \
  -H 'Content-Type: application/json' \
  -d '{"model":"cuttlefish/eliza","messages":[{"role":"user","content":"My tests are nervous."}]}'
