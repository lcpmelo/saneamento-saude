"""Visão geral: números do recorte, mapa por município e o que as três perguntas e o K-Means mostraram."""
import pandas as pd
import streamlit as st

import comum as c
import graficos as g


def variacao(novo, antigo):
    return 100 * (novo / antigo - 1) if antigo else None


def menor(efeito):
    """Efeito relativo do modelo em texto: −0,089 vira "8,9% menor"."""
    return f"{c.fmt_num(abs(100 * efeito), 1)}% {'menor' if efeito < 0 else 'maior'}"


st.title("Saneamento e internações nos municípios brasileiros")
st.markdown(
    "Cobertura de esgoto (SNIS), internações pelo SUS por doenças de veiculação hídrica (diarreias, hepatite A e "
    "leptospirose, no SIH/DATASUS) e PIB per capita (IBGE), em 2010 e 2022. Os filtros valem para a página inteira.")
sel = c.filtros()

# ---------------------------------------------------------------- números do recorte
h22, h10 = sel["hidricas_2022"].sum(), sel["hidricas_2010"].sum()
t22, t10 = c.taxa_agregada(sel, 2022), c.taxa_agregada(sel, 2010)
cob22, cob10 = c.cobertura_ponderada(sel, 2022), c.cobertura_ponderada(sel, 2010)
sem22 = (sel["situacao_esgoto_2022"] == "sem rede").sum()
sem10 = (sel["situacao_esgoto_2010"] == "sem rede").sum()
info22 = sel["situacao_esgoto_2022"].isin(["com rede", "sem rede"]).sum()

k1, k2, k3, k4 = st.columns(4)
var_h = variacao(h22, h10)
k1.metric("Internações por doenças hídricas, 2022", c.fmt_compacto(h22), c.delta(var_h) if var_h is not None else None,
          delta_color="inverse", delta_description="desde 2010", border=True,
          help="Internações pelo SUS de moradores do recorte por diarreias e gastroenterites infecciosas (A00–A09), "
               "hepatite A (B15) e leptospirose (A27).")
var_t = variacao(t22, t10)
k2.metric("Taxa por 100 mil hab., 2022", c.fmt_num(t22, 1), c.delta(var_t) if var_t is not None else None,
          delta_color="inverse", delta_description="desde 2010", border=True,
          help="Soma das internações dividida pela soma da população do recorte.")
k3.metric("Cobertura de esgoto, 2022", c.fmt_num(cob22, 1) + "%",
          c.delta(cob22 - cob10, sufixo=" p.p.") if pd.notna(cob10) else None, delta_description="desde 2010",
          border=True, help="% da população atendida por rede coletora (IN056 do SNIS), ponderada pela população, "
                            "nos municípios com informação em cada ano. Sem rede conta como 0%.")
k4.metric("Municípios sem rede de esgoto, 2022",
          f"{c.fmt_int(sem22)} ({c.fmt_num(100 * sem22 / info22, 0) if info22 else '–'}%)",
          c.delta(sem22 - sem10, casas=0, sufixo=""), delta_color="inverse", delta_description="desde 2010", border=True,
          help="Entre os municípios com informação de esgoto no SNIS. A porcentagem é sobre esses municípios.")

# ---------------------------------------------------------------- mapa
st.subheader("Mapa por município")
var = st.segmented_control("Variável do mapa", g.VARIAVEIS_MAPA, default=g.VARIAVEIS_MAPA[0], required=True,
                           key="var_mapa", label_visibility="collapsed")
esquerda, direita = st.columns([3, 2], gap="large")
with esquerda:
    fig, nota = g.mapa(sel, var)
    st.plotly_chart(fig, config={**g.CONFIG, "scrollZoom": False})
    st.caption(nota + " Passe o mouse para ver cada município; os botões do canto aproximam o mapa.")
with direita:
    serie, titulo, fmt = g.resumo_uf(sel, var)
    g.mostrar(g.barras_uf(serie, titulo, fmt))
    with st.expander("Tabela por UF"):
        st.dataframe(serie.dropna().sort_values(ascending=False).map(fmt).rename(titulo).rename_axis("UF"),
                     width="stretch")

