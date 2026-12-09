"""Aprendizado de máquina: os perfis de município do K-Means (seção 7 do notebook)."""
import pandas as pd
import streamlit as st

import comum as c
import graficos as g

st.title("Que tipos de município existem?")
st.markdown(
    "**Aprendizado de máquina.** O K-Means separou os municípios em cinco perfis parecidos entre si, a partir de "
    "quatro números de 2022: cobertura de esgoto, cobertura de água, PIB per capita e população. A taxa de "
    "internação e a região ficaram de fora do agrupamento. Elas entram só depois, para comparar os perfis.")
sel = c.filtros()

res = c.resultados()
brasil = res["ml_perfis"].set_index("perfil")
escolha = res["ml_escolha_k"].set_index("k")
K = len(c.PERFIS)

with st.container(border=True):
    st.markdown(
        "**Resposta do relatório (Brasil todo):** os perfis com rede de esgoto internam menos, e o pior é o que "
        "junta falta de esgoto e de água, com taxa mediana de "
        f"{c.fmt_num(brasil.loc['Sem rede, pouca água', 'taxa_mediana'], 1)} por 100 mil, contra "
        f"{c.fmt_num(brasil.loc['Com rede, cidades maiores', 'taxa_mediana'], 1)} nas cidades maiores com rede. "
        "A diferença é pequena, e os perfis coincidem em boa parte com as regiões, que o K-Means nem recebeu.")

d = sel[sel["perfil"].notna()]
if len(d) < 20:
    st.info("O recorte tem menos de 20 municípios com perfil. Amplie os filtros.")
    st.stop()
pal = g.paleta()


def amostra_de_cor(cor):
    return (f'<span style="display:inline-block;width:0.8em;height:0.8em;border-radius:2px;background:{cor};'
            'margin-right:0.4em;vertical-align:-0.05em"></span>')


# ---------------------------------------------------------------- os perfis no recorte
st.subheader("Os cinco perfis no recorte")
for coluna, perfil, cor in zip(st.columns(K), c.PERFIS, pal["perfis"]):
    x = d[d["perfil"] == perfil]
    with coluna.container(border=True, height="stretch"):
        st.markdown(amostra_de_cor(cor) + f"**{perfil}**", unsafe_allow_html=True)
        if x.empty:
            st.caption("Nenhum município no recorte.")
            continue
        st.markdown(f"**{c.fmt_int(len(x))}** municípios ({c.fmt_num(100 * len(x) / len(d), 0)}%)  \n"
                    f"taxa mediana: **{c.fmt_num(x['taxa_q1'].median(), 1)}** por 100 mil")
        st.caption(f"Medianas: esgoto {c.fmt_num(x['cob_esgoto_2022'].median(), 0)}%, água "
                   f"{c.fmt_num(x['cob_agua_2022'].median(), 0)}%, PIB per capita "
                   f"{c.fmt_reais(x['pib_per_capita_2022'].median())}, {c.fmt_num(x['populacao_2022'].median() / 1e3, 1)} mil hab.")

# ---------------------------------------------------------------- mapa e regiões
st.subheader("Onde fica cada perfil")
esquerda, direita = st.columns([3, 2], gap="large")
with esquerda:
    st.plotly_chart(g.mapa_perfis(sel), config={**g.CONFIG, "scrollZoom": False})
    fora = sel["perfil"].isna().sum()
    st.caption("Clique num perfil da legenda para escondê-lo; com dois cliques, só ele fica no mapa."
               + (f" Sem cor ({c.fmt_int(fora)} municípios): sem informação de esgoto no SNIS em 2022, fora do "
                  "K-Means." if fora else ""))
with direita:
    fig, por_uf = g.composicao_perfis(d)
    lugar = "uf" if por_uf else "regiao"
    st.markdown(f"**Os perfis em cada {'UF' if por_uf else 'região'}**")
    g.mostrar(fig)
    st.caption("Mesmas cores do mapa. Passe o mouse para ver o número de municípios.")
    if d[lugar].nunique() > 1:  # com uma UF só, a resposta seria sempre 100%
        st.markdown("**Onde está a maior parte de cada perfil**")
        linhas = []
        for perfil in c.PERFIS:
            x = d.loc[d["perfil"] == perfil, lugar].value_counts(normalize=True)
            if len(x):
                linhas.append(f"- {perfil}: {c.fmt_num(100 * x.iloc[0], 0)}% {'em' if por_uf else 'no'} {x.index[0]}")
        st.markdown("\n".join(linhas))

# ---------------------------------------------------------------- taxa por perfil
st.subheader("A taxa de internação muda entre os perfis?")
amostras = {p: x["taxa_q1"].to_numpy() for p, x in d.groupby("perfil", observed=True)}
mediana = d.groupby("perfil", observed=True)["taxa_q1"].median()
kw = c.kruskal(amostras.values())
pares = [(a, b) for i, a in enumerate(c.PERFIS) for b in c.PERFIS[i + 1:] if a in amostras and b in amostras]
comp = pd.DataFrame([{"comparação": f"{a} x {b}", "a": a, "b": b,
                      **c.mann_whitney(amostras[a], amostras[b], alternative="two-sided")} for a, b in pares])
if len(comp):
    comp["p_holm"] = c.holm(comp["p"])

if len(mediana) > 1:
    st.markdown(f"No recorte, a taxa mediana vai de **{c.fmt_num(mediana.max(), 1)}** por 100 mil ({mediana.idxmax()}) "
                f"a **{c.fmt_num(mediana.min(), 1)}** ({mediana.idxmin()}).")
else:
    st.markdown(f"No recorte, só há o perfil {mediana.index[0]}, com taxa mediana de **{c.fmt_num(mediana.iloc[0], 1)}** "
                "por 100 mil.")
