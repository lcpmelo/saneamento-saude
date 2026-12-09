"""Paleta e gráficos (Plotly) do dashboard, nas cores das figuras do notebook.

As cores dos dados acompanham o tema do Streamlit (claro ou escuro); textos, eixos e grades seguem o
tema do próprio app. Cada função devolve uma figura para mostrar().
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import comum as c

PALETAS = {
    "light": {"azul": "#257de0", "laranja": "#f47230", "vermelho": "#ec4647", "tinta": "#191919",
              "tinta2": "#666666", "eixo": "#c2c2c2", "superficie": "#ffffff", "neutro": "#efefef",
              "quartis": ["#84b9f3", "#519ced", "#2370cd", "#0f4a96"],  # 1º quartil (claro) ao 4º (escuro)
              "sequencial": ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"],
              "perfis": ["#7d3924", "#f8682f", "#e3ae28", "#338ced", "#1757ac"]},
    "dark": {"azul": "#338ced", "laranja": "#e76624", "vermelho": "#eb6263", "tinta": "#efefef",
             "tinta2": "#9c9c9c", "eixo": "#474747", "superficie": "#171614", "neutro": "#383838",
             "quartis": ["#1757ac", "#257de0", "#519ced", "#9dc8f7"],  # no fundo escuro, mais = mais claro
             "sequencial": ["#0e3d7e", "#1757ac", "#2370cd", "#338ced", "#6aabf1", "#9dc8f7", "#cce3fd"],
             "perfis": ["#8c482c", "#dc4d04", "#c69612", "#519ced", "#1b64be"]},
}
# "perfis": as cores dos perfis do K-Means, na ordem de comum.PERFIS. Tons quentes para os três sem rede (tijolo,
# laranja e âmbar) e azuis para os dois com rede. Num mapa todas as cores se encostam, então cada par foi conferido
# com o validador de paletas da skill dataviz (diferença de cor >= 15 na visão normal e >= 8 com daltonismo).
TRANSPARENTE = [[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]]
CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"],
          "toImageButtonOptions": {"format": "png", "scale": 2}}


def paleta():
    """Cores do tema ativo; claro enquanto o Streamlit não informa o tema."""
    try:
        tipo = st.context.theme.type
    except Exception:
        tipo = None
    return PALETAS["dark" if tipo == "dark" else "light"]


def mostrar(fig, **kwargs):
    st.plotly_chart(fig, config=CONFIG, **kwargs)


def rgba(hexa, alfa):
    r, g, b = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alfa})"


def _rgb(hexa):
    return np.array([int(hexa[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)


def _luminancia(rgb):
    canal = rgb / 255
    canal = np.where(canal <= 0.03928, canal / 12.92, ((canal + 0.055) / 1.055) ** 2.4)
    return 0.2126 * canal[0] + 0.7152 * canal[1] + 0.0722 * canal[2]


def texto_sobre(escala, t):
    """Branco ou quase preto, o que tiver mais contraste com a cor da escala na posição t (0 a 1)."""
    posicoes = [p for p, _ in escala]
    k = min(max(np.searchsorted(posicoes, t, side="right") - 1, 0), len(escala) - 2)
    (p0, c0), (p1, c1) = escala[k], escala[k + 1]
    cor = _rgb(c0) + (_rgb(c1) - _rgb(c0)) * ((t - p0) / (p1 - p0) if p1 > p0 else 0)
    lum = _luminancia(cor)
    return "#ffffff" if (1.05 / (lum + 0.05)) >= ((lum + 0.05) / (0.0047 + 0.05)) else "#0b0b0b"


def texto_em(cor):
    """Branco ou quase preto, o que tiver mais contraste com a cor."""
    return texto_sobre([[0, cor], [1, cor]], 0)


def _layout(fig, altura, legenda=True, **kwargs):
    """Altura, separadores do português, hover e legenda no alto; kwargs substitui qualquer um deles."""
    pal = paleta()
    opcoes = dict(
        height=altura, separators=",.", margin=dict(l=8, r=8, t=8, b=8), showlegend=legenda,
        hoverlabel=dict(bgcolor=pal["superficie"], bordercolor=pal["eixo"], font=dict(color=pal["tinta"])),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0, title_text=""))
    fig.update_layout(**{**opcoes, **kwargs})
    return fig


# ---------------------------------------------------------------- escalas dos eixos (as do notebook)

MARCAS_TAXA = [0, 1, 10, 100, 1_000, 10_000]
MARCAS_VAR = [-99.9, -99, -90, -50, 0, 100, 900]


def y_taxa(v):
    """Taxa por 100 mil numa escala log que também mostra o zero, como o symlog do notebook."""
    return np.log10(1 + np.asarray(v, dtype=float))


def y_var(v):
    """Variação em %, na escala log da razão entre as taxas de 2022 e de 2010."""
    return np.log10(1 + np.asarray(v, dtype=float) / 100)


def eixo_taxa(fig, **kwargs):
    fig.update_yaxes(tickvals=y_taxa(MARCAS_TAXA), ticktext=[c.fmt_int(m) for m in MARCAS_TAXA], **kwargs)


def eixo_var(fig, eixo="y", marcas=MARCAS_VAR, **kwargs):
    atualizar = fig.update_yaxes if eixo == "y" else fig.update_xaxes
    atualizar(tickvals=y_var(marcas), ticktext=[c.fmt_var(m, 0 if float(m).is_integer() else 1) for m in marcas],
              **kwargs)


# ---------------------------------------------------------------- mapa

VARIAVEIS_MAPA = ["Cobertura de esgoto, 2022", "Internações por doenças hídricas, 2022",
                  "Ampliação do esgoto, 2010–2022", "Variação das internações, 2010–2022", "PIB per capita, 2022"]


def _escala(cores):
    return [[i / (len(cores) - 1), cor] for i, cor in enumerate(cores)]


def _variavel_mapa(var, d, pal):
    """Valor de cada município, posição na escala de cor e textos da legenda e do hover."""
    fora_q3 = "fora da Q3: sem informação de esgoto em 2010 ou em 2022"
    if var == VARIAVEIS_MAPA[0]:
        v = d["cob_esgoto_2022"]
        return dict(valor=v, z=v, zmin=0, zmax=100, escala=_escala(pal["sequencial"]),
                    marcas=[0, 25, 50, 75, 100], rotulos=["0%", "25%", "50%", "75%", "100%"],
                    titulo="% da população<br>atendida (IN056)",
                    hover=[f"Cobertura de esgoto: {c.fmt_num(x, 1)}%" + (" (sem rede)" if s == "sem rede" else "")
                           for x, s in zip(v, d["situacao_esgoto_2022"])],
                    fora="sem informação de esgoto no SNIS em 2022",
                    nota="Municípios sem rede de esgoto aparecem com 0%, como nas análises.")
    if var == VARIAVEIS_MAPA[1]:
        v = d["taxa_eb_q1"]
        marcas = [1, 3, 10, 30, 100, 300, 1000]
        return dict(valor=v, z=np.log10(v.clip(1, 1000)), zmin=0, zmax=3, escala=_escala(pal["sequencial"]),
                    marcas=np.log10(marcas), rotulos=["≤ 1", "3", "10", "30", "100", "300", "≥ 1.000"],
                    titulo="por 100 mil hab.<br>(escala log)",
                    hover=[f"Taxa suavizada: {c.fmt_num(x, 1)} por 100 mil hab.<br>Internações em 2022: {c.fmt_int(h)}"
                           for x, h in zip(v, d["hidricas_2022"])],
                    fora="fora da análise: sem informação de esgoto em 2022",
                    nota="Taxa suavizada por Bayes empírico, que puxa os municípios pequenos para a média do país "
                         "e evita que poucas internações pintem o mapa.")
    if var == VARIAVEIS_MAPA[2]:
        v = d["delta_esgoto"]
        return dict(valor=v, z=v.clip(-60, 60), zmin=-60, zmax=60,
                    escala=[[0, pal["vermelho"]], [0.5, pal["neutro"]], [1, pal["azul"]]],
                    marcas=[-60, -30, 0, 30, 60], rotulos=["≤ −60", "−30", "0", "+30", "≥ +60"],
                    titulo="pontos<br>percentuais",
                    hover=[f"Cobertura de esgoto: {c.fmt_num(a, 1)}% → {c.fmt_num(b, 1)}% ({c.fmt_pp(x)})"
                           for x, a, b in zip(v, d["cob_esgoto_2010"], d["cob_esgoto_2022"])],
                    fora=fora_q3,
                    nota="Azul: a cobertura aumentou; vermelho: diminuiu. A mudança mistura obra nova com mudança de "
                         "registro no SNIS.")
    if var == VARIAVEIS_MAPA[3]:
        v = d["var_taxa"]
        marcas = [-95, -90, -50, 0, 100, 900]
        return dict(valor=v, z=np.clip(y_var(v), -1.5, 1.5), zmin=-1.5, zmax=1.5,
                    escala=[[0, pal["azul"]], [0.5, pal["neutro"]], [1, pal["vermelho"]]],
                    marcas=y_var(marcas), rotulos=[c.fmt_var(m, 0) for m in marcas],
                    titulo="variação da taxa<br>(escala log)",
                    hover=[f"Taxa suavizada: {c.fmt_num(a, 1)} → {c.fmt_num(b, 1)} por 100 mil ({c.fmt_var(x)})"
                           for x, a, b in zip(v, d["taxa_eb_2010_q3"], d["taxa_eb_2022_q3"])],
                    fora=fora_q3,
                    nota="Azul: a taxa caiu; vermelho: subiu. A taxa caiu em quase todo o país, com ou sem ampliação "
                         "do esgoto.")
    v = d["pib_per_capita_2022"]
    marcas = [10_000, 20_000, 50_000, 100_000]
    return dict(valor=v, z=np.log10(v.clip(8_000, 150_000)), zmin=np.log10(8_000), zmax=np.log10(150_000),
                escala=_escala(pal["sequencial"]), marcas=np.log10(marcas),
                rotulos=["R$ 10 mil", "R$ 20 mil", "R$ 50 mil", "R$ 100 mil"], titulo="R$ por habitante<br>(escala log)",
                hover=[f"PIB per capita: R$ {c.fmt_int(x)}" for x in v], fora="sem PIB",
                nota="PIB a preços correntes de 2022. Municípios com refinarias, mineração ou usinas têm PIB per capita "
                     "alto sem que a população seja rica.")


def mapa(d, var):
    """Coroplético por município, com o contorno das UFs. Devolve a figura e a nota de leitura."""
    pal = paleta()
    feicoes_mun, feicoes_uf = c.malhas()
    v = _variavel_mapa(var, d, pal)
    tem = v["valor"].notna().to_numpy()
    fig = go.Figure()

    def colecao(codigos, feicoes):
        return {"type": "FeatureCollection", "features": [feicoes[str(k)] for k in codigos]}

    sem = d[~tem]
    if len(sem):  # municípios sem o dado: só o contorno, para não confundir com o cinza do meio da escala
        fig.add_trace(go.Choropleth(
            geojson=colecao(sem["cod7"], feicoes_mun), locations=sem["cod7"].astype(str), z=np.zeros(len(sem)),
            colorscale=TRANSPARENTE, showscale=False, marker=dict(line=dict(color=pal["eixo"], width=0.4)),
            customdata=np.column_stack([sem["municipio"], sem["uf"]]), name="sem informação",
            hovertemplate=f"<b>%{{customdata[0]}} (%{{customdata[1]}})</b><br>{v['fora']}<extra></extra>"))

    com = d[tem]
    fig.add_trace(go.Choropleth(
        geojson=colecao(com["cod7"], feicoes_mun), locations=com["cod7"].astype(str),
        z=np.asarray(v["z"], dtype=float)[tem], zmin=v["zmin"], zmax=v["zmax"], colorscale=v["escala"],
        marker=dict(line=dict(color=pal["superficie"], width=0.1)),
        colorbar=dict(title=dict(text=v["titulo"], side="top"), thickness=12, len=0.7, outlinewidth=0,
                      tickvals=v["marcas"], ticktext=v["rotulos"], x=1.0, xanchor="left"),
        customdata=np.column_stack([com["municipio"], com["uf"], np.asarray(v["hover"], dtype=object)[tem]]),
        hovertemplate="<b>%{customdata[0]} (%{customdata[1]})</b><br>%{customdata[2]}<extra></extra>"))

    ufs = sorted(d["cod_uf"].astype(str).unique())
    fig.add_trace(go.Choropleth(
        geojson=colecao(ufs, feicoes_uf), locations=ufs, z=np.zeros(len(ufs)), colorscale=TRANSPARENTE,
        showscale=False, marker=dict(line=dict(color=pal["tinta2"], width=0.8)), hoverinfo="skip"))

    fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)", projection_type="mercator")
    _layout(fig, 600, legenda=False, margin=dict(l=0, r=0, t=0, b=0), dragmode="pan")
    nota = v["nota"]
    if len(sem):
        nota += f" Sem cor ({c.fmt_int(len(sem))} municípios): {v['fora']}."
    return fig, nota


def resumo_uf(d, var):
    """Indicador de cada UF do recorte para a variável do mapa. Devolve a série, o título e o formato."""
    por_uf = d.groupby("uf")
    if var == VARIAVEIS_MAPA[0]:
        s = por_uf.apply(lambda g: c.cobertura_ponderada(g, 2022))
        return s, "Cobertura de esgoto (% da população)", lambda x: c.fmt_num(x, 1) + "%"
    if var == VARIAVEIS_MAPA[1]:
        s = por_uf.apply(lambda g: c.taxa_agregada(g, 2022))
        return s, "Internações por 100 mil hab.", lambda x: c.fmt_num(x, 1)
    q3 = d[d["grupo_q3"].notna()].groupby("uf")
    if var == VARIAVEIS_MAPA[2]:
        s = q3.apply(lambda g: c.cobertura_ponderada(g, 2022) - c.cobertura_ponderada(g, 2010))
        return s, "Mudança na cobertura de esgoto (p.p.)", lambda x: c.fmt_pp(x)
    if var == VARIAVEIS_MAPA[3]:
        s = q3.apply(lambda g: 100 * (c.taxa_agregada(g, 2022) / c.taxa_agregada(g, 2010) - 1))
        return s, "Variação da taxa de internação", lambda x: c.fmt_var(x)
    s = por_uf.apply(lambda g: (g["pib_per_capita_2022"] * g["populacao_2022"]).sum() / g["populacao_2022"].sum())
    return s, "PIB per capita", lambda x: c.fmt_reais(x)


def barras_uf(serie, titulo, fmt):
    """Barras horizontais ordenadas, uma por UF, com o valor na ponta."""
    pal = paleta()
    s = serie.dropna().sort_values()
    baixo, alto = min(0.0, s.min()), max(0.0, s.max())
    folga = 0.22 * (alto - baixo or 1)
    fig = go.Figure(go.Bar(
        x=s.to_numpy(), y=s.index, orientation="h", marker=dict(color=pal["azul"], cornerradius=3),
        text=[fmt(x) for x in s], textposition="outside", cliponaxis=False, textfont=dict(size=11),
        hovertemplate="<b>%{y}</b><br>" + titulo + ": %{text}<extra></extra>"))
    _layout(fig, max(240, 21 * len(s) + 50), legenda=False, bargap=0.3, margin=dict(l=8, r=8, t=34, b=8),
            title=dict(text=f"{titulo}, por UF", font=dict(size=13), x=0, xanchor="left", y=0.995, yanchor="top"))
    fig.update_xaxes(range=[baixo - (folga if baixo < 0 else 0), alto + (folga if alto > 0 else 0)],
                     showticklabels=False, showgrid=False, zeroline=True, zerolinecolor=pal["eixo"], zerolinewidth=1)
    fig.update_yaxes(tickfont=dict(size=11), showgrid=False)
    return fig


# ---------------------------------------------------------------- dispersões e grupos

def _faixas(x, y, n=10):
    """Mediana e P25–P75 de y em cada décimo de x (desempate pela ordem, como no notebook)."""
    decil = pd.qcut(pd.Series(x).rank(method="first"), n, labels=False)
    tab = pd.DataFrame({"x": np.asarray(x), "y": np.asarray(y)}).groupby(decil.to_numpy())
    return tab.agg(x=("x", "median"), p25=("y", lambda s: s.quantile(0.25)), mediana=("y", "median"),
                   p75=("y", lambda s: s.quantile(0.75)))


def _faixa_e_mediana(fig, f, transf, nome, pal, fmt_x, fmt_y):
    escuro = pal["quartis"][-1]
    fig.add_trace(go.Scatter(
        x=np.r_[f["x"], f["x"][::-1]], y=np.r_[transf(f["p75"]), transf(f["p25"])[::-1]], fill="toself",
        fillcolor=rgba(escuro, 0.14), line=dict(width=0), hoverinfo="skip", name="P25–P75 por faixa"))
    fig.add_trace(go.Scatter(
        x=f["x"], y=transf(f["mediana"]), mode="lines+markers", name=nome,
        line=dict(color=escuro, width=2), marker=dict(size=9, color=escuro, line=dict(color=pal["superficie"], width=2)),
        customdata=np.column_stack([[fmt_x(v) for v in f["x"]], [fmt_y(v) for v in f["mediana"]],
                                    [fmt_y(v) for v in f["p25"]], [fmt_y(v) for v in f["p75"]]]),
        hovertemplate="faixa em torno de %{customdata[0]}<br>mediana: %{customdata[1]}<br>"
                      "P25–P75: %{customdata[2]} a %{customdata[3]}<extra></extra>"))


def dispersao_q1(d):
    """Cobertura de esgoto × taxa de 2022 (a figura 2 do notebook)."""
    pal = paleta()
    rng = np.random.default_rng(c.SEED)
    x_sem = -12  # posição da coluna "sem rede"
    rede = d[d["situacao_esgoto_2022"] == "com rede"]
    sem = d[d["situacao_esgoto_2022"] == "sem rede"]
    fmt_taxa = lambda v: c.fmt_num(v, 1) + " por 100 mil"
    fig = go.Figure()
    for nome, g, x, cor in [("município com rede", rede, rede["cob_esgoto_2022"], pal["azul"]),
                            ("município sem rede", sem, x_sem + rng.uniform(-3, 3, len(sem)), pal["laranja"])]:
        fig.add_trace(go.Scattergl(
            x=x, y=y_taxa(g["taxa_q1"]), mode="markers", name=nome, marker=dict(size=5, color=cor, opacity=0.3),
            customdata=np.column_stack([g["municipio"], g["uf"], [fmt_taxa(v) for v in g["taxa_q1"]],
                                        [c.fmt_num(v, 1) for v in g["cob_esgoto_2022"]]]),
            hovertemplate="<b>%{customdata[0]} (%{customdata[1]})</b><br>cobertura: %{customdata[3]}%<br>"
                          "taxa: %{customdata[2]}<extra></extra>"))
    if len(rede) >= 30:
        _faixa_e_mediana(fig, _faixas(rede["cob_esgoto_2022"], rede["taxa_q1"]), y_taxa,
                         "mediana por décimo de cobertura (com rede)", pal, lambda v: c.fmt_num(v, 1) + "%", fmt_taxa)
    if len(sem):
        q25, q50, q75 = sem["taxa_q1"].quantile([0.25, 0.5, 0.75])
        fig.add_trace(go.Scatter(
            x=[x_sem], y=y_taxa([q50]), mode="markers", name="mediana e P25–P75 (sem rede)",
            marker=dict(size=11, color=pal["laranja"], line=dict(color=pal["superficie"], width=2)),
            error_y=dict(type="data", symmetric=False, array=y_taxa([q75]) - y_taxa([q50]),
                         arrayminus=y_taxa([q50]) - y_taxa([q25]), color=pal["tinta"], thickness=2, width=8),
            hovertemplate=f"<b>sem rede</b> ({c.fmt_int(len(sem))} municípios)<br>mediana: {fmt_taxa(q50)}<br>"
                          f"P25–P75: {c.fmt_num(q25, 1)} a {c.fmt_num(q75, 1)}<extra></extra>"))
    _layout(fig, 500)
    eixo_taxa(fig, title_text="internações por 100 mil hab. (escala log)")
    fig.update_xaxes(tickvals=[x_sem, 0, 20, 40, 60, 80, 100], ticktext=["sem rede", "0", "20", "40", "60", "80", "100"],
                     range=[x_sem - 6, 102], title_text="cobertura de esgoto, IN056 (%)")
    return fig


def grupos(d, coluna_grupo, rotulos, coluna_valor, transf, eixo, titulo_y, fmt_valor, hover_extra, cores=None):
    """Municípios de cada grupo (pontos) com a mediana e o P25–P75 (as figuras 3 e 9 do notebook)."""
    pal = paleta()
    cores = cores or [pal["laranja"], *pal["quartis"]]
    rng = np.random.default_rng(c.SEED)
    fig = go.Figure()
    resumo = []
    for i, (rotulo, cor) in enumerate(zip(rotulos, cores)):
        g = d[d[coluna_grupo] == rotulo]
        if g.empty:
            continue
        valores = g[coluna_valor]
        fig.add_trace(go.Scattergl(
            x=i + rng.uniform(-0.25, 0.25, len(g)), y=transf(valores), mode="markers", name=rotulo, showlegend=False,
            marker=dict(size=5, color=cor, opacity=0.35),
            customdata=np.column_stack([g["municipio"], g["uf"], [fmt_valor(v) for v in valores], hover_extra(g)]),
            hovertemplate="<b>%{customdata[0]} (%{customdata[1]})</b><br>%{customdata[2]}<br>%{customdata[3]}"
                          "<extra></extra>"))
        q25, q50, q75 = valores.quantile([0.25, 0.5, 0.75])
        resumo.append((i, rotulo, q25, q50, q75, len(g)))
    r = pd.DataFrame(resumo, columns=["x", "grupo", "p25", "mediana", "p75", "n"])
    fig.add_trace(go.Scatter(
        x=r["x"], y=transf(r["mediana"]), mode="markers", name="mediana e P25–P75 do grupo",
        marker=dict(size=12, color=pal["tinta"], line=dict(color=pal["superficie"], width=2)),
        error_y=dict(type="data", symmetric=False, array=transf(r["p75"]) - transf(r["mediana"]),
                     arrayminus=transf(r["mediana"]) - transf(r["p25"]), color=pal["tinta"], thickness=2, width=10),
        customdata=np.column_stack([r["grupo"], [c.fmt_int(n) for n in r["n"]], [fmt_valor(v) for v in r["mediana"]],
                                    [fmt_valor(v) for v in r["p25"]], [fmt_valor(v) for v in r["p75"]]]),
        hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]} municípios)<br>mediana: %{customdata[2]}<br>"
                      "P25–P75: %{customdata[3]} a %{customdata[4]}<extra></extra>"))
    _layout(fig, 500)
    contagem = d[coluna_grupo].value_counts()
    fig.update_xaxes(tickvals=list(range(len(rotulos))), range=[-0.6, len(rotulos) - 0.4], showgrid=False,
                     ticktext=[f"{rot.replace(', ', ',<br>')}<br>n = {c.fmt_int(contagem.get(rot, 0))}"
                               for rot in rotulos])
    eixo(fig, title_text=titulo_y)
    return fig


def dispersao_q3(d):
    """Mudança na cobertura × variação da taxa (a figura 8 do notebook)."""
    pal = paleta()
    rng = np.random.default_rng(c.SEED)
    mudou = d[d["delta_esgoto"] != 0]
    sem = d[d["delta_esgoto"] == 0]
    fig = go.Figure()
    for nome, g, x, cor, opacidade in [("município em que a cobertura mudou", mudou, mudou["delta_esgoto"], pal["azul"], 0.3),
                                       ("município sem mudança", sem, rng.uniform(-1.2, 1.2, len(sem)), pal["laranja"], 0.25)]:
        fig.add_trace(go.Scattergl(
            x=x, y=y_var(g["var_taxa"]), mode="markers", name=nome, marker=dict(size=5, color=cor, opacity=opacidade),
            customdata=np.column_stack([g["municipio"], g["uf"], [c.fmt_pp(v) for v in g["delta_esgoto"]],
                                        [c.fmt_var(v) for v in g["var_taxa"]]]),
            hovertemplate="<b>%{customdata[0]} (%{customdata[1]})</b><br>cobertura: %{customdata[2]}<br>"
                          "taxa: %{customdata[3]}<extra></extra>"))
    if len(sem):
        mediana = sem["var_taxa"].median()
        fig.add_trace(go.Scatter(x=[-103, 103], y=y_var([mediana, mediana]), mode="lines", hoverinfo="skip",
                                 line=dict(color=pal["laranja"], width=2),
                                 name=f"mediana dos sem mudança ({c.fmt_var(mediana)})"))
    if len(mudou) >= 30:
        _faixa_e_mediana(fig, _faixas(mudou["delta_esgoto"], y_var(mudou["var_taxa"])), lambda v: np.asarray(v),
                         "mediana por décimo da mudança", pal, c.fmt_pp, lambda v: c.fmt_var(100 * (10 ** v - 1)))
    fig.add_hline(y=0, line=dict(color=pal["tinta2"], width=1))
    _layout(fig, 500)
    eixo_var(fig, title_text="variação da taxa, 2010 a 2022 (escala log)")
    fig.update_xaxes(range=[-103, 103], title_text="mudança na cobertura de esgoto, 2010 a 2022 (p.p.)")
    return fig


def ponto_de_partida(d):
    """Taxa de 2010 × variação até 2022 (a seção 6.5 do notebook)."""
    pal = paleta()
    fig = go.Figure(go.Scattergl(
        x=d["taxa_eb_2010_q3"], y=y_var(d["var_taxa"]), mode="markers", name="município",
        marker=dict(size=5, color=pal["azul"], opacity=0.25),
        customdata=np.column_stack([d["municipio"], d["uf"], [c.fmt_num(v, 1) for v in d["taxa_eb_2010_q3"]],
                                    [c.fmt_var(v) for v in d["var_taxa"]]]),
        hovertemplate="<b>%{customdata[0]} (%{customdata[1]})</b><br>taxa de 2010: %{customdata[2]} por 100 mil<br>"
                      "variação: %{customdata[3]}<extra></extra>"))
    if len(d) >= 30:
        f = _faixas(d["taxa_eb_2010_q3"], y_var(d["var_taxa"]))
        escuro = pal["quartis"][-1]
        fig.add_trace(go.Scatter(
            x=f["x"], y=f["mediana"], mode="lines+markers", name="mediana por décimo da taxa de 2010",
            line=dict(color=escuro, width=2), marker=dict(size=9, color=escuro, line=dict(color=pal["superficie"], width=2)),
            customdata=np.column_stack([[c.fmt_num(v, 1) for v in f["x"]],
                                        [c.fmt_var(100 * (10 ** v - 1)) for v in f["mediana"]]]),
            hovertemplate="taxa de 2010 em torno de %{customdata[0]}<br>variação mediana: %{customdata[1]}<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=pal["tinta2"], width=1))
    _layout(fig, 460)
    eixo_var(fig, title_text="variação da taxa até 2022 (escala log)")
    fig.update_xaxes(type="log", dtick=1, tickformat=",.0f",
                     title_text="taxa suavizada de 2010, por 100 mil hab. (escala log)")
    return fig


def halteres(tab):
    """Taxa do conjunto em 2010 e em 2022, por grupo (uma linha por grupo)."""
    pal = paleta()
    cor10, cor22 = pal["quartis"][0], pal["quartis"][-1]
    rotulos = [f"{g} (n = {c.fmt_int(n)})" for g, n in zip(tab.index, tab["municipios"])]
    fig = go.Figure()
    for r, (_, l) in zip(rotulos, tab.iterrows()):
        fig.add_trace(go.Scatter(x=[l["agregada_2010"], l["agregada_2022"]], y=[r, r], mode="lines", showlegend=False,
                                 hoverinfo="skip", line=dict(color=pal["eixo"], width=2)))
    for ano, cor in [(2010, cor10), (2022, cor22)]:
        fig.add_trace(go.Scatter(
            x=tab[f"agregada_{ano}"], y=rotulos, mode="markers", name=str(ano),
            marker=dict(size=13, color=cor, line=dict(color=pal["superficie"], width=2)),
            customdata=np.column_stack([[c.fmt_num(v, 1) for v in tab[f"agregada_{ano}"]]]),
            hovertemplate=f"%{{y}}<br>{ano}: %{{customdata[0]}} por 100 mil<extra></extra>"))
    for r, var in zip(rotulos, tab["var_agregada"]):
        fig.add_annotation(x=1, xref="paper", xanchor="left", y=r, text=c.fmt_var(var, 0), showarrow=False,
                           font=dict(color=pal["tinta2"], size=12))
    _layout(fig, 360, margin=dict(l=8, r=56, t=8, b=8))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(rangemode="tozero", title_text="internações por 100 mil hab. (taxa do conjunto)")
    return fig


# ---------------------------------------------------------------- robustez e modelos

def floresta(blocos, titulo_x, coluna="rho", escala=1.0, casas=3, sufixo="", principal=None):
    """Forest plot com um bloco por tabela de resultados (as figuras 4 e 10 do notebook).

    Ponto cheio: o IC95% não inclui o zero; vazado: inclui."""
    pal = paleta()
    linhas, marcas, rotulos = [], [], []
    pos = 0.0
    for titulo, tab in blocos:
        marcas.append(pos)
        rotulos.append(f"<b>{titulo}</b>")
        pos += 1
        for _, l in tab.iterrows():
            marcas.append(pos)
            rotulos.append(f"{l['cenário']}  (n = {c.fmt_int(l['n'])})")
            linhas.append({**l.to_dict(), "y": pos})
            pos += 1
        pos += 0.5
    t = pd.DataFrame(linhas)
    est, inf, sup = (escala * t[coluna], escala * t["ic_inf"], escala * t["ic_sup"])
    fmt = lambda v: c.fmt_num(v, casas) + sufixo
    p_txt = [f"p {c.fmt_p(p)}" + (f" · Holm {c.fmt_p(h)}" if pd.notna(h) else "")
             for p, h in zip(t["p"], t.get("p_holm", pd.Series(np.nan, index=t.index)))]
    sig = ((inf > 0) | (sup < 0)).to_numpy()
    fig = go.Figure()
    if principal is not None:  # linha na legenda, e não anotação, para não brigar com a legenda no alto
        fig.add_trace(go.Scatter(x=[escala * principal] * 2, y=[-0.5, pos - 0.5], mode="lines",
                                 name="cenário principal", line=dict(color=rgba(pal["azul"], 0.5), width=1.5),
                                 hoverinfo="skip"))
    for mascara, nome, preench in [(sig, "IC95% não inclui o zero", pal["azul"]),
                                   (~sig, "IC95% inclui o zero", pal["superficie"])]:
        if not mascara.any():
            continue
        fig.add_trace(go.Scatter(
            x=est[mascara], y=t["y"][mascara], mode="markers", name=nome,
            marker=dict(size=10, color=preench, line=dict(color=pal["azul"], width=2)),
            error_x=dict(type="data", symmetric=False, array=(sup - est)[mascara], arrayminus=(est - inf)[mascara],
                         color=pal["azul"], thickness=2, width=0),
            customdata=np.column_stack([t["cenário"][mascara], [fmt(v) for v in est[mascara]],
                                        [fmt(v) for v in inf[mascara]], [fmt(v) for v in sup[mascara]],
                                        np.asarray(p_txt, dtype=object)[mascara]]),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]} (IC95% %{customdata[2]} a %{customdata[3]})"
                          "<br>%{customdata[4]}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=pal["tinta2"], width=1))
    _layout(fig, int(25 * pos + 90), margin=dict(l=8, r=8, t=30, b=8),
            legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1, title_text=""))
    fig.update_yaxes(tickvals=marcas, ticktext=rotulos, autorange="reversed", showgrid=False, automargin=True,
                     zeroline=False)
    fig.update_xaxes(title_text=titulo_x, zeroline=False, ticksuffix=sufixo)
    return fig


def floresta_q2(tab):
    """Efeito do esgoto e do PIB per capita nos modelos e na robustez do modelo principal (figura 6 do notebook)."""
    pal = paleta()
    modelos = tab[tab["bloco"] == "modelos"]
    robustez = tab[(tab["bloco"] == "robustez") & (tab["modelo"] != "Principal (M4)")]
    nomes = sorted(modelos["modelo"].unique(), key=lambda m: m.split(":")[0])
    linhas = [("<b>Modelos, todos os municípios</b>", None)]
    linhas += [(m + ("  ← principal" if m.startswith("M4") else ""), ("modelos", m)) for m in nomes]
    linhas += [("<b>Robustez do modelo principal (M4)</b>", None)]
    for m in dict.fromkeys(robustez["modelo"]):
        n = robustez.loc[robustez["modelo"] == m, "n"].iloc[0]
        linhas.append((f"{m}  (n = {c.fmt_int(n)})", ("robustez", m)))
    y = {chave: i for i, (_, chave) in enumerate(linhas) if chave}

    variaveis = [("esgoto (+10 p.p.)", "Esgoto: +10 p.p. de cobertura"), ("PIB per capita (dobro)", "PIB per capita: o dobro")]
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=[titulo for _, titulo in variaveis])
    legenda = set()
    for col, (variavel, _) in enumerate(variaveis, start=1):
        sub = tab[tab["variável"] == variavel].copy()
        sub["chave"] = list(zip(sub["bloco"], sub["modelo"]))
        sub = sub[sub["chave"].isin(y)]
        sub["y"] = sub["chave"].map(y)
        est, inf, sup = 100 * sub["efeito"], 100 * sub["ic_inf"], 100 * sub["ic_sup"]
        sig = ((inf > 0) | (sup < 0)).to_numpy()
        for mascara, nome, preench in [(sig, "IC95% não inclui o zero", pal["azul"]),
                                       (~sig, "IC95% inclui o zero", pal["superficie"])]:
            if not mascara.any():
                continue
            fig.add_trace(go.Scatter(
                x=est[mascara], y=sub["y"][mascara], mode="markers", name=nome, legendgroup=nome,
                showlegend=nome not in legenda,
                marker=dict(size=10, color=preench, line=dict(color=pal["azul"], width=2)),
                error_x=dict(type="data", symmetric=False, array=(sup - est)[mascara], arrayminus=(est - inf)[mascara],
                             color=pal["azul"], thickness=2, width=0),
                customdata=np.column_stack([sub["modelo"][mascara], [c.fmt_var(v) for v in est[mascara]],
                                            [c.fmt_var(v) for v in inf[mascara]], [c.fmt_var(v) for v in sup[mascara]],
                                            [c.fmt_p(p) for p in sub["p"][mascara]]]),
                hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]} na taxa (IC95% %{customdata[2]} a "
                              "%{customdata[3]})<br>p %{customdata[4]}<extra></extra>"), row=1, col=col)
            legenda.add(nome)
        fig.add_vline(x=0, line=dict(color=pal["tinta2"], width=1), row=1, col=col)
    altura = int(27 * len(linhas) + 110)
    _layout(fig, altura, margin=dict(l=8, r=8, t=56, b=8),
            legend=dict(orientation="h", yanchor="bottom", y=1.06, xanchor="right", x=1, title_text=""))
    fig.update_yaxes(tickvals=list(range(len(linhas))), ticktext=[r for r, _ in linhas], autorange="reversed",
                     showgrid=False, automargin=True, row=1, col=1)
    fig.update_xaxes(ticksuffix="%", zeroline=False, title_text="variação na taxa de internação")
    return fig


def mapa_de_calor(d, limites_pib):
    """Taxa mediana por quartil de PIB per capita e grupo de cobertura de esgoto (figura 5 do notebook)."""
    pal = paleta()
    mediana = d.pivot_table(index="faixa_pib", columns="grupo_q1", values="taxa_q1", aggfunc="median",
                            observed=False).reindex(index=c.FAIXAS_PIB, columns=c.GRUPOS_Q1)
    n = d.pivot_table(index="faixa_pib", columns="grupo_q1", values="taxa_q1", aggfunc="size",
                      observed=False).reindex(index=c.FAIXAS_PIB, columns=c.GRUPOS_Q1).fillna(0).astype(int)
    z = mediana.where(n >= 5)  # mediana de menos de 5 municípios não entra na cor
    linhas = [f"{f}<br>R$ {c.fmt_num(lim['min'] / 1e3, 1)} a {c.fmt_num(lim['max'] / 1e3, 1)} mil"
              for f, lim in limites_pib.iterrows()]
    escala = _escala(pal["sequencial"])
    zmin, zmax = np.nanmin(z.to_numpy(dtype=float)), np.nanmax(z.to_numpy(dtype=float))
    fig = go.Figure(go.Heatmap(
        z=z.to_numpy(dtype=float), x=c.GRUPOS_Q1, y=linhas, colorscale=escala, zmin=zmin, zmax=zmax,
        xgap=3, ygap=3, hoverongaps=False,
        colorbar=dict(title=dict(text="taxa mediana<br>por 100 mil", side="top"), thickness=12, outlinewidth=0),
        customdata=n.to_numpy(), hovertemplate="PIB per capita: %{y}<br>esgoto: %{x}<br>taxa mediana: %{z:.1f} "
                                                "por 100 mil<br>%{customdata} municípios<extra></extra>"))
    for i, linha in enumerate(linhas):
        for j, grupo in enumerate(c.GRUPOS_Q1):
            v, k = z.iat[i, j], n.iat[i, j]
            if pd.isna(v):
                texto, cor = (f"n = {k}" if k else ""), pal["tinta2"]
            else:
                texto = f"{c.fmt_num(v, 1)}<br><span style='font-size:11px'>n = {c.fmt_int(k)}</span>"
                cor = texto_sobre(escala, (v - zmin) / (zmax - zmin) if zmax > zmin else 0.5)
            fig.add_annotation(x=grupo, y=linha, text=texto, showarrow=False, font=dict(color=cor, size=13))
    _layout(fig, 400, legenda=False)
    fig.update_yaxes(autorange="reversed", title_text="quartil de PIB per capita (mais pobre em cima)", showgrid=False)
    fig.update_xaxes(title_text="grupo de cobertura de esgoto, como na Q1", showgrid=False, side="bottom")
    return fig


# ---------------------------------------------------------------- K-Means (seção 7 do notebook)

def _colecao(codigos, feicoes):
    return {"type": "FeatureCollection", "features": [feicoes[str(k)] for k in codigos]}


def mapa_perfis(d):
    """Perfil de cada município, com o contorno das UFs. Um traço por perfil, para a legenda."""
    pal = paleta()
    feicoes_mun, feicoes_uf = c.malhas()
    fig = go.Figure()
    sem = d[d["perfil"].isna()]
    if len(sem):  # fora do K-Means: só o contorno, como no mapa da visão geral
        fig.add_trace(go.Choropleth(
            geojson=_colecao(sem["cod7"], feicoes_mun), locations=sem["cod7"].astype(str), z=np.zeros(len(sem)),
            colorscale=TRANSPARENTE, showscale=False, marker=dict(line=dict(color=pal["eixo"], width=0.4)),
            customdata=np.column_stack([sem["municipio"], sem["uf"]]), name="sem perfil", showlegend=False,
            hovertemplate="<b>%{customdata[0]} (%{customdata[1]})</b><br>fora do K-Means: sem informação de esgoto "
                          "no SNIS em 2022<extra></extra>"))
    for perfil, cor in zip(c.PERFIS, pal["perfis"]):
        g = d[d["perfil"] == perfil]
        if g.empty:
            continue
        esgoto = [f"{c.fmt_num(v, 1)}%" + (" (sem rede)" if s == "sem rede" else "")
                  for v, s in zip(g["cob_esgoto_2022"], g["situacao_esgoto_2022"])]
        fig.add_trace(go.Choropleth(
            geojson=_colecao(g["cod7"], feicoes_mun), locations=g["cod7"].astype(str), z=np.zeros(len(g)),
            colorscale=[[0, cor], [1, cor]], showscale=False, name=perfil, showlegend=True,
            marker=dict(line=dict(color=pal["superficie"], width=0.1)),
            customdata=np.column_stack([
                g["municipio"], g["uf"], esgoto, [c.fmt_num(v, 1) + "%" for v in g["cob_agua_2022"]],
                [c.fmt_reais(v) for v in g["pib_per_capita_2022"]], [c.fmt_compacto(v) for v in g["populacao_2022"]],
                [c.fmt_num(v, 1) for v in g["taxa_q1"]]]),
            hovertemplate=f"<b>%{{customdata[0]}} (%{{customdata[1]}})</b><br>perfil: <b>{perfil}</b><br>"
                          "esgoto: %{customdata[2]} · água: %{customdata[3]}<br>PIB per capita: %{customdata[4]} · "
                          "%{customdata[5]} hab.<br>taxa: %{customdata[6]} por 100 mil<extra></extra>"))
    ufs = sorted(d["cod_uf"].astype(str).unique())
    fig.add_trace(go.Choropleth(
        geojson=_colecao(ufs, feicoes_uf), locations=ufs, z=np.zeros(len(ufs)), colorscale=TRANSPARENTE,
        showscale=False, showlegend=False, marker=dict(line=dict(color=pal["tinta2"], width=0.8)), hoverinfo="skip"))
    fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)", projection_type="mercator")
    _layout(fig, 600, margin=dict(l=0, r=0, t=0, b=0), dragmode="pan",
            legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title_text="",
                        itemclick="toggle", itemdoubleclick="toggleothers"))
    return fig


def composicao_perfis(d):
    """Parte de cada perfil nos municípios de cada região, ou de cada UF se o recorte tem uma região só."""
    pal = paleta()
    d = d[d["perfil"].notna()]
    por_uf = d["regiao"].nunique() == 1
    linha = "uf" if por_uf else "regiao"
    ordem = sorted(d["uf"].unique()) if por_uf else [r for r in c.REGIOES if r in set(d["regiao"])]
    n = pd.crosstab(d[linha], d["perfil"]).reindex(index=ordem, columns=c.PERFIS, fill_value=0)
    pct = n.div(n.sum(axis=1), axis=0) * 100
    rotulos = [f"{r} (n = {c.fmt_int(t)})" for r, t in zip(ordem, n.sum(axis=1))]
    fig = go.Figure()
    for perfil, cor in zip(c.PERFIS, pal["perfis"]):
        fig.add_trace(go.Bar(
            x=pct[perfil], y=rotulos, orientation="h", name=perfil,
            marker=dict(color=cor, line=dict(color=pal["superficie"], width=1.5)),
            text=[f"{c.fmt_num(v, 0)}%" if v >= 8 else "" for v in pct[perfil]], textposition="inside",
            insidetextanchor="middle", textangle=0, textfont=dict(color=texto_em(cor), size=11),
            customdata=np.column_stack([[c.fmt_num(v, 1) for v in pct[perfil]], [c.fmt_int(v) for v in n[perfil]]]),
            hovertemplate=f"<b>%{{y}}</b><br>{perfil}: %{{customdata[0]}}% (%{{customdata[1]}} municípios)"
                          "<extra></extra>"))
    _layout(fig, max(230, (26 if por_uf else 46) * len(ordem) + 60), legenda=False, barmode="stack", bargap=0.28,
            uniformtext=dict(mode="hide", minsize=10))
    fig.update_xaxes(range=[0, 100], ticksuffix="%", showgrid=False, title_text="% dos municípios com perfil")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig, por_uf


def calor_perfis(d, minimo=30):
    """Taxa mediana por perfil e região, só nas combinações com `minimo` municípios ou mais (como no notebook)."""
    pal = paleta()
    d = d[d["perfil"].notna()]
    regioes = [r for r in c.REGIOES if r in set(d["regiao"])]
    mediana = d.pivot_table(index="perfil", columns="regiao", values="taxa_q1", aggfunc="median",
                            observed=False).reindex(index=c.PERFIS, columns=regioes)
    n = d.pivot_table(index="perfil", columns="regiao", values="taxa_q1", aggfunc="size",
                      observed=False).reindex(index=c.PERFIS, columns=regioes).fillna(0).astype(int)
    z = mediana.where(n >= minimo)
    escala = _escala(pal["sequencial"])
    valores = z.to_numpy(dtype=float)
    zmin, zmax = (np.nanmin(valores), np.nanmax(valores)) if np.isfinite(valores).any() else (0, 1)
    linhas = [p.replace(", ", ",<br>") for p in c.PERFIS]
    fig = go.Figure(go.Heatmap(
        z=valores, x=regioes, y=linhas, colorscale=escala, zmin=zmin, zmax=zmax, xgap=3, ygap=3, hoverongaps=False,
        colorbar=dict(title=dict(text="taxa mediana<br>por 100 mil", side="top"), thickness=12, outlinewidth=0),
        customdata=n.to_numpy(), hovertemplate="%{y}<br>%{x}: taxa mediana de %{z:.1f} por 100 mil<br>"
                                                "%{customdata} municípios<extra></extra>"))
    for i, linha in enumerate(linhas):
        for j, regiao in enumerate(regioes):
            v, k = z.iat[i, j], n.iat[i, j]
            if pd.isna(v):
                texto, cor = (f"n = {k}" if k else ""), pal["tinta2"]
            else:
                texto = f"{c.fmt_num(v, 1)}<br><span style='font-size:11px'>n = {c.fmt_int(k)}</span>"
                cor = texto_sobre(escala, (v - zmin) / (zmax - zmin) if zmax > zmin else 0.5)
            fig.add_annotation(x=regiao, y=linha, text=texto, showarrow=False, font=dict(color=cor, size=13))
    _layout(fig, 440, legenda=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=False, side="top")
    return fig


def escolha_k(tab, k):
    """Inércia, silhueta e estabilidade para cada número de grupos (figura 11 do notebook)."""
    pal = paleta()
    medidas = [("inercia", "Inércia (menor é melhor)", ",.0f"), ("silhueta", "Silhueta (maior é melhor)", ".3f"),
               ("ari_mediano", "Estabilidade, ARI (faixa: 5% piores)", ".3f")]
    fig = make_subplots(rows=1, cols=3, horizontal_spacing=0.07, subplot_titles=[t for _, t, _ in medidas])
    for col, (coluna, _, formato) in enumerate(medidas, start=1):
        if coluna == "ari_mediano":
            fig.add_trace(go.Scatter(x=np.r_[tab.index, tab.index[::-1]], y=np.r_[tab["ari_p5"], tab["ari_mediano"][::-1]],
                                     mode="lines", fill="toself", fillcolor=rgba(pal["azul"], 0.15), line=dict(width=0),
                                     hoverinfo="skip", showlegend=False), row=1, col=col)
        fig.add_trace(go.Scatter(
            x=tab.index, y=tab[coluna], mode="lines+markers", showlegend=False, line=dict(color=pal["azul"], width=2),
            marker=dict(size=8, color=pal["azul"], line=dict(color=pal["superficie"], width=2)),
            hovertemplate=f"k = %{{x}}: %{{y:{formato}}}<extra></extra>"), row=1, col=col)
        fig.add_trace(go.Scatter(
            x=[k], y=[tab.loc[k, coluna]], mode="markers", showlegend=False, hoverinfo="skip",
            marker=dict(size=15, color=pal["tinta"], line=dict(color=pal["superficie"], width=2))), row=1, col=col)
    _layout(fig, 300, legenda=False, margin=dict(l=8, r=8, t=36, b=8))
    fig.update_annotations(font=dict(size=13))
    fig.update_xaxes(dtick=1, title_text="número de grupos (k)", showgrid=False)
    fig.update_yaxes(tickformat=",.0f", row=1, col=1)
    fig.update_yaxes(range=[0, 0.5], tickformat=".2f", row=1, col=2)
    fig.update_yaxes(range=[0.5, 1.02], tickformat=".1f", row=1, col=3)
    return fig
