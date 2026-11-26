# Evidências

Cada item tem a saída em texto (`tee`) e, quando indicado, um print da tela (Win + Shift + S) com o comando e a saída visíveis.

| Arquivo | O que mostra | Print |
|---|---|---|
| `01-versoes.png` | `docker --version`, `sam --version`, `python --version` | sim |
| `02-sam-build.png` | `sam build` terminando com sucesso | sim |
| `03-invoke-1.txt` | primeira `sam local invoke`, com `Init Duration`, `Duration` e o tempo total | sim |
| `04-invoke-2.txt` | segunda `sam local invoke` | sim |
| `05-api-sem-warm.txt` | três chamadas por HTTP, contador sempre 1 | sim |
| `06-api-warm-lazy.txt` | três chamadas com `--warm-containers LAZY`, contador crescendo | sim |
| `07-timeout-3s.txt` | erro de tempo limite com `Timeout` 3 | sim |
| `08-timeout-10s.txt` | sucesso com `Timeout` 10 | sim |
| `09-testes-unitarios.txt` | `python -m unittest discover -s tests -v` com 21 testes OK | sim |
| `10-custo.txt` | saída de `python scripts/custo.py` | não |

Para os dois últimos arquivos de texto:

```bash
python -m unittest discover -s tests -v 2>&1 | tee evidencias/09-testes-unitarios.txt
python scripts/custo.py | tee evidencias/10-custo.txt
```