# ---------------------------------------------------------------- respostas
st.subheader("O que as análises mostraram")
st.caption("Resultados do notebook para o Brasil todo. As páginas de cada análise refazem as contas para o recorte.")
tudo, res = c.carregar(), c.resultados()
q1 = tudo[tudo["grupo_q1"].notna()]
med_q1 = q1.groupby("grupo_q1", observed=True)["taxa_q1"].median()
rob1 = res["q1_robustez"]
rho1 = rob1.loc[rob1["cenário"] == "Principal", "rho"].iloc[0]
m = res["q2_modelos"]
modelos = m[m["bloco"] == "modelos"]
esgoto = modelos[modelos["variável"] == "esgoto (+10 p.p.)"].set_index("modelo")["efeito"]
pib = modelos[modelos["variável"] == "PIB per capita (dobro)"].set_index("modelo")["efeito"]
efeito = {chave[:2]: v for chave, v in esgoto.items()}
p_m4 = modelos.loc[(modelos["variável"] == "esgoto (+10 p.p.)") & modelos["modelo"].str.startswith("M4"), "p"].iloc[0]
q3 = tudo[tudo["grupo_q3"].notna()]
med_q3 = q3.groupby("grupo_q3", observed=True)["var_taxa"].median()
rob3 = res["q3_robustez"]
rho3 = rob3.loc[rob3["cenário"] == "Principal", "rho"].iloc[0]
queda = variacao(c.taxa_agregada(q3, 2022), c.taxa_agregada(q3, 2010))
perfis = res["ml_perfis"].set_index("perfil")

r1, r2 = st.columns(2)
r3, r4 = st.columns(2)
with r1.container(border=True, height="stretch"):
    st.markdown("**Q1 · Municípios com menos esgoto internam mais?**")
    st.markdown(
        f"**Sim, mas a associação é fraca** (ρ = {c.fmt_num(rho1, 3)}). A taxa mediana cai de "
        f"{c.fmt_num(med_q1['sem rede'], 1)} por 100 mil nos municípios sem rede para "
        f"{c.fmt_num(med_q1['4º quartil'], 1)} no quartil com mais cobertura. Boa parte da diferença está entre "
        "regiões: dentro de cada uma, a correlação quase some.")
    st.page_link("paginas/q1_esgoto.py", label="Ver a Q1", icon=":material/arrow_forward:")
with r2.container(border=True, height="stretch"):
    st.markdown("**Q2 · É só reflexo da renda?**")
    st.markdown(
        f"**Não é só a renda, mas a relação some dentro das regiões.** Com 10 p.p. a mais de esgoto, a taxa de "
        f"internação é {menor(efeito['M1'])} sem controles e {menor(efeito['M2'])} controlando o PIB per capita, "
        f"mas só {menor(efeito['M4'])}{'' if p_m4 < 0.05 else ', sem significância,'} com região, água e "
        f"população no modelo. Com o dobro do PIB per capita, ela é {menor(pib.filter(like='M4').iloc[0])}.")
    st.page_link("paginas/q2_renda.py", label="Ver a Q2", icon=":material/arrow_forward:")
with r3.container(border=True, height="stretch"):
    st.markdown("**Q3 · Quem ampliou o esgoto viu as internações caírem mais?**")
    sem, mais = c.fmt_var(med_q3["sem ampliação"]), c.fmt_var(med_q3["4º quartil"])
    comparacao = (f"de {sem} tanto nos municípios sem ampliação quanto nos 25% que mais ampliaram" if sem == mais
                  else f"de {sem} nos municípios sem ampliação e de {mais} nos 25% que mais ampliaram")
    st.markdown(
        f"**Não** (ρ = {c.fmt_num(rho3, 3)}). A taxa caiu em quase todo o país ({c.fmt_var(queda)} no conjunto), "
        f"com ou sem ampliação do esgoto: a variação mediana foi {comparacao}.")
    st.page_link("paginas/q3_ampliacao.py", label="Ver a Q3", icon=":material/arrow_forward:")
with r4.container(border=True, height="stretch"):
    st.markdown("**ML · Que tipos de município existem?**")
    st.markdown(
        "**Cinco perfis, que quase repetem as regiões.** O K-Means agrupou os municípios por esgoto, água, PIB per "
        "capita e população. Os perfis com rede internam menos, e o pior junta falta de esgoto e de água: taxa "
        f"mediana de {c.fmt_num(perfis.loc['Sem rede, pouca água', 'taxa_mediana'], 1)} por 100 mil, contra "
        f"{c.fmt_num(perfis.loc['Com rede, cidades maiores', 'taxa_mediana'], 1)} nas cidades maiores com rede.")
    st.page_link("paginas/perfis.py", label="Ver os perfis", icon=":material/arrow_forward:")
