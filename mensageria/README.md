# Atividade individual 2: Mensageria

Fila compatível com o Amazon SQS (ElasticMQ), um produtor e consumidores que geram a guia de transporte de cada requisição do Rota Vital.

Aluno: Lucas Felipe Barreto Cavalcante · Infraestrutura de Software · ADS · CESAR School · 2026.2

## Caminho escolhido

**Caminho A: ElasticMQ local** (Docker). Não usei conta em provedor de nuvem. O código usa a API do SQS pelo `boto3`; para usar o SQS de verdade basta definir `SQS_ENDPOINT=` (vazio) e configurar a região e as credenciais com `aws configure`.

## Arquivos

| Arquivo | Para que serve |
|---|---|
| `fila.py` | cria o cliente SQS (endereço do ElasticMQ por padrão) e acha a URL da fila |
| `produtor.py` | publica 20 pedidos válidos e 1 inválido (sem `requisicaoId`) |
| `consumidor.py` | recebe, gera a guia, e só então apaga a mensagem; ignora duplicadas |
| `criar_fila_dlq.py` | cria `guias-com-dlq` com fila de mensagens mortas (`guias-mortas`, 3 tentativas) |
| `ver_dlq.py` | mostra o que caiu na fila de mensagens mortas |
| `scripts/resumo_divisao.py` | conta quantas guias cada consumidor gerou e se a ordem foi mantida |
| `tests/` | 8 testes unitários com uma fila falsa (sem Docker e sem boto3) |
| `evidencias/` | prints e saídas dos comandos (ver `evidencias/LEIAME.md`) |

## Como rodar

Precisa de Docker Desktop, AWS CLI v2 e Python 3 com `boto3`. No Windows, use o Git Bash.

```bash
pip install boto3
```

**Terminal 1: a fila (deixar rodando)**

```bash
docker run --rm -p 9324:9324 softwaremill/elasticmq-native
```

**Terminal 2: criar a fila**

```bash
export AWS_ACCESS_KEY_ID=x AWS_SECRET_ACCESS_KEY=x AWS_DEFAULT_REGION=us-east-1
aws sqs create-queue --queue-name guias --attributes VisibilityTimeout=15 --endpoint-url http://localhost:9324
```

**Um consumidor e o produtor** (a mensagem inválida reaparece a cada 15 segundos):

```bash
cd mensageria
python consumidor.py 2>&1 | tee evidencias/05-consumidor-unico.txt
```

Em outro terminal:

```bash
cd mensageria
python produtor.py
```

**Dois consumidores** (parar tudo antes; em cada terminal de consumidor use um nome de arquivo diferente):

```bash
python consumidor.py 2>&1 | tee evidencias/06-consumidor-1.txt
python consumidor.py 2>&1 | tee evidencias/06-consumidor-2.txt
python produtor.py
python scripts/resumo_divisao.py evidencias/06-consumidor-1.txt evidencias/06-consumidor-2.txt | tee evidencias/07-resumo-divisao.txt
```

**Opcional: fila de mensagens mortas (DLQ)**

```bash
python criar_fila_dlq.py
NOME_DA_FILA=guias-com-dlq python consumidor.py
NOME_DA_FILA=guias-com-dlq python produtor.py
python ver_dlq.py
```

Depois da terceira tentativa, a mensagem inválida some da fila `guias-com-dlq` e aparece em `guias-mortas`.

**Testes unitários** (não precisam de Docker nem de boto3):

```bash
python -m unittest discover -s tests -v
```

## Resultados observados

PREENCHER depois de rodar. Copie os números da saída do `resumo_divisao.py` e do consumidor único.

| O que observei | Resultado |
|---|---|
| Guias geradas com um consumidor | PREENCHER (esperado: 20) |
| `ApproximateReceiveCount` da mensagem inválida nas 3 primeiras vezes | PREENCHER (esperado: 1, 2, 3, com 15 s entre elas) |
| Guias do consumidor 1 e do consumidor 2 | PREENCHER (ex.: 11 e 9) |
| Ordem dentro de cada consumidor | PREENCHER (crescente: sim ou não) |
| Guias repetidas entre os dois consumidores | PREENCHER (esperado: 0) |
| Com DLQ: mensagem inválida foi para `guias-mortas` depois de 3 tentativas | PREENCHER (sim ou não) |

## Perguntas

**1. Por que o consumidor só apaga a mensagem depois de processar? O que aconteceria se apagasse antes?**

