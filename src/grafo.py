"""Estrutura de dados central do projeto: a classe :class:`Grafo`.

Implementação **própria** de um grafo **não direcionado e ponderado** usando
**lista de adjacência**. É o coração do trabalho acadêmico e, por isso, NÃO
importa ``networkx`` nem qualquer biblioteca de grafos — tudo é feito à mão.

Modelagem do domínio (epidemia):
- Cada **vértice** é uma pessoa (``id``, ``nome``, ``estado``).
- Cada **aresta** é um contato entre duas pessoas, com um ``peso`` em [0.0, 1.0]
  representando a intensidade/frequência do contato (probabilidade de transmissão).

Estrutura interna:
- ``_vertices``: ``dict {id: {"nome": str, "estado": str}}`` — atributos de cada pessoa.
- ``_adjacencia``: ``dict {id: {vizinho: peso}}`` — lista de adjacência. Usamos um
  ``dict`` interno (em vez de lista de tuplas) para que checar/atualizar/remover
  uma aresta seja O(1) em média; ainda assim é conceitualmente uma lista de adjacência.

Convenção de estados (modelo SIR simplificado + contenção).
"""

from __future__ import annotations

from typing import Iterable, Iterator

# --- Estados possíveis de uma pessoa (vértice) ---------------------------------
SUSCETIVEL = "SUSCETIVEL"
INFECTADO = "INFECTADO"
RECUPERADO = "RECUPERADO"
VACINADO = "VACINADO"
ISOLADO = "ISOLADO"

ESTADOS_VALIDOS = frozenset(
    {SUSCETIVEL, INFECTADO, RECUPERADO, VACINADO, ISOLADO}
)


