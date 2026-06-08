"""Ponte de visualização: converte nosso :class:`Grafo` em um ``pyvis.Network``.

Este é o **único** módulo autorizado a tocar em bibliotecas externas de grafo
(pyvis e, se conveniente, networkx). A lógica do projeto (grafo, algoritmos,
simulação) permanece independente.

O pyvis gera um HTML interativo (nós arrastáveis) que o Streamlit embute na
página. Os nós são coloridos pelo estado epidemiológico de cada pessoa.
"""

from __future__ import annotations

import networkx as nx  # permitido APENAS aqui (ponte de visualização)
from pyvis.network import Network

from src.grafo import (
    Grafo,
    SUSCETIVEL,
    INFECTADO,
    RECUPERADO,
    VACINADO,
    ISOLADO,
)

# Pessoas protegidas (vacinadas/isoladas) viram "barreiras": formato quadrado
# para destacar visualmente que bloqueiam a propagação. As demais são círculos.
_ESTADOS_BARREIRA = frozenset({VACINADO, ISOLADO})

# Paleta por estado (combina com a legenda da UI). Tons saturados e vibrantes
# para facilitar a identificação rápida do estado de cada pessoa.
CORES_ESTADO: dict = {
    SUSCETIVEL: "#90a4ae",  # cinza-azulado — pode ser contagiado
    INFECTADO: "#ff1744",   # vermelho vibrante — doente, transmite
    RECUPERADO: "#00e676",  # verde neon — imune
    VACINADO: "#2979ff",    # azul vibrante — protegido
    ISOLADO: "#ff9100",     # laranja vibrante — em quarentena
}

# Cor da borda de cada nó (um tom mais escuro do preenchimento, para contraste).
CORES_BORDA: dict = {
    SUSCETIVEL: "#546e7a",
    INFECTADO: "#b2102f",
    RECUPERADO: "#00b248",
    VACINADO: "#1565c0",
    ISOLADO: "#c56200",
}

# Rótulo legível de cada estado (para o tooltip).
_ROTULO_ESTADO: dict = {
    SUSCETIVEL: "Suscetível",
    INFECTADO: "Infectado",
    RECUPERADO: "Recuperado",
    VACINADO: "Vacinado",
    ISOLADO: "Isolado",
}


def calcular_posicoes(grafo: Grafo, *, seed: int = 42, escala: float = 1000.0) -> dict:
    """Calcula posições 2D fixas para os vértices (layout de molas).

    Usado para **animação**: com posições fixas, os nós não "pulam" entre os
    quadros e a onda de contágio fica visível. Usa o ``spring_layout`` do
    networkx (esta é a ponte de visualização — único lugar onde networkx é
    permitido fora dos testes).

    Args:
        grafo: rede a posicionar.
        seed: semente do layout (posições reprodutíveis).
        escala: extensão do layout em pixels (maior = nós mais espaçados).

    Returns:
        dict ``{id_vertice: (x, y)}`` em coordenadas de tela.

    Complexidade: dominada pelo ``spring_layout`` do networkx.
    """
    g = nx.Graph()
    g.add_nodes_from(grafo.vertices())
    for a in grafo.to_dict()["arestas"]:
        g.add_edge(a["origem"], a["destino"], weight=a["peso"])
    # `scale` já devolve coordenadas em [-escala, escala]; mais iterações
    # desembaraçam melhor o grafo (menos sobreposição).
    pos = nx.spring_layout(
        g, seed=seed, weight="weight", scale=escala, iterations=200
    )
    return {vid: (float(x), float(y)) for vid, (x, y) in pos.items()}


