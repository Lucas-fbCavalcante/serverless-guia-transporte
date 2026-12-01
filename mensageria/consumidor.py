import json
import os

from fila import criar_cliente, obter_url


def processar(pedido):
    if "requisicaoId" not in pedido:
        raise ValueError("mensagem sem requisicaoId")
    print(os.getpid(), "guia G-" + pedido["requisicaoId"], pedido.get("hospital"), flush=True)


def tratar_mensagem(sqs, url, mensagem, processados):
    pedido = json.loads(mensagem["Body"])
    requisicao = pedido.get("requisicaoId")
    if requisicao is not None and requisicao in processados:
        print(os.getpid(), "duplicada, ja processada:", requisicao, flush=True)
    else:
        processar(pedido)
        if requisicao is not None:
            processados.add(requisicao)
    sqs.delete_message(QueueUrl=url, ReceiptHandle=mensagem["ReceiptHandle"])


def consumir_uma_vez(sqs, url, processados, espera=10):
    resposta = sqs.receive_message(
        QueueUrl=url, MaxNumberOfMessages=10, WaitTimeSeconds=espera,
        MessageSystemAttributeNames=["ApproximateReceiveCount"])
    mensagens = resposta.get("Messages", [])
    for mensagem in mensagens:
        try:
            tratar_mensagem(sqs, url, mensagem, processados)
        except Exception as erro:
            print("falhou; volta para a fila:", erro, mensagem.get("Attributes"), flush=True)
    return len(mensagens)


def main():
    sqs = criar_cliente()
    url = obter_url(sqs)
    processados = set()
    print(os.getpid(), "consumidor esperando mensagens em", url, flush=True)
    try:
        while True:
            consumir_uma_vez(sqs, url, processados)
    except KeyboardInterrupt:
        print(os.getpid(), "consumidor encerrado", flush=True)


if __name__ == "__main__":
    main()
