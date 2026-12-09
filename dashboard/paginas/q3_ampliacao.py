"""Q3: os municípios que mais ampliaram o esgoto entre 2010 e 2022 tiveram queda maior nas internações?"""
import pandas as pd
import streamlit as st
from scipy import stats

import comum as c
import graficos as g

st.title("Quem ampliou o esgoto viu as internações caírem mais?")
st.markdown(
    "**Questão 3.** Cada município é comparado com ele mesmo: quanto a cobertura de esgoto mudou entre 2010 e 2022 e "
    "quanto mudou a taxa de internação, suavizada por Bayes empírico. Assim, o que muda pouco no período, como a "
    "região, o clima e o costume local de internar, deixa de pesar na comparação.")
sel = c.filtros()

with st.container(border=True):
    st.markdown(
        "**Resposta do relatório (Brasil todo):** não. A taxa caiu muito em quase todos os municípios, tenham ou não "
        "ampliado o esgoto, e a variação de cada um depende mais da taxa de onde partiu. Só nos municípios maiores a "
        "associação vai na direção esperada, e ainda fraca; ela não se separa com clareza do que acontece com as "
        "internações por outras causas.")

d = sel[sel["grupo_q3"].notna()]
if len(d) < 20:
    st.info("O recorte tem menos de 20 municípios com informação de esgoto em 2010 e em 2022. Amplie os filtros.")
    st.stop()

# ---------------------------------------------------------------- testes no recorte
r = c.spearman_ic(d["delta_esgoto"].to_numpy(), d["var_taxa"].to_numpy())
amostras = {gr: x["var_taxa"].to_numpy() for gr, x in d.groupby("grupo_q3", observed=True)}
kw = c.kruskal(amostras.values())
amostras["continuou sem rede"] = d.loc[d["transicao"] == "sem rede → sem rede", "var_taxa"].to_numpy()
amostras["passou a ter rede"] = d.loc[d["transicao"] == "sem rede → com rede", "var_taxa"].to_numpy()
mw = c.comparacoes(amostras, [("sem ampliação", "4º quartil"), ("1º quartil", "4º quartil"),
                              ("continuou sem rede", "passou a ter rede")])
t10, t22 = c.taxa_agregada(d, 2010), c.taxa_agregada(d, 2022)

st.subheader("No recorte escolhido")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Municípios na análise", c.fmt_int(len(d)), border=True,
          help="Municípios com informação de esgoto no SNIS em 2010 e em 2022.")
k2.metric("Taxa do conjunto, 2022", c.fmt_num(t22, 1), c.delta(100 * (t22 / t10 - 1)), delta_color="inverse",
          delta_description=f"desde 2010 ({c.fmt_num(t10, 1)})", border=True,
          help="Internações por 100 mil hab.: soma das internações sobre soma da população.")
k3.metric("Variação mediana da taxa", c.fmt_var(d["var_taxa"].median()), border=True,
          help="Variação da taxa suavizada de 2010 para 2022 no município típico do recorte.")
k4.metric("ρ de Spearman, ampliação × variação", c.fmt_num(r["rho"], 3) if r else "–", border=True,
          help="Negativo: quem ampliou mais teve queda maior. Perto de 0, nenhuma associação.")

linhas = []
if r:
    linhas.append(f"Spearman: ρ = {c.fmt_num(r['rho'], 3)} (IC95% {c.fmt_num(r['ic_inf'], 3)} a "
                  f"{c.fmt_num(r['ic_sup'], 3)}, por bootstrap), p {c.fmt_p(r['p'])}")
if kw:
    linhas.append(f"Kruskal-Wallis entre os grupos: H = {c.fmt_num(kw['H'], 1)}, p {c.fmt_p(kw['p'])}, "
                  f"η²(H) = {c.fmt_num(kw['eta2'], 3)}")
for _, l in mw.iterrows():
    linhas.append(f"Mann-Whitney, {l['comparação']} (o primeiro caiu menos?): p {c.fmt_p(l['p_holm'])} (Holm), "
                  f"r = {c.fmt_num(l['r_rank_bisserial'], 2)}, diferença típica de "
                  f"{c.fmt_num(l['hodges_lehmann'], 1)} p.p.")
st.markdown("\n".join(f"- {linha}" for linha in linhas))

