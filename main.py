"""
main.py
------------------------------------------------------------------
Pipeline de sanitização de dados da Olist — Mini-Projeto Avaliativo
Módulo 1 (Machine Learning e Visão Computacional).

Este arquivo apenas ORQUESTRA o fluxo. Toda a lógica de tratamento
está encapsulada em funções no módulo `funcoes.py`, mantendo o código
modular e legível.

Fluxo (Sprints):
    1. Ingestão      -> ler os dois CSVs (csv.DictReader).
    2. Produtos      -> nulos de categoria e dimensões físicas.
    3. Pedidos       -> formatação de datas + teste da regra de negócio.
    4. Relatório     -> sumário estatístico manual no terminal.

Uso:
    python main.py

Os caminhos dos arquivos podem ser ajustados nas constantes abaixo.
Por padrão, o script espera os dois CSVs na mesma pasta.
"""

from funcoes import (
    ler_csv,
    tratar_produtos,
    analisar_pedidos,
    exibir_relatorio,
)

# ------------------------------------------------------------------
# Configuração dos caminhos dos arquivos de entrada
# ------------------------------------------------------------------
ARQUIVO_PRODUTOS = "olist_products_dataset.csv"
ARQUIVO_PEDIDOS = "olist_orders_dataset.csv"


def main():
    """Executa o pipeline completo de ponta a ponta."""

    # Sprint 1: Ingestão
    print(">> Lendo arquivos de dados...")
    produtos, colunas_produtos = ler_csv(ARQUIVO_PRODUTOS)
    pedidos, colunas_pedidos = ler_csv(ARQUIVO_PEDIDOS)
    print(f"   Produtos lidos: {len(produtos)} linhas / {len(colunas_produtos)} colunas")
    print(f"   Pedidos lidos : {len(pedidos)} linhas / {len(colunas_pedidos)} colunas")

    # Sprints 2 e 3: Limpeza de strings + tratamento de nulos
    print("\n>> Tratando tabela de produtos (categorias e dimensões)...")
    produtos, contadores_produtos = tratar_produtos(produtos)

    # Sprint 4: Regras de negócio + datas 
    print(">> Analisando pedidos (datas e hipótese de cancelamento)...")
    pedidos, analise_pedidos = analisar_pedidos(pedidos)

    # Sprint 5: Relatório final 
    exibir_relatorio(
        total_produtos=len(produtos),
        cont_produtos=contadores_produtos,
        total_pedidos=len(pedidos),
        analise=analise_pedidos,
    )


# Ponto de entrada padrão: só executa main() quando rodado diretamente,
# permitindo que funcoes.py seja importado em testes sem disparar o fluxo.
if __name__ == "__main__":
    main()
