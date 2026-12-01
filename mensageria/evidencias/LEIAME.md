# Evidências

| Arquivo | O que mostra | Como gerar |
|---|---|---|
| `01-docker-elasticmq.png` | ElasticMQ rodando no Docker (terminal 1) | print do terminal |
| `02-criar-fila.png` | `aws sqs create-queue` devolvendo a QueueUrl | print do terminal |
| `03-testes-unitarios.txt` | 8 testes OK | `python -m unittest discover -s tests -v 2>&1 \| tee evidencias/03-testes-unitarios.txt` |
| `04-produtor.png` | produtor publicando "21 mensagens enviadas" | print do terminal |
| `05-consumidor-unico.txt` | 20 guias e a mensagem inválida voltando a cada 15 s com contador crescente | `tee` no consumidor |
| `06-consumidor-1.txt`, `06-consumidor-2.txt` | dois consumidores com PIDs diferentes dividindo as guias | `tee` em cada consumidor |
| `07-resumo-divisao.txt` | contagem por consumidor e ordem | `python scripts/resumo_divisao.py ... \| tee` |
| `08-dlq.txt` | (opcional) mensagem inválida indo para a fila de mensagens mortas | `python ver_dlq.py \| tee evidencias/08-dlq.txt` |

Prints: Win + Shift + S, com o comando e a saída visíveis.
