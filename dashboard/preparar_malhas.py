"""Baixa do IBGE as malhas dos municípios e das UFs e grava versões compactas para o mapa do dashboard.

Rode uma vez, da raiz do projeto:

    python dashboard/preparar_malhas.py

Fonte: API de malhas do IBGE (versão 3), qualidade mínima, limites vigentes. As coordenadas ficam com
3 casas decimais (cerca de 100 m), o que basta para um mapa do Brasil inteiro, e cada feição guarda só
o código IBGE (7 dígitos para município, 2 para UF) no campo "id".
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


def compactar(feicao):
    geometria = feicao["geometry"]
    multi = geometria["type"] == "MultiPolygon"
    poligonos = geometria["coordinates"] if multi else [geometria["coordinates"]]
    poligonos = [[arredondar_anel(anel) for anel in poligono] for poligono in poligonos]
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
