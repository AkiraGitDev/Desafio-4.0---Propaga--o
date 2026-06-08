"""Testes do modelo de propagação (``src/simulacao.py``).

Focam em propriedades verificáveis: determinismo via seed, efeito da vacinação,
limites de probabilidade (0 e 1), recuperação e não-mutação do grafo original.
"""

import pytest

from src.grafo import (
    Grafo,
    SUSCETIVEL,
    INFECTADO,
    RECUPERADO,
    VACINADO,
)
from src.simulacao import simular


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture
def grafo_caminho() -> Grafo:
    """Caminho A - B - C - D com pesos máximos (peso 1.0)."""
    g = Grafo()
    for vid in ("A", "B", "C", "D"):
        g.adicionar_vertice(vid)
    g.adicionar_aresta("A", "B", 1.0)
    g.adicionar_aresta("B", "C", 1.0)
    g.adicionar_aresta("C", "D", 1.0)
    return g


@pytest.fixture
def grafo_estrela() -> Grafo:
    """Hub H ligado a P1..P4, todos com peso 1.0."""
    g = Grafo()
    g.adicionar_vertice("H")
    for i in range(1, 5):
        g.adicionar_vertice(f"P{i}")
        g.adicionar_aresta("H", f"P{i}", 1.0)
    return g


# --------------------------------------------------------------------------- #
# Casos-limite de probabilidade
# --------------------------------------------------------------------------- #
def test_prob_zero_ninguem_se_infecta(grafo_estrela):
    res = simular(grafo_estrela, ["H"], prob_base=0.0, passos=5)
    finais = res.estados_finais
    assert finais["H"] == INFECTADO
    assert all(finais[f"P{i}"] == SUSCETIVEL for i in range(1, 5))
    assert res.total_infectados == 1


def test_prob_um_contagia_toda_a_componente(grafo_caminho):
    # Com prob_base=1 e peso=1, a doença avança um nível por passo (como a BFS).
    res = simular(grafo_caminho, ["A"], prob_base=1.0, passos=3)
    finais = res.estados_finais
    assert all(finais[v] == INFECTADO for v in ("A", "B", "C", "D"))
    assert res.total_infectados == 4


def test_prob_um_avanca_uma_onda_por_passo(grafo_caminho):
    # Passo 1: B infecta. Passo 2: C. A frente de onda anda 1 por passo.
    res = simular(grafo_caminho, ["A"], prob_base=1.0, passos=1)
    finais = res.estados_finais
    assert finais["B"] == INFECTADO
    assert finais["C"] == SUSCETIVEL  # ainda não alcançado no passo 1


# --------------------------------------------------------------------------- #
# Determinismo (seed)
# --------------------------------------------------------------------------- #
def test_seed_torna_simulacao_reprodutivel(grafo_estrela):
    r1 = simular(grafo_estrela, ["H"], prob_base=0.5, passos=5, seed=42)
    r2 = simular(grafo_estrela, ["H"], prob_base=0.5, passos=5, seed=42)
    assert r1.estados_finais == r2.estados_finais
    assert r1.curva_infectados() == r2.curva_infectados()


def test_seeds_diferentes_podem_divergir(grafo_estrela):
    # Não é garantido divergir, mas com prob intermediária e muitos nós é típico.
    g = Grafo()
    g.adicionar_vertice("H")
    for i in range(20):
        g.adicionar_vertice(i)
        g.adicionar_aresta("H", i, 0.5)
    r1 = simular(g, ["H"], prob_base=0.5, passos=3, seed=1)
    r2 = simular(g, ["H"], prob_base=0.5, passos=3, seed=2)
    assert r1.total_infectados != r2.total_infectados


# --------------------------------------------------------------------------- #
# Vacinação / contenção
# --------------------------------------------------------------------------- #
def test_vacinado_nao_se_infecta(grafo_caminho):
    # Vacinar B corta a cadeia: C e D ficam protegidos por consequência.
    res = simular(
        grafo_caminho, ["A"], prob_base=1.0, passos=5, vacinados=["B"]
    )
    finais = res.estados_finais
    assert finais["B"] == VACINADO
    assert finais["C"] == SUSCETIVEL
    assert finais["D"] == SUSCETIVEL
    assert res.total_infectados == 1  # só A


