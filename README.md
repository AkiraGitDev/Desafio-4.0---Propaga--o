# 🦠 Simulador de Propagação de Epidemia em Redes de Contato

Aplicação interativa que modela a **propagação de uma epidemia (COVID-19)** usando a
estrutura de dados **grafo**. Pessoas são vértices; contatos entre elas são arestas
ponderadas. A partir de um ou mais "pacientes zero", a aplicação simula como a doença
se espalha pela rede e permite testar estratégias de contenção (vacinação/isolamento).

Trabalho acadêmico da disciplina de **Estrutura de Dados Avançada**.

---

## ✨ Funcionalidades

- **Construir e editar a rede** pela interface: adicionar/remover pessoas e contatos (com peso).
- **Visualização interativa** do grafo (nós arrastáveis, coloridos por estado, hubs maiores).
- **Simular a propagação** a partir de pacientes zero, com curva epidêmica e ranking de super-espalhadores.
- **Painel de contenção**: vacinar os mais conectados e **comparar lado a lado** o impacto na epidemia.
- Simulação **reprodutível** via *seed* (resultado estável para a apresentação).

---

## 🛠️ Tecnologias

| Camada | Ferramenta |
|---|---|
| Linguagem | Python 3.10+ |
| Estrutura de grafo | **Implementação própria** (lista de adjacência) — sem biblioteca externa |
| Interface | Streamlit |
| Visualização | pyvis |
| Validação/testes | networkx (referência) + pytest |
| Tabelas/curvas | pandas |

---

## 📦 Instalação

Pré-requisito: **Python 3.10 ou superior**.

```bash
# 1. (opcional, recomendado) criar um ambiente virtual
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# 2. instalar as dependências
pip install -r requirements.txt
```

> 💡 **Windows:** se aparecer um aviso de que `streamlit` não está no PATH, use sempre
> `python -m streamlit ...` (veja abaixo) ou adicione a pasta `Scripts` do Python ao PATH.

---

## ▶️ Como executar

```bash
streamlit run app.py
```

ou, de forma equivalente e à prova de problemas de PATH:

```bash
python -m streamlit run app.py
```

A aplicação abre no navegador (geralmente em `http://localhost:8501`).

---

## 🧪 Testes

A suíte valida a estrutura do grafo e compara nossos algoritmos (BFS, DFS, graus,
componentes conexas) contra o **networkx** como "fonte da verdade".

```bash
pytest
```

---

## 🗂️ Estrutura do projeto

```
.
├── app.py                    # Interface Streamlit (UI) — 3 abas: Rede, Simulação, Contenção
├── requirements.txt
├── CLAUDE.md                 # Guia de arquitetura/decisões do projeto
├── README.md                 # este arquivo
├── src/
│   ├── grafo.py              # classe Grafo (lista de adjacência) — NÚCLEO do trabalho
│   ├── algoritmos.py         # BFS, DFS, centralidade de grau, componentes conexas
│   ├── simulacao.py          # modelo de propagação (SIR simplificado + probabilidade)
│   └── visualizacao.py       # ponte com pyvis (única que usa lib externa de grafo)
├── data/
│   └── exemplo_rede.json     # rede de exemplo: 20 pessoas, 3 hubs (trabalho/escola/festa)
└── tests/
    ├── test_grafo.py         # estrutura central
    ├── test_algoritmos.py    # algoritmos validados contra networkx
    ├── test_simulacao.py     # modelo de propagação
    ├── test_dados.py         # integridade da rede de exemplo
    └── test_visualizacao.py  # ponte pyvis
```

---

## 🧭 Como usar a interface

1. **Aba 🌐 Rede de contatos**
   - A rede de exemplo já vem carregada. Use a barra lateral para adicionar/remover
     pessoas e contatos, ou carregar/limpar a rede.
   - Veja as métricas e o **ranking de centralidade** (os super-espalhadores).

2. **Aba 🔬 Simulação**
   - Escolha o(s) **paciente(s) zero** (já sugere o mais conectado).
   - Ajuste **probabilidade base**, **passos** e **seed**. Opcionalmente, ative
     **Recuperação (SIR)** para que os infectados se recuperem após uma duração.
   - Clique em **Simular**. Use o **slider de passos** para navegar pelas ondas de
     contágio (os recém-infectados do passo aparecem realçados) e acompanhe a
     **curva epidêmica**.

3. **Aba 🛡️ Contenção**
   - Escolha quem vacinar (**Top-N mais conectados** ou manual).
   - Clique em **Comparar cenários** para ver, lado a lado, a epidemia **com e sem**
     a vacinação — incluindo o número de **casos evitados**. Os nós vacinados são
     desenhados como **quadrados azuis** (barreiras que a doença não atravessa).

---

## 🧠 Conceitos-chave (para a defesa)

### Por que um grafo?
A rede de contatos é naturalmente um grafo **não direcionado e ponderado**: cada pessoa
é um vértice, cada contato é uma aresta, e o **peso** representa a intensidade do contato
(probabilidade de transmissão por encontro).

### Por que a estrutura é própria (lista de adjacência)?
O requisito do trabalho é **implementar o grafo manualmente**. Em [src/grafo.py](src/grafo.py)
usamos um dicionário `{id: {vizinho: peso}}` — conceitualmente uma lista de adjacência,
mas com acesso/remoção de aresta em **O(1)** médio. Esse módulo **não importa networkx**.

### Por que BFS?
A **busca em largura** percorre o grafo em **camadas (níveis)**. A partir do paciente
zero, o nível 1 são os contatos diretos, o nível 2 os contatos dos contatos, etc. Cada
nível é uma **"geração" de contágio** — por isso a BFS modela tão bem as ondas da
epidemia. Com `prob_base = 1.0` e `peso = 1.0`, a doença avança exatamente **uma onda
por passo**.

### O que é o *seed*?
A simulação é aleatória (cada contato "joga um dado" para decidir a transmissão). O
*seed* fixa essa aleatoriedade: **mesmo seed → mesmo resultado**. Isso garante
reprodutibilidade na apresentação e uma **comparação justa** entre os cenários da aba
de contenção (a única diferença entre eles é a vacinação, não a sorte).

### O "momento uau"
Vacinar os **3 nós mais centrais** (Tiago, João, Mariana na rede de exemplo) fragmenta a
rede e **reduz drasticamente os casos** — conectando teoria de grafos com saúde pública
real (vacinação estratégica de super-espalhadores).

---

## 📐 Complexidade dos algoritmos

| Algoritmo | Complexidade | Onde |
|---|---|---|
| BFS / DFS | O(V + E) | [src/algoritmos.py](src/algoritmos.py) |
| Centralidade de grau | O(V log V) | [src/algoritmos.py](src/algoritmos.py) |
| Componentes conexas | O(V + E) | [src/algoritmos.py](src/algoritmos.py) |
| Simulação | O(passos × (V + E)) | [src/simulacao.py](src/simulacao.py) |

*(V = nº de pessoas, E = nº de contatos.)*

---

## 👥 Modelo de estados (SIR simplificado)

- **SUSCETIVEL** — pode ser contagiado.
- **INFECTADO** — está doente e transmite.
- **RECUPERADO** — já passou pela doença; não contrai nem transmite.
- **VACINADO** / **ISOLADO** — protegido pela contenção; não contrai nem transmite.
