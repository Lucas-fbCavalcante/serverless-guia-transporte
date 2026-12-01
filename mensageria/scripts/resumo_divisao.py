import re
import sys

PADRAO = re.compile(r"(\d+) guia G-(R-\d+)")


def ler(caminho):
    ids = []
    pid = None
    with open(caminho, encoding="utf-8", errors="replace") as arquivo:
        for linha in arquivo:
            achado = PADRAO.search(linha)
            if achado:
                pid = achado.group(1)
                ids.append(achado.group(2))
    return pid, ids


def crescente(ids):
    numeros = [int(i.split("-")[1]) for i in ids]
    return numeros == sorted(numeros)


def resumir(arquivos):
    por_consumidor = {}
    for caminho in arquivos:
        pid, ids = ler(caminho)
        por_consumidor[caminho] = (pid, ids)
    todos = [i for _, ids in por_consumidor.values() for i in ids]
    linhas = []
    for caminho, (pid, ids) in por_consumidor.items():
        linhas.append(f"{caminho}: PID {pid}, {len(ids)} guias, "
                      f"ordem crescente dentro do consumidor: {'sim' if crescente(ids) else 'nao'}")
        linhas.append("  " + ", ".join(ids))
    linhas.append(f"total de guias: {len(todos)}; distintas: {len(set(todos))}; "
                  f"repetidas: {len(todos) - len(set(todos))}")
    return "\n".join(linhas)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("uso: python scripts/resumo_divisao.py evidencias/consumidor-1.txt evidencias/consumidor-2.txt")
        sys.exit(1)
    print(resumir(sys.argv[1:]))
