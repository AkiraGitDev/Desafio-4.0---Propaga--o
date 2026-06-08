"""Testes dos algoritmos de grafo (BFS, DFS, centralidade, componentes).

Estratégia: além de casos pequenos com resultado conhecido à mão, validamos
nossos algoritmos contra o ``networkx`` sobre o MESMO grafo. O networkx é usado
APENAS aqui como "fonte da verdade" — nunca na lógica do projeto.
"""

import networkx as nx
import pytest

from src.grafo import Grafo
from src.algoritmos import (
    bfs,
    dfs,
    centralidade_grau,
    componentes_conexas,
)


# --------------------------------------------------------------------------- #
# Fixtures / helpers
# --------------------------------------------------------------------------- #
@pytest.fixture
def grafo_caminho() -> Grafo:
    """Caminho linear: A - B - C - D (níveis 0,1,2,3 a partir de A)."""
    g = Grafo()
    for vid in ("A", "B", "C", "D"):
        g.adicionar_vertice(vid)
    g.adicionar_aresta("A", "B")
    g.adicionar_aresta("B", "C")
    g.adicionar_aresta("C", "D")
    return g


@pytest.fixture
def grafo_estrela() -> Grafo:
    """Estrela: hub central H ligado a P1..P4 (hub tem grau 4)."""
    g = Grafo()
    g.adicionar_vertice("H")
    for i in range(1, 5):
        g.adicionar_vertice(f"P{i}")
        g.adicionar_aresta("H", f"P{i}")
    return g


@pytest.fixture
def grafo_desconexo() -> Grafo:
    """Dois triângulos sem ligação entre si: {A,B,C} e {X,Y,Z}."""
    g = Grafo()
    for vid in ("A", "B", "C", "X", "Y", "Z"):
        g.adicionar_vertice(vid)
    g.adicionar_aresta("A", "B")
    g.adicionar_aresta("B", "C")
    g.adicionar_aresta("A", "C")
    g.adicionar_aresta("X", "Y")
    g.adicionar_aresta("Y", "Z")
    g.adicionar_aresta("X", "Z")
    return g


def para_networkx(grafo: Grafo) -> nx.Graph:
    """Converte nosso :class:`Grafo` em um ``networkx.Graph`` para comparação."""
    nxg = nx.Graph()
    nxg.add_nodes_from(grafo.vertices())
    d = grafo.to_dict()
    for a in d["arestas"]:
        nxg.add_edge(a["origem"], a["destino"], weight=a["peso"])
    return nxg


# --------------------------------------------------------------------------- #
# BFS — casos conhecidos
# --------------------------------------------------------------------------- #
def test_bfs_niveis_caminho(grafo_caminho):
    niveis, ordem = bfs(grafo_caminho, "A")
    assert niveis == {"A": 0, "B": 1, "C": 2, "D": 3}
    assert ordem == ["A", "B", "C", "D"]


def test_bfs_estrela(grafo_estrela):
    niveis, _ = bfs(grafo_estrela, "H")
    assert niveis["H"] == 0
    assert all(niveis[f"P{i}"] == 1 for i in range(1, 5))


def test_bfs_origem_inexistente_falha(grafo_caminho):
    with pytest.raises(KeyError):
        bfs(grafo_caminho, "Z")


def test_bfs_so_alcanca_propria_componente(grafo_desconexo):
    niveis, _ = bfs(grafo_desconexo, "A")
    assert set(niveis.keys()) == {"A", "B", "C"}  # não alcança X,Y,Z


# --------------------------------------------------------------------------- #
# BFS — validação contra networkx (fonte da verdade)
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("origem", ["A", "B", "C", "D"])
def test_bfs_distancias_iguais_networkx(grafo_caminho, origem):
    niveis, _ = bfs(grafo_caminho, origem)
    esperado = nx.single_source_shortest_path_length(
        para_networkx(grafo_caminho), origem
    )
    assert niveis == esperado


def test_bfs_distancias_grafo_maior():
    # Grafo com ciclo + ramo, para a BFS ter escolhas de caminho mais curto.
    g = Grafo()
    for vid in range(7):
        g.adicionar_vertice(vid)
    arestas = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (4, 5), (2, 6)]
    for a, b in arestas:
        g.adicionar_aresta(a, b)
    niveis, _ = bfs(g, 0)
    esperado = nx.single_source_shortest_path_length(para_networkx(g), 0)
    assert niveis == esperado


# --------------------------------------------------------------------------- #
# DFS
# --------------------------------------------------------------------------- #
def test_dfs_visita_todos_da_componente(grafo_caminho):
    ordem = dfs(grafo_caminho, "A")
    assert ordem == ["A", "B", "C", "D"]


def test_dfs_estrela_comeca_no_hub(grafo_estrela):
    ordem = dfs(grafo_estrela, "H")
    assert ordem[0] == "H"
    assert set(ordem) == {"H", "P1", "P2", "P3", "P4"}


def test_dfs_alcanca_mesmos_vertices_que_bfs(grafo_desconexo):
    # DFS e BFS devem alcançar exatamente o mesmo conjunto (a componente).
    ordem_dfs = set(dfs(grafo_desconexo, "X"))
    niveis_bfs, _ = bfs(grafo_desconexo, "X")
    assert ordem_dfs == set(niveis_bfs.keys()) == {"X", "Y", "Z"}


def test_dfs_origem_inexistente_falha(grafo_caminho):
    with pytest.raises(KeyError):
        dfs(grafo_caminho, "Z")


# --------------------------------------------------------------------------- #
# Centralidade de grau
# --------------------------------------------------------------------------- #
def test_centralidade_hub_em_primeiro(grafo_estrela):
    ranking = centralidade_grau(grafo_estrela)
    assert ranking[0] == ("H", 4)


def test_centralidade_ordenada_decrescente(grafo_desconexo):
    ranking = centralidade_grau(grafo_desconexo)
    graus = [grau for _v, grau in ranking]
    assert graus == sorted(graus, reverse=True)


def test_centralidade_bate_com_networkx(grafo_desconexo):
    nosso = dict(centralidade_grau(grafo_desconexo))
    do_nx = dict(para_networkx(grafo_desconexo).degree())
    assert nosso == do_nx


# --------------------------------------------------------------------------- #
# Componentes conexas
# --------------------------------------------------------------------------- #
def test_componentes_conexas_duas_ilhas(grafo_desconexo):
    comps = componentes_conexas(grafo_desconexo)
    como_conjuntos = sorted((sorted(c) for c in comps), key=len)
    assert len(comps) == 2
    assert {"A", "B", "C"} in [set(c) for c in comps]
    assert {"X", "Y", "Z"} in [set(c) for c in comps]


def test_componentes_conexas_bate_com_networkx(grafo_desconexo):
    nossos = {frozenset(c) for c in componentes_conexas(grafo_desconexo)}
    do_nx = {frozenset(c) for c in nx.connected_components(para_networkx(grafo_desconexo))}
    assert nossos == do_nx


def test_componentes_conexas_grafo_conexo(grafo_caminho):
    comps = componentes_conexas(grafo_caminho)
    assert len(comps) == 1
    assert set(comps[0]) == {"A", "B", "C", "D"}