class Grafo:
    """Grafo não direcionado e ponderado via lista de adjacência.

    Cada vértice representa uma pessoa e cada aresta um contato (mútuo, por isso
    não direcionado). O peso da aresta modela a chance de transmissão no contato.
    """

    def __init__(self) -> None:
        """Cria um grafo vazio.

        Complexidade: O(1).
        """
        # id -> {"nome": ..., "estado": ...}
        self._vertices: dict = {}
        # id -> {vizinho: peso}  (lista de adjacência com acesso O(1) à aresta)
        self._adjacencia: dict = {}

    # ------------------------------------------------------------------ #
    # Vértices
    # ------------------------------------------------------------------ #
    def adicionar_vertice(
        self, id, nome: str | None = None, estado: str = SUSCETIVEL
    ) -> None:
        """Adiciona uma pessoa (vértice) ao grafo.

        Args:
            id: identificador único da pessoa (int ou str).
            nome: rótulo legível. Se ``None``, usa ``str(id)``.
            estado: estado inicial (padrão ``SUSCETIVEL``).

        Raises:
            ValueError: se o vértice já existe ou o estado é inválido.

        Complexidade: O(1) em média (inserção em dict).
        """
        if id in self._vertices:
            raise ValueError(f"Vértice {id!r} já existe.")
        if estado not in ESTADOS_VALIDOS:
            raise ValueError(
                f"Estado inválido: {estado!r}. Use um de {sorted(ESTADOS_VALIDOS)}."
            )
        self._vertices[id] = {
            "nome": str(id) if nome is None else nome,
            "estado": estado,
        }
        self._adjacencia[id] = {}

    def remover_vertice(self, id) -> None:
        """Remove uma pessoa e todas as suas conexões.

        Args:
            id: identificador da pessoa a remover.

        Raises:
            KeyError: se o vértice não existe.

        Complexidade: O(grau(id)) — remove a referência em cada vizinho.
        """
        if id not in self._vertices:
            raise KeyError(f"Vértice {id!r} não existe.")
        # Remove esta pessoa da lista de adjacência de cada vizinho.
        for vizinho in self._adjacencia[id]:
            del self._adjacencia[vizinho][id]
        del self._adjacencia[id]
        del self._vertices[id]

    def existe_vertice(self, id) -> bool:
        """Retorna ``True`` se o vértice existe. Complexidade: O(1)."""
        return id in self._vertices

    def nome(self, id) -> str:
        """Retorna o nome (rótulo) de uma pessoa. Complexidade: O(1)."""
        self._exigir_vertice(id)
        return self._vertices[id]["nome"]

    def estado(self, id) -> str:
        """Retorna o estado atual de uma pessoa. Complexidade: O(1)."""
        self._exigir_vertice(id)
        return self._vertices[id]["estado"]

    def definir_estado(self, id, estado: str) -> None:
        """Atualiza o estado (SUSCETIVEL/INFECTADO/...) de uma pessoa.

        Raises:
            KeyError: se o vértice não existe.
            ValueError: se o estado é inválido.

        Complexidade: O(1).
        """
        self._exigir_vertice(id)
        if estado not in ESTADOS_VALIDOS:
            raise ValueError(
                f"Estado inválido: {estado!r}. Use um de {sorted(ESTADOS_VALIDOS)}."
            )
        self._vertices[id]["estado"] = estado

    def vertices(self) -> list:
        """Retorna a lista de ids de todos os vértices. Complexidade: O(V)."""
        return list(self._vertices.keys())

    # ------------------------------------------------------------------ #
    # Arestas
    # ------------------------------------------------------------------ #
    def adicionar_aresta(self, id1, id2, peso: float = 1.0) -> None:
        """Adiciona (ou atualiza) um contato entre duas pessoas.

        Como o grafo é não direcionado, a aresta é registrada nos dois sentidos.
        Se a aresta já existir, o peso é atualizado.

        Args:
            id1, id2: pessoas conectadas. Devem existir e ser distintas.
            peso: intensidade do contato, em [0.0, 1.0].

        Raises:
            KeyError: se algum dos vértices não existe.
            ValueError: se ``id1 == id2`` (laço) ou peso fora de [0, 1].

        Complexidade: O(1) em média.
        """
        self._exigir_vertice(id1)
        self._exigir_vertice(id2)
        if id1 == id2:
            raise ValueError("Não são permitidos laços (aresta de um vértice nele mesmo).")
        if not 0.0 <= peso <= 1.0:
            raise ValueError(f"Peso deve estar em [0.0, 1.0]; recebido {peso!r}.")
        self._adjacencia[id1][id2] = peso
        self._adjacencia[id2][id1] = peso

    def remover_aresta(self, id1, id2) -> None:
        """Remove o contato entre duas pessoas (nos dois sentidos).

        Raises:
            KeyError: se algum vértice não existe.
            ValueError: se a aresta não existe.

        Complexidade: O(1) em média.
        """
        self._exigir_vertice(id1)
        self._exigir_vertice(id2)
        if id2 not in self._adjacencia[id1]:
            raise ValueError(f"Aresta {id1!r}–{id2!r} não existe.")
        del self._adjacencia[id1][id2]
        del self._adjacencia[id2][id1]

    def existe_aresta(self, id1, id2) -> bool:
        """Retorna ``True`` se há contato entre as duas pessoas.

        Complexidade: O(1) em média.
        """
        return (
            id1 in self._adjacencia
            and id2 in self._adjacencia[id1]
        )

    def peso(self, id1, id2) -> float:
        """Retorna o peso da aresta entre ``id1`` e ``id2``.

        Raises:
            ValueError: se a aresta não existe.

        Complexidade: O(1) em média.
        """
        if not self.existe_aresta(id1, id2):
            raise ValueError(f"Aresta {id1!r}–{id2!r} não existe.")
        return self._adjacencia[id1][id2]

    def vizinhos(self, id) -> list[tuple]:
        """Retorna os vizinhos de uma pessoa como lista de ``(vizinho, peso)``.

        Raises:
            KeyError: se o vértice não existe.

        Complexidade: O(grau(id)).
        """
        self._exigir_vertice(id)
        return list(self._adjacencia[id].items())

    # ------------------------------------------------------------------ #
    # Métricas simples
    # ------------------------------------------------------------------ #
    def grau(self, id) -> int:
        """Retorna o grau (número de contatos) de uma pessoa.

        Raises:
            KeyError: se o vértice não existe.

        Complexidade: O(1).
        """
        self._exigir_vertice(id)
        return len(self._adjacencia[id])

    def num_vertices(self) -> int:
        """Número total de pessoas. Complexidade: O(1)."""
        return len(self._vertices)

    def num_arestas(self) -> int:
        """Número total de contatos (cada aresta contada uma vez).

        Complexidade: O(V) — soma dos graus dividida por 2.
        """
        total_direcionado = sum(len(viz) for viz in self._adjacencia.values())
        return total_direcionado // 2

    # ------------------------------------------------------------------ #
    # Serialização (salvar/carregar JSON)
    # ------------------------------------------------------------------ #
    def to_dict(self) -> dict:
        """Serializa o grafo para um ``dict`` pronto para virar JSON.

        Formato::

            {
              "vertices": [{"id": ..., "nome": ..., "estado": ...}, ...],
              "arestas":  [{"origem": ..., "destino": ..., "peso": ...}, ...]
            }

        Cada aresta aparece **uma única vez** (par não ordenado).

        Complexidade: O(V + E).
        """
        vertices = [
            {"id": vid, "nome": dados["nome"], "estado": dados["estado"]}
            for vid, dados in self._vertices.items()
        ]
        arestas = []
        vistos: set = set()
        for origem, vizinhos in self._adjacencia.items():
            for destino, peso in vizinhos.items():
                chave = frozenset((origem, destino))
                if chave in vistos:
                    continue
                vistos.add(chave)
                arestas.append({"origem": origem, "destino": destino, "peso": peso})
        return {"vertices": vertices, "arestas": arestas}

    @classmethod
    def from_dict(cls, dados: dict) -> "Grafo":
        """Reconstrói um :class:`Grafo` a partir do dict produzido por :meth:`to_dict`.

        Complexidade: O(V + E).
        """
        grafo = cls()
        for v in dados.get("vertices", []):
            grafo.adicionar_vertice(
                v["id"], v.get("nome"), v.get("estado", SUSCETIVEL)
            )
        for a in dados.get("arestas", []):
            grafo.adicionar_aresta(a["origem"], a["destino"], a.get("peso", 1.0))
        return grafo

    # ------------------------------------------------------------------ #
    # Conveniências (dunder)
    # ------------------------------------------------------------------ #
    def __contains__(self, id) -> bool:
        return id in self._vertices

    def __len__(self) -> int:
        return len(self._vertices)

    def __iter__(self) -> Iterator:
        return iter(self._vertices)

    def __repr__(self) -> str:
        return f"Grafo(vertices={self.num_vertices()}, arestas={self.num_arestas()})"

    # ------------------------------------------------------------------ #
    # Helpers privados
    # ------------------------------------------------------------------ #
    def _exigir_vertice(self, id) -> None:
        """Levanta ``KeyError`` se o vértice não existe (uso interno)."""
        if id not in self._vertices:
            raise KeyError(f"Vértice {id!r} não existe.")
