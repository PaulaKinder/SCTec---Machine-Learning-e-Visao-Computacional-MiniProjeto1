# Sanitização de dados da Olist

Mini-projeto do Módulo 1 (Machine Learning e Visão Computacional).

É um script de limpeza de dados feito só com Python nativo, usando as
bibliotecas `csv`, `re` e `datetime`. Não usei pandas de propósito, porque
a ideia do exercício é justamente manipular os dados.

## Sobre o problema

A Olist exportou dois arquivos direto do banco (`olist_products_dataset.csv`
e `olist_orders_dataset.csv`) e a base veio suja: campo de categoria vazio,
dimensões faltando, strings sem padrão e datas num formato pouco prático pra
relatório. Esses problemas quebram qualquer processo automatizado que rode
em cima disso.

O que o script faz, na ordem:

- Lê os dois CSVs com `csv.DictReader`, transformando cada linha num
  dicionário.
- Nos produtos, quando a categoria vem vazia eu preencho com "sem categoria".
  Quando ela vem preenchida, passo por uma limpeza (minúsculas, tira espaço
  sobrando e remove pontuação com regex).
- Ainda nos produtos, as dimensões físicas que estão nulas (peso, altura,
  largura, comprimento) eu preencho com a mediana da coluna. Explico o
  porquê da mediana logo abaixo.
- Nos pedidos, converto a data de aprovação de "2017-05-16 15:05:35" para
  "16/05/2017" com o `datetime`.
- Também nos pedidos, testo aquela hipótese do enunciado: será que toda data
  de entrega nula é por causa de pedido cancelado?
- No final, imprime um resumo com as contagens de tudo que foi corrigido.

### Sobre a hipótese dos cancelados

O enunciado sugere que as datas de entrega estão
nulas porque o pedido foi cancelado, mas quando fui conferir nos dados a
conta não fecha. São 2.965 pedidos sem data de entrega e só 619 deles estão
cancelados de fato. O resto está espalhado em outros status (shipped,
unavailable, invoiced, processing...), ou seja, são pedidos que
simplesmente ainda não chegaram no cliente. Então a hipótese não se
sustenta, e o script mostra isso imprimindo a distribuição por status.

De quebra apareceram 8 pedidos marcados como "delivered" mas sem data de
entrega registrada, que é claramente um erro na origem dos dados.

### Por que mediana e não média nas dimensões

Só 2 produtos em quase 33 mil estão com as dimensões faltando, e um deles
tem categoria válida ("bebes"). Como é pouca coisa e o registro é útil,
achei melhor preencher do que jogar a linha fora. Escolhi a mediana e não a
média porque a distribuição de peso é bem torta: a média fica em torno de
2.276g mas a mediana é 700g, puxada por alguns produtos muito pesados. Nesse
tipo de caso a mediana representa melhor o produto "normal".

## Como rodar

Precisa de Python 3.8 ou mais novo.

1. Clone o repositório e entre na pasta.

2. Baixe os dois CSVs e coloque na mesma pasta do `main.py`:
   - `olist_products_dataset.csv`
   - `olist_orders_dataset.csv`

   Os dados estão aqui:
   https://github.com/fiesc-junior-prado/mine_projeto_bloco_1

3. Rode:

   ```bash
   python main.py
   ```

O resumo da limpeza sai direto no terminal. Se os CSVs estiverem em outra
pasta, é só mudar os caminhos lá no começo do `main.py`.

Organização dos arquivos:

- `main.py` — chama as etapas na ordem, é o ponto de entrada.
- `funcoes.py` — onde ficam as funções de tratamento.
- `README.md` — esse arquivo.

## Reflexão: limpeza de dados e Machine Learning

Um modelo de ML aprende os padrões que estão nos dados, e o problema é que
ele aprende os errados também. Se a mesma categoria aparece escrita de três
jeitos diferentes ("Perfumaria", "perfumaria ", "PERFUMARIA"), o algoritmo
entende como se fossem três coisas distintas e o sinal se perde. Nulo
preenchido de qualquer jeito e data em formato bagunçado entram como ruído.
Quando esse ruído é grande, o modelo acaba decorando as particularidades do
conjunto de treino em vez de aprender a regra geral, e é aí que aparece o
overfitting: vai bem no treino e mal quando chega dado novo. É o velho
"garbage in, garbage out".

Foi por isso que tratei os dados antes de qualquer coisa. Padronizar as
strings junta o que era pra estar junto e ajuda o modelo a generalizar.
Preencher nulo com a mediana em vez da média evita que uns poucos valores
extremos distorçam a coluna inteira e introduzam viés. E testar a hipótese
dos cancelados em vez de aceitar ela de cara também tem a ver com isso: se
eu tivesse assumido que todo nulo era cancelamento, teria colocado uma
suposição falsa dentro do pipeline, e esse erro ia se espalhar pra todas as
decisões automáticas que viessem depois. No fim das contas, dado limpo é o
que permite o modelo aprender o que realmente acontece, e não os defeitos de
como os dados foram coletados.
