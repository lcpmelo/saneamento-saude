"""Q1: em 2022, municípios com menos esgoto têm taxa de internação por doenças hídricas maior?"""
import pandas as pd
import streamlit as st

import comum as c
import graficos as g

st.title("Municípios com menos esgoto internam mais?")
st.markdown(
    "**Questão 1.** Em 2022, municípios com menor cobertura de esgoto têm taxa de internação por doenças de "
    "veiculação hídrica significativamente maior? Como nenhuma variável é normal, os testes são de postos: "
    "correlação de Spearman e comparação entre grupos de cobertura (Kruskal-Wallis e Mann-Whitney). "
    "Os municípios sem rede entram com cobertura 0%.")
sel = c.filtros()

with st.container(border=True):
    st.markdown(
        "**Resposta do relatório (Brasil todo):** sim, mas a associação é fraca e o efeito é pequeno. O resultado "
        "se mantém nos 8 cenários de robustez, mas boa parte dele vem da diferença entre regiões: dentro de cada "
        "região, a correlação só aparece nos municípios maiores do Norte e do Nordeste. É um estudo ecológico, "
        "que compara municípios e não prova causalidade.")

d = sel[sel["grupo_q1"].notna()]
if len(d) < 20:
    st.info("O recorte tem menos de 20 municípios com informação de esgoto em 2022. Amplie os filtros.")
    st.stop()

# ---------------------------------------------------------------- testes no recorte
r = c.spearman_ic(d["cob_esgoto_2022"].to_numpy(), d["taxa_q1"].to_numpy())
amostras = {gr: x["taxa_q1"].to_numpy() for gr, x in d.groupby("grupo_q1", observed=True)}
kw = c.kruskal(amostras.values())
mw = c.comparacoes(amostras, [("sem rede", "4º quartil"), ("1º quartil", "4º quartil")])
mediana = d.groupby("grupo_q1", observed=True)["taxa_q1"].median()
n_rede = int((d["situacao_esgoto_2022"] == "com rede").sum())

st.subheader("No recorte escolhido")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Municípios na análise", c.fmt_int(len(d)), border=True,
          help=f"{c.fmt_int(n_rede)} com rede e {c.fmt_int(len(d) - n_rede)} sem rede. Ficam de fora os municípios "
               "sem informação de esgoto no SNIS em 2022.")
k2.metric("ρ de Spearman, esgoto × taxa", c.fmt_num(r["rho"], 3) if r else "–", border=True,
          help="Negativo: menos cobertura, mais internação. Vai de −1 a 1; perto de 0, quase nenhuma associação.")
k3.metric("Taxa mediana, sem rede", c.fmt_num(mediana.get("sem rede"), 1), border=True,
          help="Internações por doenças hídricas por 100 mil hab. em 2022, no município típico do grupo.")
k4.metric("Taxa mediana, 4º quartil de cobertura", c.fmt_num(mediana.get("4º quartil"), 1), border=True,
          help="Os 25% dos municípios com rede que têm mais cobertura (cortes do Brasil todo).")

linhas = []
if r:
    linhas.append(f"Spearman: ρ = {c.fmt_num(r['rho'], 3)} (IC95% {c.fmt_num(r['ic_inf'], 3)} a "
                  f"{c.fmt_num(r['ic_sup'], 3)}, por bootstrap), p {c.fmt_p(r['p'])}")
if kw:
    linhas.append(f"Kruskal-Wallis entre os grupos: H = {c.fmt_num(kw['H'], 1)}, p {c.fmt_p(kw['p'])}, "
                  f"η²(H) = {c.fmt_num(kw['eta2'], 3)}")
for _, l in mw.iterrows():
    linhas.append(f"Mann-Whitney, {l['comparação']}: p {c.fmt_p(l['p_holm'])} (Holm), r = "
                  f"{c.fmt_num(l['r_rank_bisserial'], 2)}, diferença típica (Hodges-Lehmann) de "
                  f"{c.fmt_num(l['hodges_lehmann'], 1)} por 100 mil")
st.markdown("\n".join(f"- {linha}" for linha in linhas))

esquerda, direita = st.columns(2, gap="medium")
with esquerda:
    st.markdown("**Cobertura de esgoto × taxa de internação**")
    g.mostrar(g.dispersao_q1(d))
    st.caption("Cada ponto é um município. A linha liga a mediana da taxa em cada décimo da cobertura, entre os "
               "municípios com rede; a faixa vai do P25 ao P75.")
with direita:
    st.markdown("**Taxa por grupo de cobertura**")
    g.mostrar(g.grupos(d, "grupo_q1", c.GRUPOS_Q1, "taxa_q1", g.y_taxa, g.eixo_taxa,
                       "internações por 100 mil hab. (escala log)", lambda v: c.fmt_num(v, 1) + " por 100 mil",
                       lambda gr: [f"cobertura: {c.fmt_num(v, 1)}%" for v in gr["cob_esgoto_2022"]]))
    st.caption("Sem rede e quartis de cobertura dos municípios com rede, com os cortes do Brasil todo. O ponto destacado "
               "é a mediana do grupo e a barra vai do P25 ao P75.")

# ---------------------------------------------------------------- robustez (notebook)
st.subheader("A associação resiste a outras escolhas?")
st.caption("Resultados do notebook para o Brasil todo; não mudam com os filtros. Cada linha refaz o Spearman mudando "
           "uma escolha da análise ou olhando só uma região.")
rob = c.resultados()["q1_robustez"]
blocos = [("Cenários", rob[rob["bloco"] == "cenários"]), ("Por região", rob[rob["bloco"] == "por região"]),
          ("Por região, 20 mil hab. ou mais", rob[rob["bloco"] == "por região, 20 mil hab. ou mais"])]
g.mostrar(g.floresta(blocos, "ρ de Spearman com IC95% (negativo = menos cobertura, mais internação)",
                     principal=rob["rho"].iloc[0]))

with st.expander("Tabelas"):
    st.markdown("**Grupos de cobertura, no recorte**")
    tab = d.groupby("grupo_q1", observed=True).agg(
        municipios=("taxa_q1", "size"), cobertura_min=("cob_esgoto_2022", "min"),
        cobertura_max=("cob_esgoto_2022", "max"), populacao_mediana=("populacao_2022", "median"),
        taxa_P25=("taxa_q1", lambda s: s.quantile(0.25)), taxa_mediana=("taxa_q1", "median"),
        taxa_P75=("taxa_q1", lambda s: s.quantile(0.75)), internacoes=("hidricas_2022", "sum"),
        populacao=("populacao_2022", "sum"))
    tab["taxa_agregada"] = tab["internacoes"] / tab["populacao"] * 1e5
    st.dataframe(tab.drop(columns=["internacoes", "populacao"]).round(1).rename_axis("grupo"), width="stretch")
    st.markdown("**Robustez (Brasil todo)**")
    st.dataframe(rob.assign(p=rob["p"].map(c.fmt_p), p_holm=rob["p_holm"].map(lambda p: c.fmt_p(p) if pd.notna(p) else ""))
                 .round(3), hide_index=True, width="stretch")