def test_vacinar_hub_protege_a_rede(grafo_estrela):
    # Sem vacina, o hub infectaria todos. Mas aqui o hub é o paciente zero...
    # então vacinamos os folhas? Vamos testar o caso de hub paciente-zero vs vacinar folha.
    res = simular(
        grafo_estrela, ["H"], prob_base=1.0, passos=2, vacinados=["P1", "P2"]
    )
    finais = res.estados_finais
    assert finais["P1"] == VACINADO
    assert finais["P2"] == VACINADO
    assert finais["P3"] == INFECTADO
    assert finais["P4"] == INFECTADO


def test_paciente_zero_vacinado_e_erro(grafo_caminho):
    with pytest.raises(ValueError):
        simular(grafo_caminho, ["A"], prob_base=1.0, passos=3, vacinados=["A"])


# --------------------------------------------------------------------------- #
# Recuperação (modelo SIR completo)
# --------------------------------------------------------------------------- #
def test_recuperacao_apos_duracao(grafo_caminho):
    # duracao_infeccao=1: quem infecta num passo, recupera no passo seguinte.
    res = simular(
        grafo_caminho, ["A"], prob_base=1.0, passos=4, duracao_infeccao=1
    )
    finais = res.estados_finais
    # Ao final, a frente passou e os primeiros já se recuperaram.
    assert finais["A"] == RECUPERADO
    assert RECUPERADO in finais.values()


def test_sem_duracao_ninguem_recupera(grafo_caminho):
    res = simular(grafo_caminho, ["A"], prob_base=1.0, passos=5)
    assert RECUPERADO not in res.estados_finais.values()


# --------------------------------------------------------------------------- #
# Pureza: não mutar o grafo original
# --------------------------------------------------------------------------- #
def test_simulacao_nao_altera_grafo(grafo_caminho):
    estados_antes = {v: grafo_caminho.estado(v) for v in grafo_caminho.vertices()}
    simular(grafo_caminho, ["A"], prob_base=1.0, passos=3)
    estados_depois = {v: grafo_caminho.estado(v) for v in grafo_caminho.vertices()}
    assert estados_antes == estados_depois
    assert all(e == SUSCETIVEL for e in estados_depois.values())


# --------------------------------------------------------------------------- #
# Histórico / curva
# --------------------------------------------------------------------------- #
def test_historico_comeca_no_passo_zero(grafo_caminho):
    res = simular(grafo_caminho, ["A"], prob_base=0.0, passos=3)
    assert res.historico[0].passo == 0
    assert res.historico[0].contagem.get(INFECTADO) == 1


def test_curva_infectados_tamanho(grafo_estrela):
    res = simular(grafo_estrela, ["H"], prob_base=0.0, passos=4)
    # prob 0 não gera novos infectados, então a simulação encerra cedo.
    curva = res.curva_infectados()
    assert curva[0] == 1
    assert all(x == 1 for x in curva)


def test_multiplos_pacientes_zero(grafo_caminho):
    res = simular(grafo_caminho, ["A", "D"], prob_base=1.0, passos=2)
    assert res.historico[0].contagem.get(INFECTADO) == 2
    assert res.estados_finais["A"] == INFECTADO
    assert res.estados_finais["D"] == INFECTADO


def test_parametros_invalidos():
    g = Grafo()
    g.adicionar_vertice("A")
    with pytest.raises(ValueError):
        simular(g, ["A"], prob_base=1.5, passos=3)
    with pytest.raises(ValueError):
        simular(g, ["A"], prob_base=0.5, passos=-1)
    with pytest.raises(ValueError):
        simular(g, ["Z"], prob_base=0.5, passos=3)  # paciente zero inexistente
