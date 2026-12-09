# Saneamento básico e saúde nos municípios brasileiros

Trabalho final de Ferramentas para Data Science, Ciência da Computação, UFSJ.

Equipe:

Dashboard: (link quando estiver publicado)

## Perguntas

1. Municípios com menor cobertura de esgoto têm taxa de internação por doenças de veiculação hídrica significativamente maior?
2. Essa relação continua valendo quando se controla pela renda do município, ou é só um reflexo da pobreza?
3. Os municípios que mais ampliaram o saneamento entre 2010 e 2022 tiveram uma queda maior nas internações?

## Fontes

| Fonte | O que usamos | Onde fica |
|---|---|---|
| [SIH/SUS, DATASUS](https://datasus.saude.gov.br/transferencia-de-arquivos/) | internações por município de residência, 2010 e 2022 (648 arquivos, 24,2 milhões de AIH) | baixado pelo notebook em `dados/sih/`, fora do repositório |
| [SNIS, Série Histórica](https://app4.cidades.gov.br/serieHistorica/) | cobertura de água e esgoto, 2010 e 2022 | `dados/` |
| [Censo 2022, IBGE](https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Populacao_e_domicilios_Primeiros_resultados/Resultados_da_2a_apuracao_20231027/) | população de 2022 e de 2010 | `dados/` |
| [PIB dos Municípios, IBGE](https://www.ibge.gov.br/estatisticas/economicas/contas-nacionais/9088-produto-interno-bruto-dos-municipios.html) | PIB per capita, 2010 e 2022 | `dados/` |

## Estrutura

- `trabalho_final.ipynb`: carga, limpeza e integração das fontes, análise exploratória e a pergunta 1
- `trabalho_final_q2.ipynb`: cópia do notebook acima com a pergunta 2 acrescentada (seção 5: mapa de calor renda × esgoto, regressão binomial negativa e testes de robustez) e o aprendizado de máquina (seção 7: perfis de município com K-Means). Roda sozinho, do começo ao fim.
- `dados/`: arquivos das fontes
- `saidas/`: base integrada, tabelas e figuras geradas pelo notebook
- `requirements.txt`: bibliotecas e versões

A base integrada, `saidas/base_municipios_2010_2022.csv`, tem uma linha por município e ano. Quem só precisa dos dados pode ler direto esse arquivo. O dicionário das colunas está na seção 2 do notebook.

## Como rodar

Com Python 3.13:

    pip install -r requirements.txt

Depois, é só abrir o notebook e rodar tudo. Para ver também a pergunta 2, abra o `trabalho_final_q2.ipynb`. Na primeira vez, o notebook baixa os arquivos do SIH do FTP do DATASUS: são 1,7 GB, e o download leva uns 15 minutos. Nas próximas vezes, ele usa os arquivos já baixados.
