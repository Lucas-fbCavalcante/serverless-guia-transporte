import base64
import json
import os
import time
import uuid
from datetime import datetime, timezone

contador = 0
AMBIENTE_ID = str(uuid.uuid4())
SEGUNDOS_DE_ESPERA = float(os.environ.get("SEGUNDOS_DE_ESPERA", "5"))


def resposta(status, corpo):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(corpo, ensure_ascii=False),
    }


def ler_pedido(event):
    corpo = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        corpo = base64.b64decode(corpo).decode("utf-8")
    pedido = json.loads(corpo)
    if not isinstance(pedido, dict):
        raise ValueError("o corpo deve ser um objeto JSON")
    return pedido


def lambda_handler(event, context):
    global contador
    contador += 1

    try:
        pedido = ler_pedido(event)
    except ValueError:
        return resposta(400, {"erro": "corpo inválido: envie um objeto JSON"})

    requisicao_id = pedido.get("requisicaoId")
    if not isinstance(requisicao_id, str) or not requisicao_id.strip():
        return resposta(400, {"erro": "requisicaoId obrigatório"})

    bolsas = pedido.get("bolsas", [])
    if not isinstance(bolsas, list) or not all(isinstance(b, str) for b in bolsas):
        return resposta(400, {"erro": "bolsas deve ser uma lista de códigos"})

    if pedido.get("demorar"):
        time.sleep(SEGUNDOS_DE_ESPERA)

    guia = {
        "guia": "G-" + requisicao_id,
        "requisicaoId": requisicao_id,
        "hospital": pedido.get("hospital"),
        "bolsas": bolsas,
        "totalBolsas": len(bolsas),
        "geradaEm": datetime.now(timezone.utc).isoformat(),
        "invocacaoNesteAmbiente": contador,
        "ambienteId": AMBIENTE_ID,
    }
    return resposta(201, guia)
