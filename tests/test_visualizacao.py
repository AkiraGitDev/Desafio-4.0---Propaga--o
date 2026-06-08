"""Testes da ponte de visualização (``src/visualizacao.py``).

Não renderizam nada na tela: apenas verificam que o ``pyvis.Network`` é montado
com o número certo de nós/arestas, que o HTML é gerado e que a legenda cobre
todos os estados.
"""

import pytest

from src.grafo import Grafo, INFECTADO, VACINADO
from src.visualizacao import montar_pyvis, gerar_html, legenda, CORES_ESTADO


@pytest.fixture
def grafo_triangulo() -> Grafo:
    g = Grafo()
    for vid in ("A", "B", "C"):
        g.adicionar_vertice(vid, nome=f"Pessoa {vid}")
    g.adicionar_aresta("A", "B", 0.5)
    g.adicionar_aresta("B", "C", 0.8)
    g.adicionar_aresta("A", "C", 0.2)
    return g


def test_monta_numero_de_nos_e_arestas(grafo_triangulo):
    rede = montar_pyvis(grafo_triangulo)
    assert len(rede.nodes) == 3
    assert len(rede.edges) == 3  # cada aresta uma vez


def test_cor_reflete_estado(grafo_triangulo):
    grafo_triangulo.definir_estado("A", INFECTADO)
    grafo_triangulo.definir_estado("B", VACINADO)
    rede = montar_pyvis(grafo_triangulo)
    # A cor agora é um dict {background, border, highlight}; checamos o fundo.
    cores = {no["id"]: no["color"]["background"] for no in rede.nodes}
    assert cores["A"] == CORES_ESTADO[INFECTADO]
    assert cores["B"] == CORES_ESTADO[VACINADO]


def test_niveis_entram_no_tooltip(grafo_triangulo):
    rede = montar_pyvis(grafo_triangulo, niveis={"A": 0, "B": 1, "C": 2})
    tooltip_a = next(no["title"] for no in rede.nodes if no["id"] == "A")
    assert "Onda (BFS): 0" in tooltip_a


def test_gera_html_nao_vazio(grafo_triangulo):
    html = gerar_html(montar_pyvis(grafo_triangulo))
    assert isinstance(html, str)
    assert "<html" in html.lower()
    assert len(html) > 500


def test_legenda_cobre_todos_estados():
    leg = legenda()
    assert len(leg) == len(CORES_ESTADO)
    assert all(cor.startswith("#") for cor in leg.values())