esquerda, direita = st.columns(2, gap="medium")
with esquerda:
    st.markdown("**Mudança na cobertura × variação da taxa**")
    g.mostrar(g.dispersao_q3(d))
    st.caption("Cada ponto é um município; os sem mudança na cobertura ficam espalhados em torno do zero. A linha liga "
               "a mediana da variação em cada décimo da mudança; a faixa vai do P25 ao P75.")
with direita:
    st.markdown("**Variação da taxa por grupo de ampliação**")
    g.mostrar(g.grupos(d, "grupo_q3", c.GRUPOS_Q3, "var_taxa", g.y_var, g.eixo_var,
                       "variação da taxa, 2010 a 2022 (escala log)", c.fmt_var,
                       lambda gr: [f"ampliação: {c.fmt_pp(v)}" for v in gr["delta_esgoto"]]))
    st.caption("Sem ampliação (cobertura igual ou menor) e quartis de ampliação, com os cortes do Brasil todo.")

esquerda, direita = st.columns(2, gap="medium")
with esquerda:
    st.markdown("**A taxa caiu em todos os grupos**")
    tab = d.groupby("grupo_q3", observed=True).agg(
        municipios=("var_taxa", "size"), hidricas_2010=("hidricas_2010", "sum"), populacao_2010=("populacao_2010", "sum"),
        hidricas_2022=("hidricas_2022", "sum"), populacao_2022=("populacao_2022", "sum"))
    for ano in (2010, 2022):
        tab[f"agregada_{ano}"] = tab[f"hidricas_{ano}"] / tab[f"populacao_{ano}"] * 1e5
    tab["var_agregada"] = 100 * (tab["agregada_2022"] / tab["agregada_2010"] - 1)
    g.mostrar(g.halteres(tab))
    st.caption("Taxa do conjunto de cada grupo (soma das internações sobre soma da população) em 2010 e em 2022, "
               "com a variação à direita.")
with direita:
    rho_partida = stats.spearmanr(d["taxa_eb_2010_q3"], d["var_taxa"]).statistic
    st.markdown(f"**O ponto de partida pesa mais** (ρ = {c.fmt_num(rho_partida, 3)})")
    g.mostrar(g.ponto_de_partida(d))
    st.caption("Quem tinha taxa maior em 2010 caiu mais. Por isso, o notebook também refaz o Spearman descontando a "
               "taxa e a cobertura de 2010.")

# ---------------------------------------------------------------- robustez (notebook)
st.subheader("O resultado resiste a outras escolhas?")
st.caption("Resultados do notebook para o Brasil todo; não mudam com os filtros. O porte, aqui, usa a população de "
           "2010.")
rob = c.resultados()["q3_robustez"]
blocos = [("Cenários", rob[rob["bloco"] == "cenários"]), ("Por região", rob[rob["bloco"] == "por região"]),
          ("Por região, 20 mil hab. ou mais", rob[rob["bloco"] == "por região, 20 mil hab. ou mais"]),
          ("Por porte (exploratório)", rob[rob["bloco"] == "por porte"])]
g.mostrar(g.floresta(blocos, "ρ de Spearman com IC95% (negativo = mais ampliação, queda maior)",
                     principal=rob["rho"].iloc[0]))

with st.expander("Tabelas"):
    st.markdown("**Grupos de ampliação, no recorte**")
    perfil = d.groupby("grupo_q3", observed=True).agg(
        municipios=("var_taxa", "size"), ampliacao_min=("delta_esgoto", "min"), ampliacao_max=("delta_esgoto", "max"),
        cobertura_2010=("cob_esgoto_2010", "median"), cobertura_2022=("cob_esgoto_2022", "median"),
        variacao_P25=("var_taxa", lambda s: s.quantile(0.25)), variacao_mediana=("var_taxa", "median"),
        variacao_P75=("var_taxa", lambda s: s.quantile(0.75)))
    perfil = perfil.join(tab[["agregada_2010", "agregada_2022", "var_agregada"]])
    st.dataframe(perfil.round(1).rename_axis("grupo"), width="stretch")
    st.markdown("**Robustez (Brasil todo)**")
    st.dataframe(rob.assign(p=rob["p"].map(c.fmt_p), p_holm=rob["p_holm"].map(lambda p: c.fmt_p(p) if pd.notna(p) else ""))
                 .round(3), hide_index=True, width="stretch")
