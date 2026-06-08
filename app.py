"""Interface interativa (Streamlit) do simulador de propagação de epidemia.

Executar com::

    streamlit run app.py

A construção é incremental:
- PARTE 1 (este passo): construir/editar o grafo e visualizá-lo.
- PARTE 2 (próximo): simular a propagação (curva epidêmica + centralidade).
- PARTE 3 (próximo): painel de contenção (vacinar/isolar e re-simular).

Toda a lógica vive em ``src/``; aqui só cuidamos da UI e do estado da sessão.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.grafo import Grafo, SUSCETIVEL, INFECTADO, RECUPERADO
from src.algoritmos import centralidade_grau
from src.simulacao import simular
from src.visualizacao import montar_pyvis, gerar_html, legenda, calcular_posicoes

CAMINHO_REDE_EXEMPLO = Path(__file__).resolve().parent / "data" / "exemplo_rede.json"


# --------------------------------------------------------------------------- #
# Estado da sessão
# --------------------------------------------------------------------------- #
def carregar_rede_exemplo() -> Grafo:
    """Lê ``data/exemplo_rede.json`` e devolve um :class:`Grafo`."""
    with open(CAMINHO_REDE_EXEMPLO, encoding="utf-8") as f:
        return Grafo.from_dict(json.load(f))


def inicializar_estado() -> None:
    """Garante que existe um grafo no ``st.session_state`` (carrega o exemplo)."""
    if "grafo" not in st.session_state:
        st.session_state.grafo = carregar_rede_exemplo()


def proximo_id(grafo: Grafo) -> int:
    """Sugere um novo id inteiro livre (maior id atual + 1)."""
    ids_inteiros = [v for v in grafo.vertices() if isinstance(v, int)]
    return (max(ids_inteiros) + 1) if ids_inteiros else 1


def grafo_com_estados(base: Grafo, estados: dict) -> Grafo:
    """Clona ``base`` (mesma topologia) aplicando os ``estados`` informados.

    Usado para visualizar o resultado da simulação sem alterar o grafo de
    trabalho — a simulação é pura, então pintamos uma cópia.
    """
    clone = Grafo.from_dict(base.to_dict())
    for vid, estado in estados.items():
        if clone.existe_vertice(vid):
            clone.definir_estado(vid, estado)
    return clone


# --------------------------------------------------------------------------- #
# Barra lateral: edição do grafo
# --------------------------------------------------------------------------- #
def painel_edicao(grafo: Grafo) -> None:
    """Renderiza os controles de construção/edição na barra lateral."""
    st.sidebar.header("🧩 Construir a rede")

    # --- Carregar / limpar ---
    col_a, col_b = st.sidebar.columns(2)
    if col_a.button("📂 Rede exemplo", use_container_width=True):
        st.session_state.grafo = carregar_rede_exemplo()
        st.rerun()
    if col_b.button("🗑️ Limpar", use_container_width=True):
        st.session_state.grafo = Grafo()
        st.rerun()

    st.sidebar.divider()

    # --- Adicionar pessoa ---
    st.sidebar.subheader("➕ Adicionar pessoa")
    with st.sidebar.form("form_add_pessoa", clear_on_submit=True):
        novo_id = st.number_input(
            "ID", min_value=1, step=1, value=proximo_id(grafo)
        )
        nome = st.text_input("Nome", value="")
        if st.form_submit_button("Adicionar pessoa", use_container_width=True):
            if grafo.existe_vertice(int(novo_id)):
                st.sidebar.error(f"Já existe pessoa com ID {int(novo_id)}.")
            else:
                grafo.adicionar_vertice(
                    int(novo_id), nome or None, estado=SUSCETIVEL
                )
                st.rerun()

    # --- Adicionar contato ---
    st.sidebar.subheader("🔗 Adicionar contato")
    ids = grafo.vertices()
    if len(ids) < 2:
        st.sidebar.info("Adicione ao menos 2 pessoas para criar um contato.")
    else:
        rotulos = {vid: f"{vid} — {grafo.nome(vid)}" for vid in ids}
        with st.sidebar.form("form_add_aresta", clear_on_submit=True):
            p1 = st.selectbox("Pessoa A", ids, format_func=rotulos.get, key="ar_p1")
            p2 = st.selectbox("Pessoa B", ids, format_func=rotulos.get, key="ar_p2")
            peso = st.slider("Peso do contato", 0.0, 1.0, 0.5, 0.05)
            if st.form_submit_button("Adicionar contato", use_container_width=True):
                if p1 == p2:
                    st.sidebar.error("Escolha duas pessoas diferentes.")
                else:
                    grafo.adicionar_aresta(p1, p2, peso)
                    st.rerun()

    # --- Remover ---
    st.sidebar.subheader("🧹 Remover")
    if ids:
        rotulos = {vid: f"{vid} — {grafo.nome(vid)}" for vid in ids}
        alvo = st.sidebar.selectbox(
            "Pessoa", ids, format_func=rotulos.get, key="rm_pessoa"
        )
        if st.sidebar.button("Remover pessoa", use_container_width=True):
            grafo.remover_vertice(alvo)
            st.rerun()

        vizinhos = [v for v, _ in grafo.vizinhos(alvo)]
        if vizinhos:
            rot_viz = {vid: f"{vid} — {grafo.nome(vid)}" for vid in vizinhos}
            outro = st.sidebar.selectbox(
                "Contato de…", vizinhos, format_func=rot_viz.get, key="rm_aresta"
            )
            if st.sidebar.button("Remover contato", use_container_width=True):
                grafo.remover_aresta(alvo, outro)
                st.rerun()


# --------------------------------------------------------------------------- #
# Área principal: visualização
# --------------------------------------------------------------------------- #
def mostrar_legenda() -> None:
    """Desenha a legenda de cores dos estados como 'chips' coloridos."""
    itens = "".join(
        f'<span style="display:inline-block;margin-right:12px;">'
        f'<span style="display:inline-block;width:12px;height:12px;border-radius:50%;'
        f'background:{cor};margin-right:4px;"></span>{rotulo}</span>'
        for rotulo, cor in legenda().items()
    )
    st.markdown(itens, unsafe_allow_html=True)


def mostrar_grafo(
    grafo: Grafo,
    altura_px: int = 620,
    posicoes: dict | None = None,
    destacar: set | None = None,
) -> None:
    """Embute a visualização pyvis do grafo na página.

    Args:
        grafo: rede a desenhar.
        altura_px: altura do canvas em pixels (menor quando há grafos lado a lado).
        posicoes: posições fixas ``{id: (x, y)}`` (usadas na animação).
        destacar: vértices a realçar com brilho (recém-infectados do passo).
    """
    if grafo.num_vertices() == 0:
        st.info("A rede está vazia. Adicione pessoas na barra lateral.")
        return
    rede = montar_pyvis(
        grafo, altura=f"{altura_px}px", posicoes=posicoes, destacar=destacar
    )
    html = gerar_html(rede)
    components.html(html, height=altura_px + 20, scrolling=False)


def _assinatura(grafo: Grafo) -> tuple:
    """Assinatura da topologia (vértices + arestas) para invalidar o cache."""
    vs = tuple(sorted(str(v) for v in grafo.vertices()))
    es = tuple(
        sorted(
            tuple(sorted((str(a["origem"]), str(a["destino"]))))
            for a in grafo.to_dict()["arestas"]
        )
    )
    return (vs, es)


def obter_posicoes(grafo: Grafo) -> dict:
    """Retorna posições fixas para o grafo, recalculando só se a topologia mudou.

    O layout é caro; guardamos em ``st.session_state`` e reaproveitamos enquanto
    a rede não for editada, mantendo a visualização estável ao navegar pelos passos.
    """
    assinatura = _assinatura(grafo)
    cache = st.session_state.get("posicoes_cache")
    if cache is None or cache[0] != assinatura:
        posicoes = calcular_posicoes(grafo)
        st.session_state.posicoes_cache = (assinatura, posicoes)
    return st.session_state.posicoes_cache[1]


def mostrar_metricas(grafo: Grafo) -> None:
    """Mostra contadores rápidos e o ranking de centralidade."""
    col1, col2, col3 = st.columns(3)
    col1.metric("Pessoas", grafo.num_vertices())
    col2.metric("Contatos", grafo.num_arestas())
    ranking = centralidade_grau(grafo)
    mais_central = ranking[0] if ranking else None
    if mais_central:
        col3.metric(
            "Mais conectada",
            grafo.nome(mais_central[0]),
            f"{mais_central[1]} contatos",
        )

    if ranking:
        with st.expander("🏆 Ranking de centralidade (super-espalhadores)"):
            st.table(
                [
                    {"#": i + 1, "Pessoa": grafo.nome(vid), "Contatos": grau}
                    for i, (vid, grau) in enumerate(ranking[:10])
                ]
            )


# --------------------------------------------------------------------------- #
# Aba de simulação
# --------------------------------------------------------------------------- #
def _curva_para_dataframe(resultado) -> pd.DataFrame:
    """Monta um DataFrame ``passo × estado`` com a contagem em cada passo.

    Serve de fonte para o gráfico de linhas (curva epidêmica).
    """
    linhas = []
    for passo in resultado.historico:
        linha = {"Passo": passo.passo}
        linha.update(passo.contagem)
        linhas.append(linha)
    df = pd.DataFrame(linhas).fillna(0).set_index("Passo")
    # Mantém só colunas de estado presentes, em ordem amigável.
    ordem = [SUSCETIVEL, INFECTADO, RECUPERADO, "VACINADO", "ISOLADO"]
    colunas = [c for c in ordem if c in df.columns]
    return df[colunas].astype(int)


def painel_simulacao(grafo: Grafo) -> None:
    """Controles de simulação + exibição dos resultados (Parte 2)."""
    st.subheader("🔬 Simular a propagação")

    if grafo.num_vertices() == 0:
        st.info("Construa a rede primeiro (barra lateral).")
        return

    ids = grafo.vertices()
    rotulos = {vid: f"{vid} — {grafo.nome(vid)}" for vid in ids}
    # Sugestão de paciente zero: a pessoa mais central (super-espalhador).
    ranking = centralidade_grau(grafo)
    sugestao = [ranking[0][0]] if ranking else []

    with st.form("form_simulacao"):
        c1, c2 = st.columns([2, 1])
        pacientes = c1.multiselect(
            "Paciente(s) zero",
            ids,
            default=sugestao,
            format_func=rotulos.get,
            help="Onde a infecção começa.",
        )
        prob = c2.slider("Probabilidade base", 0.0, 1.0, 0.3, 0.05)

        c3, c4, c5 = st.columns(3)
        passos = int(c3.number_input("Passos (gerações)", 1, 100, 6))
        seed = int(c4.number_input("Seed", value=42, step=1))
        usar_recuperacao = c5.checkbox("Recuperação (SIR)", value=False)
        duracao = (
            int(c5.number_input("Duração da infecção", 1, 50, 3))
            if usar_recuperacao
            else None
        )

        executar = st.form_submit_button("▶️ Simular", use_container_width=True)

    if executar:
        if not pacientes:
            st.error("Selecione ao menos um paciente zero.")
            return
        st.session_state.resultado = simular(
            grafo,
            pacientes,
            prob_base=prob,
            passos=passos,
            seed=seed,
            duracao_infeccao=duracao,
        )

    resultado = st.session_state.get("resultado")
    if resultado is None:
        st.caption("Configure os parâmetros e clique em **Simular**.")
        return

    # --- Métricas-resumo ---
    total = resultado.total_infectados
    pct = 100 * total / grafo.num_vertices()
    m1, m2, m3 = st.columns(3)
    m1.metric("Total infectados (acumulado)", total, f"{pct:.0f}% da rede")
    m2.metric("Pacientes zero", len(resultado.pacientes_zero))
    m3.metric("Passos simulados", len(resultado.historico) - 1)

    # --- Visualização: navegar pelos passos da propagação ---
    mostrar_legenda()
    _, cc = st.columns([3, 1])
    if cc.button("🔄 Reiniciar", use_container_width=True, key="reset_sim"):
        st.session_state.pop("resultado", None)
        st.rerun()

    # Slider: visualizar a rede em qualquer passo (posições fixas evitam que os
    # nós pulem ao mudar de passo).
    ultimo = len(resultado.historico) - 1
    passo_sel = st.slider(
        "Visualizar o passo (onda de contágio)",
        0,
        ultimo,
        ultimo,
        help="Arraste para ver a epidemia avançando passo a passo.",
    )
    passo_atual = resultado.historico[passo_sel]
    mostrar_grafo(
        grafo_com_estados(grafo, passo_atual.estados),
        altura_px=520,
        posicoes=obter_posicoes(grafo),
        destacar=set(passo_atual.novos_infectados),  # realça os novos do passo
    )

    # --- Curva epidêmica ---
    st.markdown("**Curva epidêmica** (pessoas por estado a cada passo)")
    st.line_chart(_curva_para_dataframe(resultado))


# --------------------------------------------------------------------------- #
# Aba de contenção (vacinar/isolar e comparar)
# --------------------------------------------------------------------------- #
def _curva_comparativa(baseline, contido) -> pd.DataFrame:
    """DataFrame com as duas curvas de infectados alinhadas por passo.

    As simulações podem ter durações diferentes (encerram cedo); preenchemos os
    passos faltantes repetindo o último valor (a epidemia já estabilizou).
    """
    s_base = pd.Series(baseline.curva_infectados(), name="Sem contenção")
    s_cont = pd.Series(contido.curva_infectados(), name="Com vacinação")
    df = pd.concat([s_base, s_cont], axis=1).ffill()
    df.index.name = "Passo"
    return df.astype(int)


def painel_contencao(grafo: Grafo) -> None:
    """Compara a epidemia COM e SEM vacinação dos nós escolhidos (Parte 3)."""
    st.subheader("🛡️ Contenção: e se vacinássemos os mais conectados?")

    if grafo.num_vertices() < 2:
        st.info("Construa uma rede com pelo menos 2 pessoas.")
        return

    ids = grafo.vertices()
    rotulos = {vid: f"{vid} — {grafo.nome(vid)}" for vid in ids}
    ranking = centralidade_grau(grafo)
    sugestao_pz = [ranking[0][0]] if ranking else []

    # --- Parâmetros (fora de form: a estratégia atualiza a UI ao vivo) ---
    c1, c2 = st.columns([2, 1])
    pacientes = c1.multiselect(
        "Paciente(s) zero", ids, default=sugestao_pz, format_func=rotulos.get
    )
    prob = c2.slider("Probabilidade base", 0.0, 1.0, 0.3, 0.05, key="cont_prob")
    c3, c4 = st.columns(2)
    passos = int(c3.number_input("Passos", 1, 100, 6, key="cont_passos"))
    seed = int(c4.number_input("Seed", value=42, step=1, key="cont_seed"))

    # --- Estratégia de vacinação ---
    estrategia = st.radio(
        "Quem vacinar?",
        ["Top-N mais conectados", "Escolha manual"],
        horizontal=True,
    )
    disponiveis = [v for v in ids if v not in pacientes]  # não vacinar o paciente zero
    if estrategia == "Top-N mais conectados":
        n = int(
            st.number_input(
                "N", 1, max(1, len(disponiveis)), min(3, len(disponiveis))
            )
        )
        vacinados = [vid for vid, _g in ranking if vid in disponiveis][:n]
    else:
        vacinados = st.multiselect(
            "Vacinados", disponiveis, format_func=rotulos.get
        )

    if vacinados:
        st.caption("💉 Vacinados: " + ", ".join(grafo.nome(v) for v in vacinados))

    if not st.button("⚖️ Comparar cenários", use_container_width=True):
        st.caption("Defina os parâmetros e clique em **Comparar cenários**.")
        comparacao = st.session_state.get("comparacao")
        if comparacao is None:
            return
    else:
        if not pacientes:
            st.error("Selecione ao menos um paciente zero.")
            return
        if not vacinados:
            st.error("Selecione ao menos uma pessoa para vacinar.")
            return
        # Mesmos parâmetros e MESMA seed nos dois cenários → comparação justa.
        baseline = simular(grafo, pacientes, prob, passos, seed=seed)
        contido = simular(grafo, pacientes, prob, passos, vacinados=vacinados, seed=seed)
        st.session_state.comparacao = {
            "baseline": baseline,
            "contido": contido,
            "vacinados": vacinados,
        }
        comparacao = st.session_state.comparacao

    baseline = comparacao["baseline"]
    contido = comparacao["contido"]

    # --- Métricas comparativas ---
    evitados = baseline.total_infectados - contido.total_infectados
    reducao = (100 * evitados / baseline.total_infectados) if baseline.total_infectados else 0
    m1, m2, m3 = st.columns(3)
    m1.metric("Infectados SEM contenção", baseline.total_infectados)
    m2.metric("Infectados COM vacinação", contido.total_infectados)
    m3.metric("Casos evitados", evitados, f"-{reducao:.0f}%")

    # --- Grafos lado a lado (estado final de cada cenário) ---
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**Sem contenção**")
        mostrar_grafo(grafo_com_estados(grafo, baseline.estados_finais), altura_px=420)
    with col_b:
        st.markdown("**Com vacinação**")
        mostrar_grafo(
            grafo_com_estados(grafo, contido.estados_finais), altura_px=420
        )
    mostrar_legenda()

    # --- Curvas sobrepostas ---
    st.markdown("**Curva de infectados: com vs sem contenção**")
    st.line_chart(_curva_comparativa(baseline, contido))

    # --- Reiniciar comparação ---
    st.divider()
    _, cc = st.columns([3, 1])
    if cc.button("🔄 Reiniciar", use_container_width=True, key="reset_cont"):
        st.session_state.pop("comparacao", None)
        st.rerun()


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main() -> None:
    st.set_page_config(page_title="Propagação de Epidemia", page_icon="🦠", layout="wide")
    st.title("🦠 Simulador de Propagação de Epidemia em Redes de Contato")
    st.caption(
        "Grafo implementado manualmente (lista de adjacência) • BFS modela as "
        "ondas de contágio • Estrutura de Dados Avançada"
    )

    inicializar_estado()
    grafo: Grafo = st.session_state.grafo

    painel_edicao(grafo)

    aba_rede, aba_sim, aba_cont = st.tabs(
        ["🌐 Rede de contatos", "🔬 Simulação", "🛡️ Contenção"]
    )

    with aba_rede:
        mostrar_legenda()
        mostrar_grafo(grafo)
        mostrar_metricas(grafo)

    with aba_sim:
        painel_simulacao(grafo)

    with aba_cont:
        painel_contencao(grafo)


if __name__ == "__main__":
    main()
