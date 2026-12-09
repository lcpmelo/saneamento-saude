"""Dados, filtros e estatísticas do dashboard.

As tabelas vêm de saidas/, gravadas pelo trabalho_final.ipynb. As estatísticas refeitas aqui para o
recorte escolhido (Spearman com IC95% por bootstrap, Kruskal-Wallis, Mann-Whitney com correção de Holm)
seguem as funções e a semente do notebook: sem filtro, os números são os do relatório.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats

PASTA = Path(__file__).resolve().parent
SAIDAS = PASTA.parent / "saidas"
MALHAS = PASTA / "malhas"

N_BOOT, SEED = 2000, 42  # como no notebook
REGIOES = ["Norte", "Nordeste", "Sudeste", "Sul", "Centro-Oeste"]
PORTES = {"até 5 mil": 0, "5 a 10 mil": 5_000, "10 a 20 mil": 10_000, "20 a 50 mil": 20_000,
          "50 a 100 mil": 50_000, "100 mil ou mais": 100_000}
GRUPOS_Q1 = ["sem rede", "1º quartil", "2º quartil", "3º quartil", "4º quartil"]
GRUPOS_Q3 = ["sem ampliação", "1º quartil", "2º quartil", "3º quartil", "4º quartil"]
FAIXAS_PIB = ["1º quartil", "2º quartil", "3º quartil", "4º quartil"]  # do mais pobre ao mais rico
PERFIS = ["Sem rede, pouca água", "Sem rede, PIB baixo", "Sem rede, PIB alto", "Com rede, cidades pequenas",
          "Com rede, cidades maiores"]  # K-Means da seção 7, na ordem do notebook
FILTROS = ["f_regiao", "f_uf", "f_porte"]


# ---------------------------------------------------------------- formatos (os do notebook, com o "−" tipográfico)

def fmt_num(x, casas=1):  # 1.234,5
    if x is None or pd.isna(x):
        return "–"
    return f"{x:,.{casas}f}".replace(",", "#").replace(".", ",").replace("#", ".").replace("-", "−")


def fmt_int(x):
    return fmt_num(x, 0)


def fmt_p(p):
    return "< 0,001" if p < 0.001 else f"= {fmt_num(p, 3)}"


def fmt_var(v, casas=1):  # variação em %: −79,2% ou +12,0%
    return ("+" if v > 0 else "") + fmt_num(v, casas) + "%"


def fmt_pp(v, casas=1):  # diferença em pontos percentuais
    return ("+" if v > 0 else "") + fmt_num(v, casas) + " p.p."


def fmt_compacto(x):  # 142.286 -> 142,3 mil
    if abs(x) >= 1e6:
        return fmt_num(x / 1e6, 1) + " mi"
    if abs(x) >= 1e4:
        return fmt_num(x / 1e3, 1) + " mil"
    return fmt_int(x)


def fmt_reais(x):  # 26.271 -> R$ 26,3 mil
    return "R$ " + (fmt_num(x / 1e3, 1) + " mil" if abs(x) >= 1e3 else fmt_int(x))


def delta(v, casas=1, sufixo="%"):
    """Texto do delta do st.metric. O sinal fica em ASCII porque é ele que decide a seta e a cor."""
    sinal = "+" if v > 0 else "-" if v < 0 else ""
    return sinal + fmt_num(abs(v), casas) + sufixo


# ---------------------------------------------------------------- dados

@st.cache_data(show_spinner="Carregando as tabelas do notebook…")
def carregar():
    """Uma linha por município (limites de 2022), com 2010, 2022 e as variáveis das três questões e do K-Means."""
    base = pd.read_csv(SAIDAS / "base_municipios_2010_2022.csv", encoding="utf-8-sig", float_precision="round_trip")
    q1 = pd.read_csv(SAIDAS / "q1_municipios_2022.csv", encoding="utf-8-sig", float_precision="round_trip").set_index("cod7")
    q3 = pd.read_csv(SAIDAS / "q3_municipios.csv", encoding="utf-8-sig", float_precision="round_trip").set_index("cod7")
    km = pd.read_csv(SAIDAS / "ml_perfis_municipios_2022.csv", encoding="utf-8-sig",
                     float_precision="round_trip").set_index("cod7")

    por_ano = ["populacao", "internacoes", "hidricas", "taxa_hidricas", "situacao_esgoto", "cob_esgoto",
               "cob_agua", "pib_per_capita"]
    b22 = base[base["ano"] == 2022].set_index("cod7")
    b10 = base[base["ano"] == 2010].set_index("cod7")
    mun = b22[["cod6", "municipio", "uf", "regiao"]].join(b22[por_ano].add_suffix("_2022")).join(
        b10[por_ano].add_suffix("_2010"))  # os 5 municípios criados depois de 2010 ficam sem 2010

    # Q1 e Q2: 5.421 municípios com informação de esgoto em 2022
    mun["taxa_q1"] = q1["taxa"]  # taxa bruta de 2022, a da análise principal
    mun["taxa_eb_q1"] = q1["taxa_eb"]  # taxa suavizada por Bayes empírico (só para mostrar)
    mun["pct_hidricas_2022"] = q1["pct_hidricas"]
    mun["grupo_q1"] = pd.Categorical(q1["grupo"].reindex(mun.index), categories=GRUPOS_Q1, ordered=True)
    na_q1 = mun["grupo_q1"].notna()
    faixa = pd.qcut(mun.loc[na_q1, "pib_per_capita_2022"], 4, labels=FAIXAS_PIB)  # quartis nacionais, como na Q2
    mun["faixa_pib"] = pd.Categorical(faixa.reindex(mun.index), categories=FAIXAS_PIB, ordered=True)

    # Q3: 4.886 municípios com informação de esgoto em 2010 e em 2022
    for coluna in ["delta_esgoto", "delta_agua", "var_taxa", "var_outras", "mudanca_limite"]:
        mun[coluna] = q3[coluna]
    mun["taxa_eb_2010_q3"] = q3["taxa_eb_2010"]
    mun["taxa_eb_2022_q3"] = q3["taxa_eb_2022"]
    mun["porte_2010"] = q3["porte"]
    mun["grupo_q3"] = pd.Categorical(q3["grupo"].reindex(mun.index), categories=GRUPOS_Q3, ordered=True)
    mun["transicao"] = (mun["situacao_esgoto_2010"] + " → " + mun["situacao_esgoto_2022"]).where(mun["grupo_q3"].notna())

    # K-Means: perfil de 2022 dos municípios da Q1 com todas as variáveis do agrupamento
    mun["perfil"] = pd.Categorical(km["perfil"].reindex(mun.index), categories=PERFIS, ordered=True)
    assert set(km["perfil"]) == set(PERFIS), "os perfis do notebook mudaram: atualize comum.PERFIS"
    assert np.allclose(km["taxa"], mun.loc[km.index, "taxa_q1"]), "a taxa do K-Means deveria ser a da Q1"

    mun["porte"] = pd.cut(mun["populacao_2022"], bins=[*PORTES.values(), np.inf], labels=list(PORTES), right=False)
    mun["cod_uf"] = mun.index // 100_000
    assert len(mun) == 5570 and na_q1.sum() == len(q1) and mun["grupo_q3"].notna().sum() == len(q3)
    assert mun["perfil"].notna().sum() == len(km)
    return mun.reset_index()


@st.cache_data
def resultados():
    """Tabelas de resultados do notebook (Brasil todo): não mudam com os filtros."""
    def ler(nome):
        return pd.read_csv(SAIDAS / nome, encoding="utf-8-sig", float_precision="round_trip")

    return {"q1_robustez": ler("q1_robustez.csv"), "q2_modelos": ler("q2_modelos.csv"),
            "q3_robustez": ler("q3_robustez.csv"), "ml_perfis": ler("ml_perfis.csv"),
            "ml_escolha_k": ler("ml_escolha_k.csv")}


@st.cache_resource
def malhas():
    """Feições do mapa por código IBGE: municípios (7 dígitos) e UFs (2 dígitos). Não alterar."""
    municipios = json.loads((MALHAS / "municipios.json").read_text(encoding="utf-8"))
    ufs = json.loads((MALHAS / "ufs.json").read_text(encoding="utf-8"))
    return ({f["id"]: f for f in municipios["features"]}, {f["id"]: f for f in ufs["features"]})


# ---------------------------------------------------------------- filtros

def _guardar(chave):  # o valor de um widget some quando a página muda; esta cópia não
    st.session_state["_" + chave] = st.session_state[chave]


def _limpar():
    for chave in FILTROS:
        st.session_state[chave] = st.session_state["_" + chave] = []


def filtros():
    """Linha de filtros do topo da página. Devolve os municípios do recorte."""
    mun = carregar()
    for chave in FILTROS:
        st.session_state[chave] = st.session_state.get("_" + chave, [])

    c1, c2, c3, c4 = st.columns([3, 4, 3.4, 1.2], vertical_alignment="bottom")
    regioes = c1.multiselect("Região", REGIOES, key="f_regiao", on_change=_guardar, args=("f_regiao",),
                             placeholder="Todas")
    ufs_validas = sorted(mun.loc[mun["regiao"].isin(regioes or REGIOES), "uf"].unique())
    st.session_state["f_uf"] = st.session_state["_f_uf"] = [u for u in st.session_state["f_uf"] if u in ufs_validas]
    ufs = c2.multiselect("UF", ufs_validas, key="f_uf", on_change=_guardar, args=("f_uf",), placeholder="Todas")
    portes = c3.multiselect("Porte (população de 2022)", list(PORTES), key="f_porte", on_change=_guardar,
                            args=("f_porte",), placeholder="Todos")
    c4.button("Limpar", on_click=_limpar, disabled=not (regioes or ufs or portes), icon=":material/filter_alt_off:",
              width="stretch")

    manter = pd.Series(True, index=mun.index)
    if regioes:
        manter &= mun["regiao"].isin(regioes)
    if ufs:
        manter &= mun["uf"].isin(ufs)
    if portes:
        manter &= mun["porte"].isin(portes)
    sel = mun[manter]

    nome = ", ".join(ufs) if ufs else ", ".join(regioes) if regioes else "Brasil"
    if portes:
        nome += " · " + ", ".join(portes) + " hab."
    st.caption(f"Recorte: **{nome}** · {fmt_int(len(sel))} de {fmt_int(len(mun))} municípios")
    return sel


# ---------------------------------------------------------------- estatísticas (as do notebook)

@st.cache_data(show_spinner="Calculando o IC95% por bootstrap (2.000 reamostras)…")
def spearman_ic(x, y, n_boot=N_BOOT, seed=SEED):
    """ρ de Spearman, p-valor bilateral e IC95% por bootstrap percentil.

    As reamostras saem do mesmo gerador e na mesma ordem que no notebook; só o cálculo de cada ρ é
    vetorizado (postos médios e correlação de Pearson dos postos, que é o que o spearmanr faz)."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    ok = ~(np.isnan(x) | np.isnan(y))
    x, y = x[ok], y[ok]
    n = len(x)
    if n < 10 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return None
    rho, p = stats.spearmanr(x, y)
    rng = np.random.default_rng(seed)
    boot = np.empty(n_boot)
    lote = 100
    with np.errstate(invalid="ignore", divide="ignore"):
        for inicio in range(0, n_boot, lote):
            i = np.stack([rng.integers(0, n, n) for _ in range(min(lote, n_boot - inicio))])  # reamostra municípios
            px, py = stats.rankdata(x[i], axis=1), stats.rankdata(y[i], axis=1)
            px -= px.mean(axis=1, keepdims=True)
            py -= py.mean(axis=1, keepdims=True)
            boot[inicio:inicio + len(i)] = (px * py).sum(axis=1) / np.sqrt((px * px).sum(axis=1) * (py * py).sum(axis=1))
    ic_inf, ic_sup = np.nanpercentile(boot, [2.5, 97.5])
    return {"n": n, "rho": float(rho), "ic_inf": float(ic_inf), "ic_sup": float(ic_sup), "p": float(p)}