def montar_pyvis(
    grafo: Grafo,
    niveis: dict | None = None,
    *,
    altura: str = "600px",
    largura: str = "100%",
    fisica: bool = True,
    posicoes: dict | None = None,
    destacar: set | None = None,
) -> Network:
    """Constrói um ``pyvis.Network`` a partir do nosso grafo.

    Args:
        grafo: a rede de contatos a desenhar.
        niveis: dict opcional ``{vertice: nivel}`` (saída da BFS). Quando
            fornecido, vira parte do tooltip ("Onda N") e ajusta o tamanho do
            nó — útil para visualizar as camadas de contágio.
        altura: altura do canvas (CSS).
        largura: largura do canvas (CSS).
        fisica: se ``True``, ativa a simulação física (nós se reorganizam).
        posicoes: dict opcional ``{vertice: (x, y)}`` (ver :func:`calcular_posicoes`).
            Quando fornecido, os nós ficam **fixos** nessas posições e a física é
            desligada — essencial para animar a propagação sem que os nós pulem.
        destacar: conjunto opcional de vértices a realçar com **brilho dourado**
            (usado para piscar os recém-infectados de cada passo na animação).

    Returns:
        Um objeto :class:`pyvis.network.Network` pronto para ser exportado em
        HTML (use :func:`gerar_html`).

    Complexidade: O(V + E) — adiciona cada vértice e aresta uma vez.
    """
    rede = Network(
        height=altura,
        width=largura,
        bgcolor="#ffffff",
        font_color="#222222",
        directed=False,
        notebook=False,
        cdn_resources="in_line",  # embute libs no HTML (funciona offline)
    )
    # Mantemos a física ligada (espaça bem, curva as arestas e ajusta o zoom).
    # Com `posicoes`, cada nó é "pinado" (fixed) mais abaixo, então não se move
    # entre os quadros da animação, mas o vis.js ainda centraliza a rede.
    if posicoes is not None or fisica:
        rede.barnes_hut()  # layout com repulsão, bom para destacar hubs
    else:
        rede.toggle_physics(False)

    # --- Vértices (pessoas) ---
    for vid in grafo.vertices():
        estado = grafo.estado(vid)
        nome = grafo.nome(vid)
        grau = grafo.grau(vid)

        # Tamanho do nó cresce com o grau (hubs ficam visualmente maiores).
        tamanho = 14 + 3 * grau

        # Tooltip com os detalhes da pessoa.
        partes_tooltip = [
            f"<b>{nome}</b> (id {vid})",
            f"Estado: {_ROTULO_ESTADO.get(estado, estado)}",
            f"Contatos: {grau}",
        ]
        if niveis is not None and vid in niveis:
            partes_tooltip.append(f"Onda (BFS): {niveis[vid]}")
        tooltip = "<br>".join(partes_tooltip)

        cor_fundo = CORES_ESTADO.get(estado, "#90a4ae")
        cor_borda = CORES_BORDA.get(estado, "#546e7a")

        # Vacinados/isolados viram quadrados (barreiras); os demais, círculos.
        formato = "square" if estado in _ESTADOS_BARREIRA else "dot"

        # Posição fixa (para animação): o nó é "pinado" nas coordenadas, mas a
        # física continua ligada para o vis.js centralizar e curvar as arestas.
        extra = {}
        if posicoes is not None and vid in posicoes:
            x, y = posicoes[vid]
            extra = {"x": x, "y": y, "fixed": {"x": True, "y": True}}

        # Recém-infectados ganham brilho dourado + borda destacada (piscam no
        # quadro em que foram contagiados).
        realcar = destacar is not None and vid in destacar
        if realcar:
            cor_borda = "#ffc400"  # borda dourada
            largura_borda = 5
            extra["shadow"] = {
                "enabled": True,
                "color": "#ffd600",
                "size": 22,
                "x": 0,
                "y": 0,
            }
        else:
            largura_borda = 2

        rede.add_node(
            vid,
            label=nome,
            title=tooltip,
            shape=formato,
            # Cor como dict: preenchimento + borda + destaque ao passar o mouse.
            color={
                "background": cor_fundo,
                "border": cor_borda,
                "highlight": {"background": cor_fundo, "border": "#000000"},
            },
            size=tamanho,
            borderWidth=largura_borda,
            # Rótulo legível, com contorno branco para destacar do fundo/aresta.
            font={"size": 14, "face": "arial", "bold": True, "strokeWidth": 3,
                  "strokeColor": "#ffffff"},
            **extra,
        )

    # --- Arestas (contatos) ---
    # Cada aresta aparece uma única vez (usamos to_dict para o par não ordenado).
    for a in grafo.to_dict()["arestas"]:
        peso = a["peso"]
        rede.add_edge(
            a["origem"],
            a["destino"],
            value=peso,                 # espessura proporcional ao peso
            title=f"Peso do contato: {peso:.2f}",
            color="#9aa5ad",
        )

    # Com nós fixos (posições), as arestas "dynamic" (padrão) usam nós de apoio
    # controlados pela física e ficam emaranhadas. Trocamos para "continuous":
    # curvas calculadas geometricamente, sem apoio físico — limpas e estáveis.
    if posicoes is not None:
        rede.set_edge_smooth("continuous")

    return rede


def gerar_html(rede: Network) -> str:
    """Retorna o HTML completo da rede pyvis como string (para o Streamlit).

    Usa ``generate_html`` em vez de gravar em disco — assim o app pode embutir
    direto com ``st.components.v1.html`` sem arquivos temporários.

    Complexidade: O(V + E).
    """
    return rede.generate_html(notebook=False)


def legenda() -> dict:
    """Retorna ``{rotulo_legivel: cor_hex}`` para montar a legenda na UI.

    Complexidade: O(1) (número fixo de estados).
    """
    return {_ROTULO_ESTADO[estado]: cor for estado, cor in CORES_ESTADO.items()}