linhas = []
if kw:
    linhas.append(f"Kruskal-Wallis entre os perfis: H = {c.fmt_num(kw['H'], 1)}, p {c.fmt_p(kw['p'])}, "
                  f"η²(H) = {c.fmt_num(kw['eta2'], 3)}")
if len(comp):
    cruzados = comp[comp["a"].str.startswith("Sem rede") & comp["b"].str.startswith("Com rede")]
    menos = ((cruzados["p_holm"] < 0.05) & (cruzados["r_rank_bisserial"] > 0)).sum()
    if len(cruzados) == 1:
        linhas.append("Perfis com rede x sem rede (uma comparação só): "
                      + ("os com rede internam menos" if menos else "sem diferença significativa")
                      + " (Mann-Whitney bilateral, Holm)")
    elif len(cruzados):
        linhas.append(f"Perfis com rede x sem rede: os com rede internam menos em {menos} das {len(cruzados)} "
                      "comparações (Mann-Whitney bilateral, p < 0,05 com Holm)")
    for a, b in [("Sem rede, pouca água", "Sem rede, PIB baixo"), ("Sem rede, PIB baixo", "Sem rede, PIB alto")]:
        l = comp[(comp["a"] == a) & (comp["b"] == b)]
        if len(l):
            l = l.iloc[0]
            linhas.append(f"{a} x {b}: medianas de {c.fmt_num(mediana[a], 1)} e {c.fmt_num(mediana[b], 1)}, "
                          f"p {c.fmt_p(l['p_holm'])} (Holm), r = {c.fmt_num(l['r_rank_bisserial'], 2)}")
st.markdown("\n".join(f"- {linha}" for linha in linhas))

esquerda, direita = st.columns(2, gap="medium")
with esquerda:
    st.markdown("**Taxa por perfil**")
    g.mostrar(g.grupos(d, "perfil", c.PERFIS, "taxa_q1", g.y_taxa, g.eixo_taxa,
                       "internações por 100 mil hab. (escala log)", lambda v: c.fmt_num(v, 1) + " por 100 mil",
                       lambda x: [f"esgoto {c.fmt_num(e, 0)}% · água {c.fmt_num(a, 0)}%"
                                  for e, a in zip(x["cob_esgoto_2022"], x["cob_agua_2022"])],
                       cores=pal["perfis"]))
    st.caption("Cada ponto é um município. O ponto destacado é a mediana do perfil e a barra vai do P25 ao P75.")
with direita:
    st.markdown("**Taxa mediana por perfil e região**")
    g.mostrar(g.calor_perfis(d))
    st.caption("Só as combinações com 30 municípios ou mais, como no notebook. Dentro de uma mesma região, a ordem "
               "dos perfis muda: no Sudeste, por exemplo, todos têm taxa baixa.")

# ---------------------------------------------------------------- como os perfis foram formados
st.subheader("Como os perfis foram formados")
st.caption("Resultados do notebook para o Brasil todo; não mudam com os filtros.")
esquerda, direita = st.columns([3, 2], gap="large")
with esquerda:
    g.mostrar(g.escolha_k(escolha, K))
    st.caption("O ponto maior marca o k escolhido. Na estabilidade, o agrupamento foi refeito em 50 subamostras de "
               "80% dos municípios; a faixa vai até as 5% piores.")
with direita:
    st.markdown(
        f"- **Variáveis:** esgoto, água, PIB per capita e população de 2022. PIB e população entram em log, e as "
        "quatro são padronizadas, para que nenhuma pese mais que as outras.\n"
        f"- **Por que {K} grupos:** é o número mais estável a partir de 3. Refeito em subamostras, o agrupamento quase "
        f"não muda (ARI mediano de {c.fmt_num(escolha.loc[K, 'ari_mediano'], 3)}; 1 seria idêntico).\n"
        f"- **Fronteiras difusas:** a silhueta de {c.fmt_num(escolha.loc[K, 'silhueta'], 2)} indica perfis reais, mas "
        "que se tocam: há municípios no meio do caminho entre dois perfis.\n"
        "- **Nomes:** dados por regra no código, a partir das medianas de cada perfil.\n"
        "- **Limite:** os perfis descrevem grupos, não causas. Separar o efeito de cada variável é o papel da "
        "regressão da Q2.")

with st.expander("Tabelas"):
    st.markdown("**Perfis no recorte**")
    tab = d.groupby("perfil", observed=True).agg(
        municipios=("taxa_q1", "size"), esgoto=("cob_esgoto_2022", "median"), agua=("cob_agua_2022", "median"),
        pib_per_capita=("pib_per_capita_2022", "median"), populacao=("populacao_2022", "median"),
        taxa_P25=("taxa_q1", lambda s: s.quantile(0.25)), taxa_mediana=("taxa_q1", "median"),
        taxa_P75=("taxa_q1", lambda s: s.quantile(0.75)))
    st.dataframe(tab.round(1), width="stretch")
    if len(comp):
        st.markdown("**Comparações par a par, no recorte** (Mann-Whitney bilateral, correção de Holm)")
        st.dataframe(comp[["comparação", "p", "p_holm", "r_rank_bisserial", "hodges_lehmann"]]
                     .assign(p=comp["p"].map(c.fmt_p), p_holm=comp["p_holm"].map(c.fmt_p)).round(3),
                     hide_index=True, width="stretch")
    st.markdown("**Perfis no Brasil todo (notebook)**: medianas e % dos municípios do perfil em cada região")
    st.dataframe(brasil.round(1), width="stretch")
    st.markdown("**Escolha do número de grupos (notebook)**")
    st.dataframe(escolha.round(3), width="stretch")
