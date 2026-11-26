from decimal import Decimal

PRECO_POR_MILHAO_DE_REQUISICOES = Decimal("0.20")
PRECO_POR_GB_SEGUNDO = Decimal("0.0000166667")

EXECUCOES = Decimal(1_000_000)
MEMORIA_GB = Decimal(128) / Decimal(1024)
DURACAO_S = Decimal("0.1")

custo_requisicoes = EXECUCOES / Decimal(1_000_000) * PRECO_POR_MILHAO_DE_REQUISICOES
gb_segundos = EXECUCOES * MEMORIA_GB * DURACAO_S
custo_duracao = gb_segundos * PRECO_POR_GB_SEGUNDO
total = custo_requisicoes + custo_duracao

print(f"Requisições: {EXECUCOES / Decimal(1_000_000)} milhão x US$ {PRECO_POR_MILHAO_DE_REQUISICOES} = US$ {custo_requisicoes:.4f}")
print(f"Duração: {MEMORIA_GB} GB x {DURACAO_S} s x {EXECUCOES:,} = {gb_segundos:,.0f} GB-s")
print(f"Duração: {gb_segundos:,.0f} GB-s x US$ {PRECO_POR_GB_SEGUNDO} = US$ {custo_duracao:.4f}")
print(f"Total sem faixa gratuita: US$ {total:.4f}")
