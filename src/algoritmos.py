"""Algoritmos de grafo implementados **manualmente** sobre a classe :class:`Grafo`.

Nenhuma função aqui usa ``networkx`` — ele só aparece nos testes como "fonte da
verdade" para validar nossos resultados.

Algoritmos:
- :func:`bfs`  — busca em largura (núcleo do projeto: modela ondas de contágio).
- :func:`dfs`  — busca em profundidade.
- :func:`centralidade_grau` — aponta os "super-espalhadores".
- :func:`componentes_conexas` — agrupa pessoas que podem se contagiar entre si.

Notação de complexidade: V = nº de vértices, E = nº de arestas.
"""

from __future__ import annotations

from collections import deque

from src.grafo import Grafo


# --------------------------------------------------------------------------- #
# BFS — Busca em Largura (Breadth-First Search)
# --------------------------------------------------------------------------- #
def bfs(grafo: Grafo, origem) -> tuple[dict, list]:
    """Percorre o grafo em largura a partir de ``origem``.

    A BFS visita os vértices em **camadas (níveis)**: primeiro a origem (nível 0),
    depois todos os seus contatos diretos (nível 1), depois os contatos dos
    contatos (nível 2), e assim por diante. Cada nível corresponde a uma
    "geração" de contágio — por isso a BFS modela tão bem a propagação por ondas.

    Usa uma **fila** (``collections.deque``): garante que processamos todos os
    vértices de um nível antes de avançar para o próximo.

    Args:
        grafo: o grafo a percorrer.
        origem: vértice de partida (deve existir).

    Returns:
        Uma tupla ``(niveis, ordem)``:
        - ``niveis``: dict ``{vertice: distancia_em_saltos_ate_a_origem}``.
        - ``ordem``: lista com os vértices na ordem em que foram visitados.

    Raises:
        KeyError: se ``origem`` não existe no grafo.

    Complexidade: **O(V + E)** — cada vértice entra na fila uma vez e cada
    aresta é examinada no máximo duas vezes (uma por extremidade).
    """
    if not grafo.existe_vertice(origem):
        raise KeyError(f"Vértice {origem!r} não existe.")

    niveis: dict = {origem: 0}
    ordem: list = []
    fila: deque = deque([origem])

    while fila:
        atual = fila.popleft()          # remove da frente da fila (FIFO)
        ordem.append(atual)
        for vizinho, _peso in grafo.vizinhos(atual):
            if vizinho not in niveis:   # ainda não visitado/enfileirado
                niveis[vizinho] = niveis[atual] + 1
                fila.append(vizinho)    # adiciona ao fim da fila

    return niveis, ordem


# --------------------------------------------------------------------------- #
# DFS — Busca em Profundidade (Depth-First Search)
# --------------------------------------------------------------------------- #
def dfs(grafo: Grafo, origem) -> list:
    """Percorre o grafo em profundidade a partir de ``origem``.

    DFS mergulha o mais fundo possível por um caminho antes
    de retroceder. Implementada aqui de forma **iterativa** com uma **pilha**
    (evita estouro de recursão em grafos grandes).

    Args:
        grafo: o grafo a percorrer.
        origem: vértice de partida (deve existir).

    Returns:
        Lista com os vértices na ordem em que foram visitados.

    Raises:
        KeyError: se ``origem`` não existe no grafo.

    Complexidade: **O(V + E)**.
    """
    if not grafo.existe_vertice(origem):
        raise KeyError(f"Vértice {origem!r} não existe.")

    visitados: set = set()
    ordem: list = []
    pilha: list = [origem]

    while pilha:
        atual = pilha.pop()             # remove do topo da pilha (LIFO)
        if atual in visitados:
            continue
        visitados.add(atual)
        ordem.append(atual)
        # Empilha vizinhos em ordem reversa para visitar o primeiro deles antes.
        vizinhos = [v for v, _peso in grafo.vizinhos(atual)]
        for vizinho in reversed(vizinhos):
            if vizinho not in visitados:
                pilha.append(vizinho)

    return ordem


# --------------------------------------------------------------------------- #
# Centralidade de grau — quem são os super-espalhadores?
# --------------------------------------------------------------------------- #
def centralidade_grau(grafo: Grafo) -> list[tuple]:
    """Calcula o grau de cada pessoa e ordena do mais para o menos conectado.

    O grau é a métrica de centralidade mais simples: quanto mais contatos uma
    pessoa tem, maior seu potencial de espalhar a doença. As primeiras posições
    são as candidatas naturais à vacinação/isolamento.

    Args:
        grafo: o grafo a analisar.

    Returns:
        Lista de tuplas ``(vertice, grau)`` ordenada por grau decrescente.
        Empates são desfeitos por ``str(vertice)`` para resultado determinístico.

    Complexidade: **O(V log V)** — calcular os graus é O(V); o gargalo é a
    ordenação final.
    """
    graus = [(vid, grafo.grau(vid)) for vid in grafo.vertices()]
    graus.sort(key=lambda par: (-par[1], str(par[0])))
    return graus


# --------------------------------------------------------------------------- #
# Componentes conexas (diferencial) — ilhas de contágio
# --------------------------------------------------------------------------- #
def componentes_conexas(grafo: Grafo) -> list[list]:
    """Encontra as componentes conexas do grafo usando BFS repetida.

    Duas pessoas estão na mesma componente se existe algum caminho de contatos
    entre elas. Uma epidemia iniciada em uma componente **não** alcança pessoas
    de outra componente — é um insight epidemiológico direto.

    Args:
        grafo: o grafo a analisar.

    Returns:
        Lista de componentes; cada componente é uma lista de vértices.

    Complexidade: **O(V + E)** — cada vértice e aresta é visitado uma única vez
    no total, somando todas as buscas.
    """
    visitados: set = set()
    componentes: list = []

    for inicio in grafo.vertices():
        if inicio in visitados:
            continue
        # BFS local para coletar todos os alcançáveis a partir de `inicio`.
        componente: list = []
        fila: deque = deque([inicio])
        visitados.add(inicio)
        while fila:
            atual = fila.popleft()
            componente.append(atual)
            for vizinho, _peso in grafo.vizinhos(atual):
                if vizinho not in visitados:
                    visitados.add(vizinho)
                    fila.append(vizinho)
        componentes.append(componente)

    return componentes
