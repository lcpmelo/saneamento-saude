"""Baixa do IBGE as malhas dos municípios e das UFs e grava versões compactas para o mapa do dashboard.

Rode uma vez, da raiz do projeto:

    python dashboard/preparar_malhas.py

Fonte: API de malhas do IBGE (versão 3), qualidade mínima, limites vigentes. As coordenadas ficam com
3 casas decimais (cerca de 100 m), o que basta para um mapa do Brasil inteiro, e cada feição guarda só
o código IBGE (7 dígitos para município, 2 para UF) no campo "id".

O IBGE segue a RFC 7946 (anel externo no sentido anti-horário), mas o Plotly desenha os mapas com o d3-geo,
que usa o sentido contrário: com o anel anti-horário, ele pinta o globo inteiro menos o município. Por isso
os anéis são invertidos aqui.
"""
import json
import urllib.request
from pathlib import Path

URL = ("https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
       "?formato=application/vnd.geo%2Bjson&qualidade=minima&intrarregiao={nivel}")
PASTA = Path(__file__).resolve().parent / "malhas"
CASAS = 3


def arredondar_anel(anel):
    pontos = []
    for x, y in anel:
        ponto = [round(x, CASAS), round(y, CASAS)]
        if not pontos or ponto != pontos[-1]:  # o arredondamento pode repetir vértices vizinhos
            pontos.append(ponto)
    if pontos[0] != pontos[-1]:
        pontos.append(pontos[0])
    if len(pontos) < 4:  # anel pequeno demais para 3 casas: fica com 4
        return [[round(x, 4), round(y, 4)] for x, y in anel]
    return pontos


def area_com_sinal(anel):
    """Área pela fórmula do laço, em graus²: positiva quando o anel gira no sentido anti-horário."""
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(anel, anel[1:])) / 2


def orientar(poligono):
    """Anel externo no sentido horário e buracos no anti-horário, a convenção do d3-geo."""
    return [anel if (area_com_sinal(anel) < 0) == (i == 0) else anel[::-1] for i, anel in enumerate(poligono)]


def compactar(feicao):
    geometria = feicao["geometry"]
    multi = geometria["type"] == "MultiPolygon"
    poligonos = geometria["coordinates"] if multi else [geometria["coordinates"]]
    poligonos = [orientar([arredondar_anel(anel) for anel in poligono]) for poligono in poligonos]
    return {"type": "Feature", "id": str(feicao["properties"]["codarea"]),
            "geometry": {"type": geometria["type"], "coordinates": poligonos if multi else poligonos[0]}}


def baixar(nivel):
    with urllib.request.urlopen(URL.format(nivel=nivel), timeout=120) as resposta:
        return json.load(resposta)


if __name__ == "__main__":
    PASTA.mkdir(exist_ok=True)
    for nivel, arquivo, esperado in [("municipio", "municipios.json", 5570), ("UF", "ufs.json", 27)]:
        feicoes = [compactar(f) for f in baixar(nivel)["features"]]
        assert len(feicoes) == esperado, f"{nivel}: {len(feicoes)} feições, esperava {esperado}"
        destino = PASTA / arquivo
        destino.write_text(json.dumps({"type": "FeatureCollection", "features": feicoes}, separators=(",", ":")),
                           encoding="utf-8")
        print(f"{destino.name}: {len(feicoes)} feições, {destino.stat().st_size / 1e6:.2f} MB")
