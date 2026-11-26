#!/usr/bin/env bash
set -u

JSON="${1:?uso: scripts/chamar.sh '<json>' [url]}"
URL="${2:-http://127.0.0.1:3000/guias}"

curl -s -X POST "$URL" \
  -H "Content-Type: application/json" \
  -d "$JSON" \
  -w '\nHTTP %{http_code} em %{time_total}s\n'
