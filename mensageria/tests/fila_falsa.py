class RelogioFalso:
    def __init__(self):
        self.agora = 0.0

    def avancar(self, segundos):
        self.agora += segundos


class FilaFalsa:
    def __init__(self, relogio, visibility_timeout=15):
        self.relogio = relogio
        self.visibility_timeout = visibility_timeout
        self.mensagens = []
        self.proximo = 1

    def send_message(self, QueueUrl, MessageBody):
        numero = self.proximo
        self.proximo += 1
        self.mensagens.append({
            "MessageId": f"m{numero}", "Body": MessageBody,
            "ReceiptHandle": f"h{numero}", "visivel_em": 0.0, "recebimentos": 0})

    def receive_message(self, QueueUrl, MaxNumberOfMessages=1, **opcoes):
        entregues = []
        for mensagem in self.mensagens:
            if len(entregues) == MaxNumberOfMessages:
                break
            if mensagem["visivel_em"] <= self.relogio.agora:
                mensagem["recebimentos"] += 1
                mensagem["visivel_em"] = self.relogio.agora + self.visibility_timeout
                entregues.append({
                    "MessageId": mensagem["MessageId"], "Body": mensagem["Body"],
                    "ReceiptHandle": mensagem["ReceiptHandle"],
                    "Attributes": {"ApproximateReceiveCount": str(mensagem["recebimentos"])}})
        return {"Messages": entregues} if entregues else {}

    def delete_message(self, QueueUrl, ReceiptHandle):
        self.mensagens = [m for m in self.mensagens if m["ReceiptHandle"] != ReceiptHandle]

    def quantidade(self):
        return len(self.mensagens)
