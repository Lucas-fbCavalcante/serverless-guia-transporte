import os

ENDPOINT_LOCAL = "http://localhost:9324"


def criar_cliente():
    import boto3

    endpoint = os.environ.get("SQS_ENDPOINT", ENDPOINT_LOCAL)
    regiao = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
    if endpoint:
        return boto3.client(
            "sqs", endpoint_url=endpoint, region_name=regiao,
            aws_access_key_id="x", aws_secret_access_key="x")
    return boto3.client("sqs", region_name=regiao)


def nome_da_fila():
    return os.environ.get("NOME_DA_FILA", "guias")


def obter_url(sqs, nome=None):
    return sqs.get_queue_url(QueueName=nome or nome_da_fila())["QueueUrl"]
