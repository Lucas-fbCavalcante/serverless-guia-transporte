from criar_fila_dlq import FILA_MORTAS
from fila import criar_cliente, obter_url


def main():
    sqs = criar_cliente()
    url = obter_url(sqs, FILA_MORTAS)
    resposta = sqs.receive_message(QueueUrl=url, MaxNumberOfMessages=10, WaitTimeSeconds=5)
    mensagens = resposta.get("Messages", [])
    print(len(mensagens), "mensagem(ns) na fila de mensagens mortas")
    for mensagem in mensagens:
        print(mensagem["Body"])


if __name__ == "__main__":
    main()
