"""
funcoes.py
------------------------------------------------------------------
Módulo de funções do pipeline de sanitização de dados da Olist.

Regra do projeto: usar APENAS bibliotecas nativas do Python.
Nenhuma dependência externa (sem pandas, sem numpy).

Bibliotecas utilizadas:
    - csv      -> leitura estruturada dos arquivos (csv.DictReader)
    - re       -> limpeza de strings via Expressões Regulares
    - datetime -> conversão/formatação de datas

Cada função tem parâmetros e retornos bem definidos para permitir
que o main.py apenas orquestre o fluxo, mantendo o código modular.
"""

import csv
import re
from datetime import datetime

# 1. INGESTÃO (leitura nativa de CSV)
def ler_csv(caminho):
    """
    Lê um arquivo CSV usando csv.DictReader (leitura nativa, sem pandas).

    Parâmetros:
        caminho (str): caminho do arquivo .csv a ser lido.

    Retorna:
        tuple (registros, colunas):
            registros (list[dict]): cada linha vira um dicionário
                                    {nome_coluna: valor}.
            colunas   (list[str]) : lista com os nomes das colunas.

    O gerenciador de contexto `with open(...)` garante o fechamento
    correto do arquivo mesmo em caso de erro.
    """
    with open(caminho, mode="r", encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        colunas = leitor.fieldnames
        # Materializamos as linhas em memória (lista de dicionários)
        registros = [linha for linha in leitor]
    return registros, colunas


# 2. LIMPEZA DE STRINGS (métodos de string + Regex)
def limpar_categoria(valor):
    """
    Padroniza o nome de uma categoria de produto.

    Etapas:
        1. Trata valor None como string vazia.
        2. .strip()  -> remove espaços em branco no início/fim.
        3. .lower()  -> converte estritamente para minúsculas.
        4. Regex     -> remove caracteres especiais/pontuação indevida,
                        preservando letras (inclusive acentuadas), números,
                        espaços e underscore.
        5. Regex     -> normaliza espaços internos, trocando por underscore
                        (padrão de nomenclatura das categorias da Olist,
                        ex.: "moveis decoracao" -> "moveis_decoracao").

    Parâmetros:
        valor (str | None): nome bruto da categoria.

    Retorna:
        str: categoria padronizada (pode ser "" se o valor era vazio).
    """
    if valor is None:
        return ""

    texto = valor.strip().lower()

    # [^\w\s] casa qualquer caractere que NÃO seja "de palavra" (letra/dígito/_)
    # nem espaço em branco. re.UNICODE mantém letras acentuadas intactas.
    texto = re.sub(r"[^\w\s]", "", texto, flags=re.UNICODE)

    # Colapsa um ou mais espaços em um único underscore e remove sobras nas pontas.
    texto = re.sub(r"\s+", "_", texto).strip("_")

    return texto


# 3. ESTATÍSTICA MANUAL (mediana calculada)
def mediana(valores):
    """
    Calcula a mediana de uma lista numérica sem usar bibliotecas de
    estatística, usa apenas ordenação e indexação.

    Parâmetros:
        valores (list[float | int]): valores numéricos válidos.

    Retorna:
        float: mediana. Retorna 0.0 se a lista estiver vazia.
    """
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    n = len(ordenados)
    meio = n // 2
    if n % 2 == 1:
        return float(ordenados[meio])
    # Número par de elementos -> média dos dois centrais.
    return (ordenados[meio - 1] + ordenados[meio]) / 2


def _para_numero(valor):
    """
    Converte uma string para número (int quando possível, senão float).
    Retorna None se a conversão falhar ou o valor estiver vazio.
    Função auxiliar interna (prefixo _).
    """
    valor = (valor or "").strip()
    if valor == "":
        return None
    try:
        return int(valor)
    except ValueError:
        try:
            return float(valor)
        except ValueError:
            return None

# 4. TRATAMENTO DA TABELA DE PRODUTOS (nulos + condicionais)

def tratar_produtos(registros):
    """
    Aplica as regras de limpeza sobre a lista de produtos.

    Regras implementadas:
      (a) product_category_name vazio  -> "sem categoria".
      (b) Categorias não vazias        -> padronizadas por limpar_categoria().
      (c) Dimensões físicas nulas       -> imputadas pela MEDIANA da coluna.

    -----------------------------------------------------------------
    JUSTIFICATIVA TÉCNICA DA IMPUTAÇÃO (dimensões físicas)
    -----------------------------------------------------------------
    Optou-se por IMPUTAR os nulos com a MEDIANA em vez de DESCARTAR o
    registro, por dois motivos:

      1) Impacto e integridade referencial: apenas 2 de ~32.951 produtos
         possuem dimensões nulas, e um deles tem categoria válida
         ("bebes"). Descartar removeria um product_id potencialmente
         referenciado em outras tabelas (itens de pedido), quebrando
         futuros cruzamentos. Imputar preserva a linha.

      2) Mediana em vez de média: a distribuição de peso/dimensões é
         fortemente assimétrica (ex.: peso médio ~2.276g vs. mediana
         ~700g, com máximos acima de 40kg). A média é puxada pelos
         outliers; a mediana é robusta a caudas longas e representa
         melhor o "produto típico".
    -----------------------------------------------------------------

    Parâmetros:
        registros (list[dict]): produtos crus vindos de ler_csv().

    Retorna:
        tuple (registros, contadores):
            registros (list[dict]): mesma lista, já tratada in-place.
            contadores (dict): estatísticas do que foi corrigido.
    """
    colunas_dimensao = [
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ]

    # --- Passo 1: calcular a mediana de cada coluna de dimensão ---
    # (percorre os valores válidos para depois preencher os nulos)
    medianas = {}
    for coluna in colunas_dimensao:
        valores_validos = []
        for produto in registros:
            numero = _para_numero(produto.get(coluna))
            if numero is not None:
                valores_validos.append(numero)
        medianas[coluna] = mediana(valores_validos)

    # --- Passo 2: varredura linha a linha aplicando as regras ---
    contadores = {
        "categorias_preenchidas": 0,   # nulos de categoria -> "sem categoria"
        "dimensoes_imputadas": 0,      # células de dimensão imputadas
        "total_corrigidos": 0,         # soma das correções acima
    }

    for produto in registros:
        # (a) e (b) categoria
        categoria = (produto.get("product_category_name") or "").strip()
        if categoria == "":
            produto["product_category_name"] = "sem categoria"
            contadores["categorias_preenchidas"] += 1
        else:
            produto["product_category_name"] = limpar_categoria(categoria)

        # (c) dimensões físicas
        for coluna in colunas_dimensao:
            if _para_numero(produto.get(coluna)) is None:
                produto[coluna] = medianas[coluna]
                contadores["dimensoes_imputadas"] += 1

    contadores["total_corrigidos"] = (
        contadores["categorias_preenchidas"] + contadores["dimensoes_imputadas"]
    )
    return registros, contadores

# 5. FORMATAÇÃO DE DATAS (módulo datetime)
def formatar_data_br(valor):
    """
    Converte uma data-hora no formato de origem para o formato
    brasileiro simplificado.

    Origem : "2017-05-16 15:05:35"  (padrão ISO com hora)
    Destino: "16/05/2017"           (dd/mm/aaaa)

    Parâmetros:
        valor (str | None): string de data-hora original.

    Retorna:
        str: data no formato dd/mm/aaaa, ou "" se o valor for vazio,
             ou "data_invalida" se não casar com o formato esperado.
    """
    valor = (valor or "").strip()
    if valor == "":
        return ""
    try:
        data = datetime.strptime(valor, "%Y-%m-%d %H:%M:%S")
        return data.strftime("%d/%m/%Y")
    except ValueError:
        return "data_invalida"

# 6. REGRA DE NEGÓCIO (cruzamento status x data de entrega)
def analisar_pedidos(registros):
    """
    Trata a tabela de pedidos e testa a hipótese de negócio.

    Faz duas coisas em uma única varredura:
      (a) Formata order_approved_at para dd/mm/aaaa (datetime).
      (b) Separa os pedidos SEM order_delivered_customer_date e cruza
          com order_status para TESTAR a hipótese:
          "as datas de entrega nulas ocorrem obrigatoriamente porque o
           pedido está cancelado?"

    A lógica de cruzamento usa condicionais if/elif/else para classificar
    cada pedido sem data de entrega.

    Parâmetros:
        registros (list[dict]): pedidos crus vindos de ler_csv().

    Retorna:
        tuple (registros, analise):
            registros (list[dict]): pedidos com a data já formatada.
            analise (dict): resultado do teste da hipótese, contendo:
                - sem_data_entrega (int)
                - cancelados_total (int)
                - sem_data_por_status (dict status -> contagem)
                - hipotese_confirmada (bool)
                - datas_aprovacao_formatadas (int)
    """
    analise = {
        "sem_data_entrega": 0,
        "cancelados_total": 0,
        "sem_data_por_status": {},
        "hipotese_confirmada": False,
        "datas_aprovacao_formatadas": 0,
    }

    for pedido in registros:
        # (a) formatação da data de aprovação
        original = pedido.get("order_approved_at")
        pedido["order_approved_at"] = formatar_data_br(original)
        if pedido["order_approved_at"] not in ("", "data_invalida"):
            analise["datas_aprovacao_formatadas"] += 1

        status = (pedido.get("order_status") or "").strip()
        data_entrega = (pedido.get("order_delivered_customer_date") or "").strip()

        # contagem geral de cancelados (independe de ter data)
        if status == "canceled":
            analise["cancelados_total"] += 1

        # (b) foco nos pedidos SEM data de entrega
        if data_entrega == "":
            analise["sem_data_entrega"] += 1

            # Classificação por status usando if/elif/else.
            # Agrupamos por status para enxergar de onde vêm os nulos.
            if status == "canceled":
                chave = "canceled"
            elif status == "delivered":
                # caso anômalo: consta entregue mas sem data -> problema de qualidade
                chave = "delivered_sem_data(anomalia)"
            else:
                chave = status if status != "" else "status_vazio"

            analise["sem_data_por_status"][chave] = (
                analise["sem_data_por_status"].get(chave, 0) + 1
            )

    # A hipótese só seria verdadeira se TODOS os pedidos sem data de
    # entrega estivessem cancelados. Testamos isso comparando o total
    # de nulos com a parcela que está cancelada.
    cancelados_sem_data = analise["sem_data_por_status"].get("canceled", 0)
    analise["hipotese_confirmada"] = (
        analise["sem_data_entrega"] > 0
        and cancelados_sem_data == analise["sem_data_entrega"]
    )
    analise["cancelados_sem_data"] = cancelados_sem_data

    return registros, analise


# 7. RELATÓRIO FINAL (sumário construído manualmente)
def exibir_relatorio(total_produtos, cont_produtos, total_pedidos, analise):
    """
    Monta e imprime no terminal o sumário estatístico do pipeline.

    Todos os números vêm de contadores construídos manualmente durante
    as varreduras (sem funções de agregação de bibliotecas externas).

    Parâmetros:
        total_produtos (int): linhas lidas do arquivo de produtos.
        cont_produtos (dict): contadores retornados por tratar_produtos().
        total_pedidos (int): linhas lidas do arquivo de pedidos.
        analise (dict): resultado retornado por analisar_pedidos().

    Retorna:
        None (efeito colateral: imprime na tela).
    """
    linha = "=" * 62
    print("\n" + linha)
    print(" RELATÓRIO DE SANITIZAÇÃO DA BASE OLIST ".center(62, "="))
    print(linha)

    print("\n[ PRODUTOS ]")
    print(f"  Total de linhas processadas............: {total_produtos}")
    print(f"  Categorias vazias -> 'sem categoria'...: {cont_produtos['categorias_preenchidas']}")
    print(f"  Dimensões nulas imputadas (mediana)....: {cont_produtos['dimensoes_imputadas']}")
    print(f"  Total de correções em produtos.........: {cont_produtos['total_corrigidos']}")

    print("\n[ PEDIDOS ]")
    print(f"  Total de linhas processadas............: {total_pedidos}")
    print(f"  Datas de aprovação formatadas (BR).....: {analise['datas_aprovacao_formatadas']}")
    print(f"  Pedidos cancelados identificados.......: {analise['cancelados_total']}")
    print(f"  Pedidos SEM data de entrega............: {analise['sem_data_entrega']}")

    print("\n[ TESTE DA HIPÓTESE DE NEGÓCIO ]")
    print("  Hipótese: toda data de entrega nula ocorre porque o")
    print("  pedido está cancelado?")
    print(f"  -> Pedidos sem data de entrega.........: {analise['sem_data_entrega']}")
    print(f"  -> Destes, quantos estão cancelados....: {analise['cancelados_sem_data']}")
    resultado = "CONFIRMADA" if analise["hipotese_confirmada"] else "REFUTADA"
    print(f"  -> RESULTADO...........................: {resultado}")

    if not analise["hipotese_confirmada"]:
        print("\n  Distribuição dos nulos de entrega por status")
        print("  (mostra que os nulos NÃO vêm só de cancelados):")
        # Ordena do maior para o menor para leitura fácil.
        itens = sorted(
            analise["sem_data_por_status"].items(),
            key=lambda par: par[1],
            reverse=True,
        )
        for status, qtd in itens:
            print(f"     - {status:<32}: {qtd}")

    print("\n" + linha)
    print(" FIM DO RELATÓRIO ".center(62, "="))
    print(linha + "\n")
