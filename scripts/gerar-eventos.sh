#!/usr/bin/env bash
set -euo pipefail

mkdir -p events

sam local generate-event apigateway aws-proxy --method POST --path guias \
  --body '{"requisicaoId":"R-001","hospital":"H-Recife","bolsas":["O-NEG-0142"]}' \
  > events/pedido.json

sam local generate-event apigateway aws-proxy --method POST --path guias \
  --body '{"hospital":"H-Recife"}' \
  > events/sem-id.json

sam local generate-event apigateway aws-proxy --method POST --path guias \
  --body '{"requisicaoId":"R-003","demorar":true}' \
  > events/demorar.json

echo "Eventos gerados em events/"
