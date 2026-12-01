import json

from fila import criar_cliente

FILA_PRINCIPAL = "guias-com-dlq"
FILA_MORTAS = "guias-mortas"
TENTATIVAS = 3


def main():
    sqs = criar_cliente()
    url_mortas = sqs.create_queue(QueueName=FILA_MORTAS)["QueueUrl"]
    arn_mortas = sqs.get_queue_attributes(
        QueueUrl=url_mortas, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    politica = json.dumps({"deadLetterTargetArn": arn_mortas, "maxReceiveCount": TENTATIVAS})
    url_principal = sqs.create_queue(
        QueueName=FILA_PRINCIPAL,
        Attributes={"VisibilityTimeout": "15", "RedrivePolicy": politica})["QueueUrl"]
    print("fila principal:", url_principal)
    print("fila de mensagens mortas:", url_mortas)
    print("maxReceiveCount:", TENTATIVAS)


if __name__ == "__main__":
    main()
