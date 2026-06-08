"""Modelo de propagação da epidemia (SIR simplificado) sobre o grafo de contatos.

Combina a ideia de **ondas da BFS** (a doença avança em camadas a cada passo)
com **probabilidade de transmissão** dependente do peso do contato.

Modelo SIR simplificado:
- **S** (SUSCETIVEL): pode ser contagiado.
- **I** (INFECTADO): contagia vizinhos suscetíveis.
- **R** (RECUPERADO): já passou pela doença; não contagia nem é contagiado.
- Pessoas **VACINADO**/**ISOLADO** não contraem nem transmitem (contenção).

Regra de contágio: a cada passo, cada pessoa INFECTADA tenta contagiar cada
vizinho SUSCETIVEL com probabilidade ``prob_base * peso_da_aresta``.

A simulação é **pura**: NÃO altera os estados do grafo recebido. Trabalha sobre
uma cópia interna dos estados e devolve o histórico. Aceita ``seed`` para ser
reprodutível (essencial para a apresentação não mudar a cada clique).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Iterable

from src.grafo import (
    Grafo,
    SUSCETIVEL,
    INFECTADO,
    RECUPERADO,
    VACINADO,
    ISOLADO,
)

# Estados que bloqueiam contágio e transmissão (contenção).
_ESTADOS_PROTEGIDOS = frozenset({VACINADO, ISOLADO})


@dataclass
class PassoSimulacao:
    """Fotografia (snapshot) da epidemia em um passo da simulação.

    Attributes:
        passo: índice do passo (0 = estado inicial).
        estados: dict ``{vertice: estado}`` naquele instante.
        contagem: dict ``{estado: quantidade}`` (para a curva epidêmica).
        novos_infectados: lista de vértices infectados NESTE passo.
    """

    passo: int
    estados: dict
    contagem: dict
    novos_infectados: list = field(default_factory=list)


@dataclass
class ResultadoSimulacao:
    """Resultado completo de uma simulação.

    Attributes:
        historico: lista de :class:`PassoSimulacao`, um por passo (inclui o 0).
        pacientes_zero: vértices usados como origem da infecção.
        total_infectados: nº de pessoas que ficaram infectadas em algum momento
            (inclui as que depois se recuperaram).
    """

    historico: list
    pacientes_zero: list
    total_infectados: int

    @property
    def estados_finais(self) -> dict:
        """Atalho para os estados no último passo simulado."""
        return self.historico[-1].estados

    def curva_infectados(self) -> list[int]:
        """Série ``[nº de infectados em cada passo]`` — pronta para plotar."""
        return [p.contagem.get(INFECTADO, 0) for p in self.historico]


def _contar_estados(estados: dict) -> dict:
    """Conta quantas pessoas há em cada estado. Complexidade: O(V)."""
    contagem: dict = {}
    for estado in estados.values():
        contagem[estado] = contagem.get(estado, 0) + 1
    return contagem


def simular(
    grafo: Grafo,
    pacientes_zero: Iterable,
    prob_base: float,
    passos: int,
    vacinados: Iterable | None = None,
    *,
    seed: int | None = None,
    duracao_infeccao: int | None = None,
) -> ResultadoSimulacao:
    """Simula a propagação da doença a partir de um ou mais pacientes zero.

    Args:
        grafo: rede de contatos (não é modificada).
        pacientes_zero: vértices onde a infecção começa.
        prob_base: probabilidade base de transmissão por contato, em [0.0, 1.0].
            A chance real em cada aresta é ``prob_base * peso``.
        passos: número de passos (gerações) a simular.
        vacinados: vértices protegidos (não contraem nem transmitem). Opcional.
        seed: semente do gerador aleatório, para reprodutibilidade. Opcional.
        duracao_infeccao: nº de passos que uma pessoa fica INFECTADA antes de
            virar RECUPERADO. Se ``None``, a pessoa permanece infectada até o fim
            (modelo SI). Opcional.

    Returns:
        Um :class:`ResultadoSimulacao` com o histórico passo a passo.

    Raises:
        ValueError: parâmetros inválidos (prob fora de [0,1], passos negativo,
            paciente zero também vacinado, ou vértice inexistente).

    Complexidade: **O(passos * (V + E))** no pior caso — a cada passo varremos,
    no total, todos os infectados e suas arestas.
    """
    if not 0.0 <= prob_base <= 1.0:
        raise ValueError(f"prob_base deve estar em [0.0, 1.0]; recebido {prob_base!r}.")
    if passos < 0:
        raise ValueError("passos não pode ser negativo.")

    pacientes_zero = list(pacientes_zero)
    vacinados = set(vacinados or [])

    # Validações de coerência.
    for vid in pacientes_zero:
        if not grafo.existe_vertice(vid):
            raise ValueError(f"Paciente zero {vid!r} não existe no grafo.")
    for vid in vacinados:
        if not grafo.existe_vertice(vid):
            raise ValueError(f"Vacinado {vid!r} não existe no grafo.")
    conflito = set(pacientes_zero) & vacinados
    if conflito:
        raise ValueError(f"Vértices não podem ser paciente zero e vacinado: {conflito}.")

    rng = random.Random(seed)

    # Estado inicial: todos SUSCETIVEL, exceto vacinados e pacientes zero.
    estados: dict = {vid: SUSCETIVEL for vid in grafo.vertices()}
    for vid in vacinados:
        estados[vid] = VACINADO
    for vid in pacientes_zero:
        estados[vid] = INFECTADO

    # Conta há quantos passos cada pessoa está infectada (para a recuperação).
    tempo_infectado: dict = {vid: 0 for vid in pacientes_zero}
    ja_infectados: set = set(pacientes_zero)  # acumulado histórico

    historico: list = [
        PassoSimulacao(
            passo=0,
            estados=dict(estados),
            contagem=_contar_estados(estados),
            novos_infectados=list(pacientes_zero),
        )
    ]

    for passo in range(1, passos + 1):
        infectados_atuais = [v for v, e in estados.items() if e == INFECTADO]

        # 1) Tentativas de contágio a partir de cada infectado atual.
        novos: set = set()
        for v in infectados_atuais:
            for vizinho, peso in grafo.vizinhos(v):
                if estados[vizinho] != SUSCETIVEL:
                    continue  # já infectado, recuperado, vacinado ou isolado
                if rng.random() < prob_base * peso:
                    novos.add(vizinho)

        # 2) Recuperação dos infectados que atingiram a duração da infecção.
        if duracao_infeccao is not None:
            for v in infectados_atuais:
                tempo_infectado[v] += 1
                if tempo_infectado[v] >= duracao_infeccao:
                    estados[v] = RECUPERADO

        # 3) Efetiva os novos infectados (só agem no próximo passo).
        for v in novos:
            estados[v] = INFECTADO
            tempo_infectado[v] = 0
            ja_infectados.add(v)

        historico.append(
            PassoSimulacao(
                passo=passo,
                estados=dict(estados),
                contagem=_contar_estados(estados),
                novos_infectados=sorted(novos, key=str),
            )
        )

        # Encerra cedo se não há mais ninguém para transmitir.
        if not any(e == INFECTADO for e in estados.values()):
            break

    return ResultadoSimulacao(
        historico=historico,
        pacientes_zero=pacientes_zero,
        total_infectados=len(ja_infectados),
    )
