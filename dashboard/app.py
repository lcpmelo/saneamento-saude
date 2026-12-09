"""Dashboard do trabalho final: saneamento básico e internações por doenças de veiculação hídrica.

Da raiz do projeto:

    pip install -r dashboard/requirements.txt
    streamlit run dashboard/app.py

Lê as tabelas que o trabalho_final.ipynb grava em saidas/ e as malhas do IBGE em dashboard/malhas/.
"""
import streamlit as st

st.set_page_config(page_title="Saneamento e saúde nos municípios", page_icon=":material/water_drop:", layout="wide")

pagina = st.navigation([
    st.Page("paginas/visao_geral.py", title="Visão geral", icon=":material/map:", default=True),
    st.Page("paginas/q1_esgoto.py", title="Q1 · Esgoto e internações", icon=":material/water_drop:"),
    st.Page("paginas/q2_renda.py", title="Q2 · Renda", icon=":material/payments:"),
    st.Page("paginas/q3_ampliacao.py", title="Q3 · Ampliação 2010–2022", icon=":material/trending_down:"),
    st.Page("paginas/perfis.py", title="ML · Perfis de município", icon=":material/scatter_plot:"),
    st.Page("paginas/municipios.py", title="Municípios", icon=":material/search:"),
    st.Page("paginas/sobre.py", title="Sobre os dados", icon=":material/info:"),
], position="top")
pagina.run()
