"""Valida a rede de exemplo em ``data/exemplo_rede.json``.

Garante que o arquivo carrega via :meth:`Grafo.from_dict`, que a rede é conexa
(a epidemia consegue, em tese, atingir todo mundo) e que os hubs esperados
realmente são os mais conectados.
"""

import json
from pathlib import Path

import pytest

from src.grafo import Grafo, SUSCETIVEL
from src.algoritmos import componentes_conexas, centralidade_grau

CAMINHO_REDE = Path(__file__).resolve().parent.parent / "data" / "exemplo_rede.json"


@pytest.fixture
def rede() -> Grafo:
    with open(CAMINHO_REDE, encoding="utf-8") as f:
        return Grafo.from_dict(json.load(f))


def test_rede_carrega(rede):
    assert rede.num_vertices() == 20
    assert rede.num_arestas() == 29


def test_todos_comecam_suscetiveis(rede):
    assert all(rede.estado(v) == SUSCETIVEL for v in rede.vertices())


def test_rede_e_conexa(rede):
    # Uma única componente => a doença pode alcançar qualquer pessoa.
    assert len(componentes_conexas(rede)) == 1


def test_hubs_sao_os_mais_centrais(rede):
    ranking = centralidade_grau(rede)
    top3 = {vid for vid, _grau in ranking[:3]}
    # Tiago (20), Joao (10) e Mariana (13) sao os super-espalhadores planejados.
    assert top3 == {20, 10, 13}


def test_pesos_no_intervalo_valido(rede):
    d = rede.to_dict()
    assert all(0.0 <= a["peso"] <= 1.0 for a in d["arestas"])
