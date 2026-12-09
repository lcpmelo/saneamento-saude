"""Consulta por município e tabela do recorte, para baixar."""
import pandas as pd
import streamlit as st

import comum as c


def variacao(novo, antigo):
    return 100 * (novo / antigo - 1) if pd.notna(novo) and pd.notna(antigo) and antigo else None


st.title("Consulta por município")
st.markdown("Escolha um município para ver os números de 2010 e de 2022 e onde ele fica em cada questão. A tabela "
            "mais abaixo traz todos os municípios do recorte e pode ser baixada.")
sel = c.filtros()
tudo = c.carregar()

opcoes = sel.sort_values(["municipio", "uf"])
nomes = dict(zip(opcoes["cod7"], opcoes["municipio"] + " (" + opcoes["uf"] + ")"))
escolha = st.selectbox("Município", list(nomes), format_func=nomes.get, index=None,
                       placeholder="Digite o nome do município")

if escolha is not None:
    m = tudo.set_index("cod7").loc[escolha]
    st.subheader(f"{m['municipio']} ({m['uf']})")
    st.caption(f"{m['regiao']} · {c.fmt_int(m['populacao_2022'])} hab. em 2022 · código IBGE {escolha}")

    situacao = m["situacao_esgoto_2022"]
    cobertura = (f"{c.fmt_num(m['cob_esgoto_2022'], 1)}%" if situacao == "com rede"
                 else "0% (sem rede)" if situacao == "sem rede" else "sem informação")
    mudanca_cob = (m["cob_esgoto_2022"] - m["cob_esgoto_2010"]
                   if pd.notna(m["cob_esgoto_2022"]) and pd.notna(m["cob_esgoto_2010"]) else None)
    var_pop = variacao(m["populacao_2022"], m["populacao_2010"])
    var_h = variacao(m["hidricas_2022"], m["hidricas_2010"])
    var_t = variacao(m["taxa_hidricas_2022"], m["taxa_hidricas_2010"])

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("População, 2022", c.fmt_int(m["populacao_2022"]), c.delta(var_pop) if var_pop is not None else None,
              delta_color="off", delta_description="desde 2010", border=True)
    k2.metric("Cobertura de esgoto, 2022", cobertura,
              c.delta(mudanca_cob, sufixo=" p.p.") if mudanca_cob is not None else None,
              delta_description="desde 2010", border=True)
    k3.metric("Internações por doenças hídricas, 2022", c.fmt_int(m["hidricas_2022"]),
              c.delta(var_h) if var_h is not None else None, delta_color="inverse", delta_description="desde 2010",
              border=True)
    k4.metric("Taxa por 100 mil hab., 2022", c.fmt_num(m["taxa_hidricas_2022"], 1),
              c.delta(var_t) if var_t is not None else None, delta_color="inverse", delta_description="desde 2010",
              border=True, help="Taxa bruta: internações por doenças hídricas por 100 mil habitantes.")

    indicadores = {
        "População": ("populacao", c.fmt_int),
        "Situação do esgoto": ("situacao_esgoto", str),
        "Cobertura de esgoto (%)": ("cob_esgoto", lambda v: c.fmt_num(v, 1)),
        "Cobertura de água (%)": ("cob_agua", lambda v: c.fmt_num(v, 1)),
        "Internações pelo SUS, todas as causas": ("internacoes", c.fmt_int),
        "Internações por doenças hídricas": ("hidricas", c.fmt_int),
        "Taxa por 100 mil hab. (bruta)": ("taxa_hidricas", lambda v: c.fmt_num(v, 1)),
        "PIB per capita (R$ correntes)": ("pib_per_capita", c.fmt_int),
    }
    st.table(pd.DataFrame({str(ano): [fmt(m[f"{coluna}_{ano}"]) if pd.notna(m[f"{coluna}_{ano}"]) else "–"
                                      for coluna, fmt in indicadores.values()] for ano in (2010, 2022)},
                          index=list(indicadores)))

    q1 = tudo[tudo["grupo_q1"].notna()]
    if pd.notna(m["grupo_q1"]):
        outros = q1[q1["cod7"] != escolha]
        acima_br = 100 * (outros["taxa_eb_q1"] < m["taxa_eb_q1"]).mean()
        da_uf = outros.loc[outros["uf"] == m["uf"], "taxa_eb_q1"]
        na_uf = (f" e de {c.fmt_num(100 * (da_uf < m['taxa_eb_q1']).mean(), 0)}% dos de {m['uf']}"
                 if len(da_uf) >= 5 else "")
        st.markdown(f"**Na Q1 (2022):** grupo de cobertura **{m['grupo_q1']}**. Taxa suavizada de "
                    f"{c.fmt_num(m['taxa_eb_q1'], 1)} por 100 mil hab., maior que a de {c.fmt_num(acima_br, 0)}% dos "
                    f"outros municípios do Brasil{na_uf}.")
    else:
        st.markdown("**Na Q1:** fora da análise, por não ter informação de esgoto no SNIS em 2022.")
    if pd.notna(m["grupo_q3"]):
        st.markdown(f"**Na Q3 (2010 a 2022):** grupo **{m['grupo_q3']}** ({c.fmt_pp(m['delta_esgoto'])} de "
                    f"cobertura). A taxa suavizada foi de {c.fmt_num(m['taxa_eb_2010_q3'], 1)} para "
                    f"{c.fmt_num(m['taxa_eb_2022_q3'], 1)} por 100 mil hab. ({c.fmt_var(m['var_taxa'])}); a variação "
                    f"mediana no Brasil foi de {c.fmt_var(tudo['var_taxa'].median())}.")
    else:
        st.markdown("**Na Q3:** fora da análise, por não ter informação de esgoto em 2010 ou em 2022 (ou por ter sido "
                    "criado depois de 2010).")
    if pd.notna(m["perfil"]):
        do_perfil = tudo[tudo["perfil"] == m["perfil"]]
        st.markdown(f"**No K-Means (2022):** perfil **{m['perfil']}**, com outros {c.fmt_int(len(do_perfil) - 1)} "
                    f"municípios. A taxa mediana do perfil é de {c.fmt_num(do_perfil['taxa_q1'].median(), 1)} por 100 "
                    "mil hab.")
    else:
        st.markdown("**No K-Means:** fora do agrupamento, por não ter informação de esgoto no SNIS em 2022.")
    st.caption("A taxa suavizada puxa a dos municípios pequenos para a média do país. Ela difere um pouco entre a Q1 "
               "e a Q3 porque cada análise suaviza com o seu conjunto de municípios.")

