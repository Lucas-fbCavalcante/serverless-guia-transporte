import json

from fila import criar_cliente, obter_url


def publicar(sqs, url, quantidade=20):
    for i in range(1, quantidade + 1):
        pedido = {"requisicaoId": f"R-{i:03d}", "hospital": "H-Recife"}
        sqs.send_message(QueueUrl=url, MessageBody=json.dumps(pedido))
    sqs.send_message(QueueUrl=url, MessageBody=json.dumps({"hospital": "H-Recife"}))
    return quantidade + 1


def main():
    sqs = criar_cliente()
    url = obter_url(sqs)
    total = publicar(sqs, url)
    print(total, "mensagens enviadas", flush=True)


if __name__ == "__main__":
    main()
