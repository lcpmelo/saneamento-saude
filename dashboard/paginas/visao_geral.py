"""Visão geral: mapa por município de cada variável do trabalho, com o resumo por UF ao lado."""
import streamlit as st

import comum as c
import graficos as g

st.subheader("Mapa por município")
var = st.segmented_control("Variável do mapa", g.VARIAVEIS_MAPA, default=g.VARIAVEIS_MAPA[0], required=True,
                           key="var_mapa", label_visibility="collapsed")
mun = c.carregar()
esquerda, direita = st.columns([3, 2], gap="large")
with esquerda:
    fig, nota = g.mapa(mun, var)
    st.plotly_chart(fig, config={**g.CONFIG, "scrollZoom": False})
    st.caption(nota + " Passe o mouse para ver cada município; os botões do canto aproximam o mapa.")
with direita:
    serie, titulo, fmt = g.resumo_uf(mun, var)
    g.mostrar(g.barras_uf(serie, titulo, fmt))