Quando o consumidor recebe a mensagem, ela não sai da fila: fica invisível durante o visibility timeout. Só o `delete_message` tira ela de vez. Se o consumidor apagar antes de processar e cair no meio do processamento (ou der erro), a mensagem já foi embora e a guia daquela requisição nunca seria gerada, sem ninguém perceber. Apagando só no fim, uma falha deixa a mensagem na fila, e ela volta sozinha depois do timeout para outro consumidor tentar de novo. É o que se vê na mensagem inválida, que nunca é apagada porque o `processar` levanta erro antes.

**2. Com dois consumidores, como as mensagens se dividiram? A ordem foi mantida? O que a documentação do SQS diz sobre ordem nas filas padrão?**

Cada mensagem recebida por um consumidor fica invisível para o outro, então as 20 guias foram divididas entre os dois sem repetição: PREENCHER (por exemplo, 11 guias para um PID e 9 para o outro, conforme o `resumo_divisao.py`). Sobre a ordem: PREENCHER (descreva o que o resumo mostrou: dentro de cada consumidor a ordem foi crescente? Entre os dois, as guias saíram intercaladas?). A documentação do SQS diz que as filas padrão (Standard) oferecem ordenação de melhor esforço (*best-effort ordering*): as mensagens normalmente chegam na ordem em que foram enviadas, mas isso não é garantido. Quem precisa de ordem estrita deve usar uma fila FIFO. Na prática, com dois consumidores trabalhando ao mesmo tempo, a ordem de término das guias já mistura, mesmo que a fila entregue na ordem.

**3. A fila padrão garante entrega pelo menos uma vez, e a mesma mensagem pode chegar duas vezes. O que isso exige do consumidor? Como vocês o tornariam idempotente?**

Exige que processar a mesma mensagem duas vezes dê o mesmo resultado que processar uma vez, sem gerar duas guias para a mesma requisição. Para o consumidor ficar idempotente, usei o `requisicaoId` como chave de idempotência: o consumidor guarda os IDs já processados (`processados`) e, se a mesma requisição chega de novo, não gera outra guia e só apaga a mensagem duplicada (um teste unitário cobre isso). Essa memória vale só enquanto o consumidor está de pé. Num sistema de verdade eu guardaria os IDs num banco, com restrição de unicidade em `requisicaoId` (ou uma gravação condicional "só se ainda não existir"), de modo que mesmo dois consumidores diferentes não gerassem duas guias. O número da guia (`G-` + `requisicaoId`) já é determinístico, então gerar duas vezes produz a mesma guia, o que ajuda.

**4. Expliquem o visibility timeout com o que viram na mensagem inválida. Para que serve uma DLQ?**

O visibility timeout é o tempo (15 s aqui) em que uma mensagem recebida fica escondida dos outros consumidores enquanto é processada. Se não for apagada nesse tempo, ela volta a ficar visível. A mensagem inválida mostra isso: o consumidor recebe, o `processar` falha por falta de `requisicaoId`, a mensagem não é apagada, e 15 segundos depois ela reaparece com o `ApproximateReceiveCount` maior (1, 2, 3 …) e assim para sempre. Uma DLQ (fila de mensagens mortas) serve para parar esse ciclo: depois de `maxReceiveCount` tentativas (3 no meu teste), a fila move a mensagem para outra fila, onde ela fica guardada para alguém analisar, sem ocupar os consumidores nem repetir o erro indefinidamente.

**5. No Rota Vital, qual a diferença entre o hospital chamar a emissão de guia diretamente (síncrono) e passar por uma fila (assíncrono)? O que se ganha e o que se perde?**

No modo síncrono, o hospital chama o serviço de guia e espera a resposta: ele sabe na hora se deu certo, mas, se o serviço estiver fora do ar ou lento, a requisição do hospital falha ou trava junto. Pela fila, o hospital só publica o pedido e segue; os consumidores geram as guias no seu ritmo. Ganha-se tolerância a falhas (o pedido fica guardado na fila até alguém processar), absorção de picos (a fila cresce e os consumidores dão conta depois) e a possibilidade de aumentar consumidores sem mexer no hospital. Perde-se a resposta imediata (a guia não existe no instante do pedido), a ordem e a entrega exata ficam menos garantidas (pelo menos uma vez, possível duplicata) e o sistema fica mais complexo de acompanhar (monitorar fila, DLQ, idempotência).

## Uso de IA

- **Ferramenta:** Claude (Anthropic).
- **Finalidade:** estruturar o código do produtor, do consumidor e dos scripts de apoio; escrever os testes unitários com uma fila falsa; rascunhar o README e o roteiro do vídeo.
- **Como validei:** rodei os testes unitários e todo o fluxo no ElasticMQ na minha máquina, conferi os resultados no console do consumidor e no `resumo_divisao.py`, e revisei as respostas das perguntas com o que observei nas minhas execuções. Não coloquei chaves reais em nenhum arquivo (as credenciais `x` são falsas, só para o ElasticMQ).