def mann_whitney(a, b, alternative="greater"):
    """U, p-valor e tamanhos de efeito da amostra a contra a amostra b."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    u, p = stats.mannwhitneyu(a, b, alternative=alternative)
    ps = u / (len(a) * len(b))  # P(A > B) + 0,5·P(A = B)
    return {"U": u, "p": p, "prob_superioridade": ps, "r_rank_bisserial": 2 * ps - 1,
            "hodges_lehmann": np.median(np.subtract.outer(a, b))}


def holm(pvalores):
    """Correção de Holm-Bonferroni para comparações múltiplas."""
    p = np.asarray(pvalores, dtype=float)
    m, ajustado, acumulado = len(p), np.empty(len(p)), 0.0
    for k, i in enumerate(np.argsort(p)):
        acumulado = max(acumulado, (m - k) * p[i])
        ajustado[i] = min(acumulado, 1.0)
    return ajustado


def kruskal(amostras):
    """H, p-valor e η²(H) do Kruskal-Wallis entre os grupos com dados."""
    amostras = [np.asarray(a, dtype=float) for a in amostras if len(a)]
    n, k = sum(map(len, amostras)), len(amostras)
    if k < 2 or n <= k:
        return None
    try:
        h, p = stats.kruskal(*amostras)
    except ValueError:  # todos os valores iguais
        return None
    return {"H": h, "p": p, "eta2": (h - k + 1) / (n - k)}


def comparacoes(amostras, pares):
    """Mann-Whitney unilateral (o primeiro grupo tem valores maiores) com Holm, como nas respostas do notebook."""
    linhas = [{"comparação": f"{a} > {b}", **mann_whitney(amostras[a], amostras[b])}
              for a, b in pares if len(amostras.get(a, [])) and len(amostras.get(b, []))]
    tabela = pd.DataFrame(linhas)
    if len(tabela):
        tabela["p_holm"] = holm(tabela["p"])
    return tabela


def taxa_agregada(d, ano):
    """Internações por 100 mil hab. do conjunto: soma das internações sobre soma da população."""
    ok = d[f"populacao_{ano}"].notna()
    return d.loc[ok, f"hidricas_{ano}"].sum() / d.loc[ok, f"populacao_{ano}"].sum() * 1e5


def cobertura_ponderada(d, ano):
    """Cobertura de esgoto do conjunto (% da população), nos municípios com informação no ano."""
    ok = d[f"cob_esgoto_{ano}"].notna()
    pop = d.loc[ok, f"populacao_{ano}"]
    return (d.loc[ok, f"cob_esgoto_{ano}"] * pop).sum() / pop.sum() if pop.sum() else np.nan
