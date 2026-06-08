"""Testes da estrutura central :class:`Grafo`.

Cobre: criação/remoção de vértices e arestas, grau, vizinhos e serialização JSON.
A validação de BFS/DFS contra ``networkx`` fica em ``test_algoritmos.py`` (Etapa 2).
"""

import json

import pytest

from src.grafo import (
    Grafo,
    SUSCETIVEL,
    INFECTADO,
    RECUPERADO,
)


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture
def grafo_triangulo() -> Grafo:
    """Grafo simples com 3 pessoas em triângulo (A-B, B-C, A-C)."""
    g = Grafo()
    for vid in ("A", "B", "C"):
        g.adicionar_vertice(vid, nome=f"Pessoa {vid}")
    g.adicionar_aresta("A", "B", 0.5)
    g.adicionar_aresta("B", "C", 0.8)
    g.adicionar_aresta("A", "C", 0.2)
    return g


# --------------------------------------------------------------------------- #
# Vértices
# --------------------------------------------------------------------------- #
def test_adicionar_vertice():
    g = Grafo()
    g.adicionar_vertice(1, "Ana")
    assert g.existe_vertice(1)
    assert g.nome(1) == "Ana"
    assert g.estado(1) == SUSCETIVEL
    assert g.num_vertices() == 1


def test_nome_padrao_usa_id():
    g = Grafo()
    g.adicionar_vertice(42)
    assert g.nome(42) == "42"


def test_adicionar_vertice_duplicado_falha():
    g = Grafo()
    g.adicionar_vertice(1, "Ana")
    with pytest.raises(ValueError):
        g.adicionar_vertice(1, "Outra")


def test_estado_invalido_falha():
    g = Grafo()
    with pytest.raises(ValueError):
        g.adicionar_vertice(1, "Ana", estado="ZUMBI")


def test_definir_estado():
    g = Grafo()
    g.adicionar_vertice(1, "Ana")
    g.definir_estado(1, INFECTADO)
    assert g.estado(1) == INFECTADO
    g.definir_estado(1, RECUPERADO)
    assert g.estado(1) == RECUPERADO


def test_definir_estado_invalido_falha():
    g = Grafo()
    g.adicionar_vertice(1, "Ana")
    with pytest.raises(ValueError):
        g.definir_estado(1, "INEXISTENTE")


def test_remover_vertice_remove_arestas(grafo_triangulo):
    g = grafo_triangulo
    g.remover_vertice("B")
    assert not g.existe_vertice("B")
    assert g.num_vertices() == 2
    # As arestas que tocavam B somem; sobra apenas A-C.
    assert g.num_arestas() == 1
    assert not g.existe_aresta("A", "B")
    assert g.existe_aresta("A", "C")


def test_remover_vertice_inexistente_falha():
    g = Grafo()
    with pytest.raises(KeyError):
        g.remover_vertice("X")


# --------------------------------------------------------------------------- #
# Arestas
# --------------------------------------------------------------------------- #
def test_adicionar_aresta_e_simetria(grafo_triangulo):
    g = grafo_triangulo
    assert g.existe_aresta("A", "B")
    assert g.existe_aresta("B", "A")  # não direcionado
    assert g.peso("A", "B") == 0.5
    assert g.peso("B", "A") == 0.5


def test_atualizar_peso_aresta():
    g = Grafo()
    g.adicionar_vertice(1)
    g.adicionar_vertice(2)
    g.adicionar_aresta(1, 2, 0.3)
    g.adicionar_aresta(1, 2, 0.9)  # atualiza
    assert g.peso(1, 2) == 0.9
    assert g.num_arestas() == 1


def test_aresta_com_vertice_inexistente_falha():
    g = Grafo()
    g.adicionar_vertice(1)
    with pytest.raises(KeyError):
        g.adicionar_aresta(1, 99)


def test_laco_proibido():
    g = Grafo()
    g.adicionar_vertice(1)
    with pytest.raises(ValueError):
        g.adicionar_aresta(1, 1)


@pytest.mark.parametrize("peso", [-0.1, 1.5, 2.0])
def test_peso_fora_do_intervalo_falha(peso):
    g = Grafo()
    g.adicionar_vertice(1)
    g.adicionar_vertice(2)
    with pytest.raises(ValueError):
        g.adicionar_aresta(1, 2, peso)


def test_remover_aresta(grafo_triangulo):
    g = grafo_triangulo
    g.remover_aresta("A", "B")
    assert not g.existe_aresta("A", "B")
    assert not g.existe_aresta("B", "A")
    assert g.num_arestas() == 2


def test_remover_aresta_inexistente_falha(grafo_triangulo):
    # Após remover A-B, tentar removê-la de novo deve falhar (aresta inexistente).
    g = grafo_triangulo
    g.remover_aresta("A", "B")
    with pytest.raises(ValueError):
        g.remover_aresta("A", "B")


# --------------------------------------------------------------------------- #
# Grau e vizinhos
# --------------------------------------------------------------------------- #
def test_grau(grafo_triangulo):
    g = grafo_triangulo
    assert g.grau("A") == 2
    assert g.grau("B") == 2
    assert g.grau("C") == 2


def test_vizinhos(grafo_triangulo):
    g = grafo_triangulo
    vizinhos = dict(g.vizinhos("B"))
    assert vizinhos == {"A": 0.5, "C": 0.8}


def test_num_arestas(grafo_triangulo):
    assert grafo_triangulo.num_arestas() == 3


def test_grau_vertice_inexistente_falha():
    g = Grafo()
    with pytest.raises(KeyError):
        g.grau("X")


# --------------------------------------------------------------------------- #
# Serialização JSON
# --------------------------------------------------------------------------- #
def test_to_dict_estrutura(grafo_triangulo):
    d = grafo_triangulo.to_dict()
    assert len(d["vertices"]) == 3
    assert len(d["arestas"]) == 3  # cada aresta aparece uma vez


def test_roundtrip_to_from_dict(grafo_triangulo):
    d = grafo_triangulo.to_dict()
    g2 = Grafo.from_dict(d)
    assert g2.num_vertices() == grafo_triangulo.num_vertices()
    assert g2.num_arestas() == grafo_triangulo.num_arestas()
    assert g2.peso("B", "C") == 0.8
    assert g2.existe_aresta("A", "C")


def test_roundtrip_via_json(grafo_triangulo):
    # Garante que o dict é realmente serializável para texto JSON e de volta.
    texto = json.dumps(grafo_triangulo.to_dict())
    g2 = Grafo.from_dict(json.loads(texto))
    assert g2.num_vertices() == 3
    assert g2.num_arestas() == 3


def test_preserva_estado_na_serializacao():
    g = Grafo()
    g.adicionar_vertice(1, "Ana", estado=INFECTADO)
    g.adicionar_vertice(2, "Bia")
    g.adicionar_aresta(1, 2, 0.7)
    g2 = Grafo.from_dict(g.to_dict())
    assert g2.estado(1) == INFECTADO
    assert g2.estado(2) == SUSCETIVEL


# --------------------------------------------------------------------------- #
# Conveniências
# --------------------------------------------------------------------------- #
def test_len_e_contains(grafo_triangulo):
    assert len(grafo_triangulo) == 3
    assert "A" in grafo_triangulo
    assert "Z" not in grafo_triangulo