# ---------------------------------------------------------------- tabela do recorte
st.subheader("Municípios do recorte")
colunas = {
    "municipio": "Município", "uf": "UF", "regiao": "Região", "populacao_2022": "População 2022",
    "situacao_esgoto_2022": "Esgoto 2022", "cob_esgoto_2010": "Cobertura de esgoto 2010 (%)",
    "cob_esgoto_2022": "Cobertura de esgoto 2022 (%)", "hidricas_2010": "Internações hídricas 2010",
    "hidricas_2022": "Internações hídricas 2022", "taxa_hidricas_2010": "Taxa 2010 (por 100 mil)",
    "taxa_hidricas_2022": "Taxa 2022 (por 100 mil)", "pib_per_capita_2022": "PIB per capita 2022 (R$)",
    "grupo_q1": "Grupo na Q1", "grupo_q3": "Grupo na Q3", "var_taxa": "Variação da taxa suavizada (%)",
    "perfil": "Perfil (K-Means)",
    "cod7": "Código IBGE",
}
tabela = sel[list(colunas)].rename(columns=colunas).sort_values(["UF", "Município"]).round(1)
numericas = [nome for nome in tabela.columns if pd.api.types.is_numeric_dtype(tabela[nome]) and nome != "Código IBGE"]
st.dataframe(tabela, hide_index=True, height=440, width="stretch",
             column_config={**{nome: st.column_config.NumberColumn(format="localized") for nome in numericas},
                            "Código IBGE": st.column_config.NumberColumn(format="plain")})
st.download_button("Baixar a tabela (CSV)", tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                   file_name="municipios_recorte.csv", mime="text/csv", icon=":material/download:",
                   help="Separado por ponto e vírgula, com vírgula decimal: abre direto no Excel em português.")
