"""Q2: a relação entre esgoto e internação continua quando se controla pela renda do município?"""
import streamlit as st
from scipy import stats

import comum as c
import graficos as g

st.title("A relação é só reflexo da renda?")
st.markdown(
    "**Questão 2.** Municípios mais pobres têm menos esgoto e podem internar mais por diarreia por outros motivos, "
    "como nutrição, atenção básica e moradia. Se for isso, a renda confunde a relação da Q1. Aqui comparamos "
    "municípios de renda parecida, com a renda medida pelo PIB per capita de 2022.")
sel = c.filtros()
tudo, res = c.carregar(), c.resultados()

with st.container(border=True):
    st.markdown(
        "**Resposta do relatório (Brasil todo):** a relação não é só reflexo da pobreza, mas também não se sustenta "
        "quando se comparam municípios da mesma região. Controlando pelo PIB per capita, o efeito do esgoto quase não "
        "muda. Com região, água e população no modelo, ele desaparece. A renda tem efeito próprio e estável: o dobro "
        "do PIB per capita vem com cerca de 18% menos internação.")

d = sel[sel["grupo_q1"].notna()]
if len(d) < 20:
    st.info("O recorte tem menos de 20 municípios com informação de esgoto em 2022. Amplie os filtros.")
    st.stop()

# ---------------------------------------------------------------- tabela cruzada no recorte
st.subheader("Renda e esgoto lado a lado, no recorte")
limites = tudo[tudo["grupo_q1"].notna()].groupby("faixa_pib", observed=True)["pib_per_capita_2022"].agg(["min", "max"])
esquerda, direita = st.columns([3, 1.3], gap="large")
with esquerda:
    g.mostrar(g.mapa_de_calor(d, limites))
with direita:
    rho_pib_esgoto = stats.spearmanr(d["pib_per_capita_2022"], d["cob_esgoto_2022"]).statistic
    rho_pib_taxa = stats.spearmanr(d["pib_per_capita_2022"], d["taxa_q1"]).statistic
    st.metric("ρ de Spearman, PIB per capita × esgoto", c.fmt_num(rho_pib_esgoto, 3), border=True,
              help="Positivo: municípios mais ricos têm mais cobertura de esgoto.")
    st.metric("ρ de Spearman, PIB per capita × taxa", c.fmt_num(rho_pib_taxa, 3), border=True,
              help="Negativo: municípios mais ricos internam menos por doenças hídricas.")
    st.markdown("Para ver o efeito do esgoto sem o da renda, leia cada **linha** do quadro: nela, os municípios "
                "têm PIB per capita parecido e só a cobertura de esgoto muda.")
st.caption("Cada célula mostra a taxa mediana de internação (por 100 mil hab., 2022) e o número de municípios. Os "
           "quartis de PIB per capita e os grupos de esgoto usam os cortes do Brasil todo; célula com menos de 5 "
           "municípios fica sem cor.")

# ---------------------------------------------------------------- modelos (notebook)
st.subheader("Regressão binomial negativa")
st.caption(
    "Resultados do notebook para o Brasil todo; não mudam com os filtros. Cada ponto é a variação estimada na taxa de "
    "internação para +10 p.p. de cobertura de esgoto ou para o dobro do PIB per capita, com IC95% e erros agrupados "
    "por UF. Os modelos acrescentam controles um a um; o principal é o M4.")
g.mostrar(g.floresta_q2(res["q2_modelos"]))

with st.expander("Tabelas"):
    tab = res["q2_modelos"].copy()
    for coluna in ["efeito", "ic_inf", "ic_sup"]:
        tab[coluna] = (100 * tab[coluna]).map(c.fmt_var)
    tab["p"] = tab["p"].map(c.fmt_p)
    st.dataframe(tab, hide_index=True, width="stretch")
    st.markdown("**Taxa mediana por quartil de PIB per capita e grupo de esgoto, no recorte**")
    cruzada = d.pivot_table(index="faixa_pib", columns="grupo_q1", values="taxa_q1", aggfunc="median",
                            observed=False).round(1)
    st.dataframe(cruzada.rename_axis(index="PIB per capita", columns="esgoto"), width="stretch")
