# Hemobit · Função serverless da guia de transporte

Atividade individual 1 · Serverless · Infraestrutura de Software · ADS · CESAR School · 2026.2

**Aluno:** Lucas Felipe Barreto Cavalcante

Uma função HTTP (AWS Lambda, rodando no meu computador com o AWS SAM CLI) que recebe uma requisição do Hemobit e devolve a **guia de transporte**. No enunciado o sistema aparece como "Rota Vital"; o nome atual da aplicação do grupo é Hemobit ([repositório do projeto](https://github.com/brenocrruz/projeto-hemobit)).

## Caminho escolhido

**Caminho A: AWS SAM CLI local**, sem conta na AWS e sem publicar na nuvem.

| Item | Versão usada |
|---|---|
| Sistema | Windows + Git Bash (terminal do VS Code) |
| Docker Desktop | Docker version 29.9.3, build 5457199 |
| AWS SAM CLI | SAM CLI, version 1.174.1 |
| Python da função | 3.12 (runtime `python3.12` do Lambda, dentro do container). |

## O que a função faz

`POST /guias` com um JSON:

```json
{"requisicaoId": "R-001", "hospital": "H-Recife", "bolsas": ["O-NEG-0142"]}
```

Resposta `201`:

```json
{
  "guia": "G-R-001",
  "requisicaoId": "R-001",
  "hospital": "H-Recife",
  "bolsas": ["O-NEG-0142"],
  "totalBolsas": 1,
  "geradaEm": "2026-11-26T14:00:00+00:00",
  "invocacaoNesteAmbiente": 1,
  "ambienteId": "cf29a0ce-4edd-4f67-be9d-78a7235f98cf"
}
```

| Situação | Resposta |
|---|---|
| `requisicaoId` ausente, vazio ou que não seja texto | `400` `{"erro": "requisicaoId obrigatório"}` |
| Corpo ausente, JSON malformado ou que não seja um objeto | `400` |
| `bolsas` que não seja uma lista de textos | `400` |
| `"demorar": true` | dorme 5 s antes de responder (serve para testar o limite de tempo) |

Além do que o enunciado pede, acrescentei `ambienteId`: um identificador gerado uma única vez, quando o ambiente de execução inicia. Se ele muda entre duas chamadas, houve um ambiente novo; se continua igual, o ambiente foi reaproveitado. Fica mais fácil de ver do que só o contador.

## Estrutura

```
template.yaml                  recurso da função, rota POST /guias, Timeout 3 s e 128 MB
guia_transporte/app.py         o handler
events/                        eventos no formato que o API Gateway entrega ao Lambda
tests/test_app.py              21 testes unitários (unittest, sem dependências)
scripts/chamar.sh              curl com código HTTP e tempo de resposta
scripts/gerar-eventos.sh       gera os eventos com o sam local generate-event
scripts/custo.py               conta da pergunta 4
evidencias/                    prints e saídas dos comandos
.github/workflows/testes.yml   roda os testes a cada push
```

No `sam init` o diretório da função se chama `hello_world`; renomeei para `guia_transporte` e ajustei o `CodeUri` do `template.yaml`.

## Como rodar

Pré-requisitos: Docker Desktop aberto, SAM CLI e Python para os testes unitários. No Windows, usar Git Bash ou WSL.

Como o Python 3.12 não está instalado na minha máquina, uso `sam build --use-container`, que faz o build dentro de um container Docker com Python 3.12. Quem tem o 3.12 pode usar `sam build`. No Git Bash do Windows, o `sam` é um `.cmd`; criei a função `sam() { cmd //c sam "$@"; }` no `~/.bashrc` para chamá-lo.

```bash
git clone <URL deste repositório>
cd serverless-guia-transporte
```

### 1. Testes unitários (não precisam de Docker nem de SAM)

```bash
python -m unittest discover -s tests -v
python scripts/custo.py
```

### 2. Invocar a função com um evento (Passo 3)

```bash
./scripts/gerar-eventos.sh
sam build --use-container
{ time sam local invoke -e events/pedido.json; } 2>&1 | tee evidencias/03-invoke-1.txt
{ time sam local invoke -e events/pedido.json; } 2>&1 | tee evidencias/04-invoke-2.txt
```

O `gerar-eventos.sh` roda o `sam local generate-event` do enunciado. Os arquivos em `events/` já estão versionados, então esse passo só refaz os mesmos eventos.

### 3. Acionar por HTTP (Passo 4)

Terminal 1:

```bash
sam local start-api
```

Terminal 2, três vezes:

```bash
for i in 1 2 3; do ./scripts/chamar.sh '{"requisicaoId":"R-002","hospital":"H-Caruaru"}'; done | tee evidencias/05-api-sem-warm.txt
```

Parar o servidor (`Ctrl+C`) e subir de novo mantendo os containers:

```bash
sam local start-api --warm-containers LAZY
```

```bash
for i in 1 2 3; do ./scripts/chamar.sh '{"requisicaoId":"R-002","hospital":"H-Caruaru"}'; done | tee evidencias/06-api-warm-lazy.txt
```

### 4. Limite de tempo (Passo 5)

Com o `Timeout: 3` do template, com o `start-api` rodando:

```bash
./scripts/chamar.sh '{"requisicaoId":"R-003","demorar":true}' | tee evidencias/07-timeout-3s.txt
```

Depois, editar o `Timeout` em `Globals` do `template.yaml` para `10`, reconstruir e subir de novo:

```bash
sam build --use-container
sam local start-api
```

```bash
./scripts/chamar.sh '{"requisicaoId":"R-003","demorar":true}' | tee evidencias/08-timeout-10s.txt
```

Também dá para ver o erro direto na invocação por evento: `sam local invoke -e events/demorar.json`.

## O que medi

| Experimento | Resultado |
|---|---|
| `sam local invoke`, 1ª vez | total 36,2 s (a imagem do runtime foi montada nesta vez); Duration 162,79 ms; Init Duration 0,06 ms |
| `sam local invoke`, 2ª vez | total 15,9 s; Duration 225,29 ms; Init Duration 0,21 ms; contador voltou a 1 e o `ambienteId` mudou |
| `start-api` sem `--warm-containers`, 3 chamadas | `invocacaoNesteAmbiente`: 1, 1, 1 (um `ambienteId` diferente em cada chamada; 7,7 s, 4,4 s e 4,3 s) |
| `start-api --warm-containers LAZY`, 3 chamadas | `invocacaoNesteAmbiente`: 1, 2, 3 (mesmo `ambienteId`; 6,9 s, 3,1 s e 3,1 s) |
| `demorar: true` com Timeout 3 | HTTP 502 `{"message":"Internal server error"}`; no servidor, `Function 'GuiaTransporteFunction' timed out after 3 seconds`, com Duration de 3000 ms |
| `demorar: true` com Timeout 10 | HTTP 201 com a guia, em 11,9 s no total (5 s de espera da função mais o tempo de subir o container) |

## Respostas

**1. Por que a primeira invocação demorou mais que a segunda? O que acontece na fase de Init?**

Num ambiente novo, antes de a função rodar o Lambda precisa preparar tudo: criar o ambiente isolado (aqui, um container Docker), baixar o código, iniciar o runtime do Python e executar o código que fica fora do `lambda_handler` (os `import`s, o `contador = 0`, a geração do `AMBIENTE_ID`). Isso é a fase de **Init**, e o tempo dela aparece como `Init Duration` no log. Só depois vem a fase de **Invoke**, que executa o `lambda_handler`. Esse conjunto é o *cold start*.

Na primeira vez no meu computador também entrou o custo de o Docker baixar a imagem do runtime e subir o primeiro container. Medi 36,2 s na primeira invocação e 15,9 s na segunda; na primeira, o SAM avisou `Local image was not found` e montou a imagem. O `Init Duration` que o emulador mostra ficou em 0,06 ms e 0,21 ms, valores que não representam um cold start de verdade: o tempo de preparar o ambiente aqui aparece no tempo total, e não nesse campo. Na nuvem o Init apareceria nos logs do CloudWatch. Um detalhe que observei: o `sam local invoke` cria um container novo a cada comando, então a segunda execução também fez Init. Ela foi mais rápida porque a imagem já estava no cache do Docker, e não porque o ambiente foi reaproveitado. O reaproveitamento de verdade (*warm start*) só aparece com o `start-api --warm-containers`, no experimento seguinte. Na nuvem, o reaproveitamento é o que faz a segunda chamada pular o Init.

**2. O que o campo `invocacaoNesteAmbiente` mostrou com e sem `--warm-containers`? O que isso diz sobre guardar estado numa variável global?**

Sem `--warm-containers`, o SAM sobe um container novo para cada requisição, então o contador voltou a 1 em todas as chamadas (1, 1, 1, cada uma com um `ambienteId` diferente). Com `--warm-containers LAZY`, o container criado na primeira chamada foi mantido e as três chamadas seguintes o reaproveitaram: o contador subiu 1, 2, 3 e o `ambienteId` ficou o mesmo.

Isso mostra que a variável global **só sobrevive se o ambiente for reaproveitado**, e a plataforma não garante isso: o ambiente pode ser descartado a qualquer momento, e chamadas simultâneas caem em ambientes diferentes, cada um com o seu contador. Por isso a variável global serve para *cache* (conexão com banco, configuração carregada uma vez), nunca para estado do negócio. O que precisa persistir, como o número de guias emitidas, vai para fora da função: banco de dados, DynamoDB, S3 ou cache externo.

**3. O que aconteceu com `demorar = true`? Qual é o tempo máximo de uma execução no Lambda e o que fazer com um trabalho mais longo?**

A função dorme 5 s, mas o `Timeout` do template é 3 s. Passados os 3 s o Lambda interrompeu a execução e devolveu erro: o servidor registrou `Function 'GuiaTransporteFunction' timed out after 3 seconds`, com Duration de 3000 ms, e o cliente recebeu **HTTP 502** (`Internal server error`). A guia não foi devolvida. Com `Timeout` em 10 a função terminou os seus 5 s de espera e respondeu `201` (11,9 s no total, contando a criação do container).

O tempo máximo de uma execução no Lambda é de **15 minutos (900 s)**, e o `Timeout` é configurável de 1 s até esse limite. Para um trabalho mais longo, a saída é quebrar o trabalho em partes menores, encadeadas por fila (SQS) ou orquestradas pelo Step Functions, ou então levar o trabalho para um serviço sem esse limite, como containers (ECS/Fargate) ou AWS Batch. Quando a função é chamada por HTTP, vale responder logo (`202 Accepted`) e processar em segundo plano, porque o API Gateway também limita o tempo de espera da resposta (29 s por padrão).

**4. Quanto custa um milhão de execuções com 128 MB e 100 ms?** (preços de us-east-1 da aula)

- Requisições: 1 milhão × US$ 0,20 por milhão = **US$ 0,20**
- Memória em GB: 128 MB ÷ 1024 = 0,125 GB
- GB-s por execução: 0,125 GB × 0,1 s = 0,0125 GB-s
- GB-s em 1 milhão de execuções: 0,0125 × 1.000.000 = 12.500 GB-s
- Duração: 12.500 GB-s × US$ 0,0000166667 = **US$ 0,2083**
- **Total: US$ 0,20 + US$ 0,2083 = US$ 0,4083**, ou seja, cerca de **US$ 0,41 por milhão de execuções**.

A conta é reproduzida por `python scripts/custo.py`. Ela não considera a faixa gratuita: com 1 milhão de requisições e 400 mil GB-s por mês sem custo, esse volume sairia de graça (12.500 GB-s está muito abaixo dos 400 mil).

**5. Em que parte do Hemobit uma função assim faria sentido, e em qual não faria?**

*Faz sentido* onde o trabalho é curto, sem estado e acionado por evento, com uso irregular, pagando só quando roda: gerar a guia de transporte quando um pedido é atendido (é este exemplo), reagir a um evento de temperatura fora da faixa mandando um alerta, rodar a verificação diária de bolsas perto do vencimento e gerar relatórios ou PDFs sob demanda.

*Não faz sentido* no atendimento da requisição em si: reservar só bolsas compatíveis, por FEFO, tudo ou nada, exige transação e consistência forte num banco relacional. Funções simultâneas abrem muitas conexões e esgotam o pool do banco, e o *cold start* de uma aplicação Spring Boot é caro. Também não é bom para a telemetria contínua com carga alta e constante: uma instância sempre ligada tende a sair mais barata e mais previsível, e não há ociosidade para o serverless aproveitar. Por isso, no planejamento do grupo, o núcleo do sistema continua em um serviço tradicional e as funções entram nas bordas.

## Decisões de projeto

- **Validação de entrada.** O enunciado só valida `requisicaoId`. Também devolvo `400`, em vez de estourar `500`, para JSON malformado, corpo que não é objeto, `bolsas` inválidas e corpo em base64 inválido.
- **Corpo em base64.** O API Gateway pode entregar o corpo codificado (`isBase64Encoded`), então a função decodifica quando necessário.
- **Handler fino, fácil de testar.** A leitura do corpo e a montagem da resposta ficam em funções pequenas, e o tempo de espera do `demorar` vem de uma variável de ambiente (`SEGUNDOS_DE_ESPERA`, padrão 5) para os testes não esperarem de verdade.
- **Testes sem dependências.** Os 21 testes usam só a biblioteca padrão e também rodam na esteira do GitHub Actions.
- **Memória de 128 MB** no template, o mesmo valor da conta de custo da pergunta 4.

## Evidências

Em `evidencias/`: versões das ferramentas, `sam build`, as duas invocações com os tempos, as chamadas HTTP com e sem `--warm-containers`, o erro de tempo limite com `Timeout` 3 e a execução com `Timeout` 10, os testes unitários e a conta de custo. A lista dos arquivos está em [evidencias/LEIAME.md](evidencias/LEIAME.md).

Vídeo (até 3 minutos, gravação de tela): <<PREENCHER: [link do vídeo](https://youtu.be/NIHCBTZ9aoo)>>

## Uso de IA

- **Ferramenta:** Claude (Anthropic).
- **Finalidade:** apoio para estruturar o projeto, escrever o handler com as validações extras, os testes unitários, os scripts auxiliares e o primeiro rascunho deste README.
- **Como validei:** rodei os 21 testes unitários e eles passaram; executei na minha máquina todos os comandos do SAM descritos acima e as saídas em `evidencias/` são as que obtive; conferi a conta de custo com `scripts/custo.py`; li o código do handler e consigo explicá-lo.

## Referências

- Ciclo de vida do ambiente de execução: https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html
- Cotas do Lambda: https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html
- Preços do Lambda: https://aws.amazon.com/lambda/pricing
- AWS SAM CLI: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html
