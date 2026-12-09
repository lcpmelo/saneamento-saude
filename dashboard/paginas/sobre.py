"""Fontes, definições, métodos e limitações."""
import streamlit as st

st.title("Sobre os dados")
st.markdown("""
Trabalho final de Ferramentas para Data Science, Ciência da Computação, UFSJ. Todo o tratamento dos dados e as
análises estão no `trabalho_final.ipynb`; o dashboard lê as tabelas que ele grava em `saidas/`.

### Fontes

| Fonte | O que usamos |
|---|---|
| [SIH/SUS, DATASUS](https://datasus.saude.gov.br/transferencia-de-arquivos/) | internações pelo SUS por município de residência, 2010 e 2022 |
| [SNIS, Série Histórica](https://app4.cidades.gov.br/serieHistorica/) | cobertura de água (IN055) e de esgoto (IN056), 2010 e 2022 |
| [Censo 2022, IBGE](https://www.ibge.gov.br/estatisticas/sociais/trabalho/22827-censo-demografico-2022.html) | população de 2022 e de 2010 |
| [PIB dos Municípios, IBGE](https://www.ibge.gov.br/estatisticas/economicas/contas-nacionais/9088-produto-interno-bruto-dos-municipios.html) | PIB per capita, 2010 e 2022, a preços correntes |
| [Malhas territoriais, IBGE](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3) | contornos dos municípios e das UFs, só para o mapa |

### O que cada número significa

- **Doenças de veiculação hídrica**: diarreias e gastroenterites infecciosas (CID-10 A00–A09), hepatite A (B15) e
  leptospirose (A27). Contam as internações pagas pelo SUS de moradores do município.
- **Taxa**: internações por 100 mil habitantes. A **taxa suavizada** (Bayes empírico, Marshall, 1991) puxa a taxa
  dos municípios pequenos para a média do país, para que poucas internações não gerem taxas extremas.
- **Cobertura de esgoto**: % da população atendida por rede coletora (IN056). Municípios sem rede entram com 0%;
  municípios sem informação no SNIS ficam fora das análises.
- **Grupos**: na Q1, os municípios sem rede e os quartis de cobertura dos que têm rede; na Q3, os que não ampliaram
  a cobertura e os quartis de ampliação. Os cortes são sempre os do Brasil todo, mesmo com filtros.
- **Perfis (K-Means)**: cinco grupos de municípios formados pelo K-Means a partir da cobertura de esgoto e de água,
  do PIB per capita e da população de 2022. A taxa de internação e a região não entram no agrupamento: servem
  depois para comparar os perfis.
- **Porte, nos filtros**: faixa de população de 2022. No notebook, o porte da Q3 usa a população de 2010.

### Métodos

- **Refeitos para o recorte escolhido**: correlação de Spearman com IC95% por bootstrap (2.000 reamostras, semente
  42), Kruskal-Wallis com η²(H) e Mann-Whitney com correção de Holm (unilateral nas questões, bilateral entre os
  perfis do K-Means), correlação rank-bisserial e Hodges-Lehmann. São as mesmas funções do notebook: sem filtro,
  os números são os do relatório.
- **Só do notebook, para o Brasil todo**: a regressão binomial negativa da Q2, com erros agrupados por UF, os
  cenários de robustez das três questões e o próprio K-Means (k = 5, escolhido pela estabilidade em subamostras).
  Os perfis não são recalculados com os filtros.

### Limitações

- É um estudo ecológico: compara municípios, não pessoas, e não prova causalidade.
- Internação não é adoecimento. A taxa também depende do acesso a hospital e da atenção básica.
- Os dados do SNIS são declarados pelos prestadores e pelos municípios. A mudança na cobertura mistura obra nova com
  mudança de registro.
- O IN056 mede só a rede coletora: a fossa séptica conta como 0%, e ter rede não garante tratamento do esgoto.
- O PIB per capita não é a renda das famílias, e o de 2022 ainda é provisório.

### Como atualizar

Rode o `trabalho_final.ipynb` até o fim: ele regrava as tabelas em `saidas/`, e o dashboard passa a mostrar os novos
números quando é reaberto. Para baixar de novo as malhas do mapa, rode `python dashboard/preparar_malhas.py`.
""")
