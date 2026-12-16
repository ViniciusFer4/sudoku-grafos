"""Figura do grafo do Sudoku (NetworkX + Matplotlib)."""
import base64
import io
from functools import lru_cache

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D

import coloracao as col

# uma cor para cada número (as 9 "cores" do grafo)
PALETA = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f",
          "#edc948", "#b07aa1", "#ff9da7", "#9c755f"]
TINTA = "#161a22"


def _luminancia(hexcor):
    c = [int(hexcor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _cor_texto(hexcor):
    return TINTA if _luminancia(hexcor) > 0.35 else "#ffffff"


@lru_cache(maxsize=24)
def desenhar(valores, eh_pista, layout="tabuleiro", destaque=None, todas=False):
    """Devolve a figura em PNG (bytes). `valores` e `eh_pista` são tuplas de 81 itens."""
    G = col.GRAFO
    N, NV = col.N, col.NV
    circ = layout == "circular"
    pos = nx.circular_layout(G) if circ else {v: (v % N, N - 1 - v // N) for v in range(NV)}
    tam = 260 if circ else 700

    fig, ax = plt.subplots(figsize=(7.2, 7.9))
    fig.patch.set_facecolor("white")

    if todas:
        nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#c5ccd6", width=0.35, alpha=0.6)
    if destaque is not None:
        viz = col.VIZINHOS[destaque]
        nx.draw_networkx_nodes(G, pos, ax=ax, nodelist=list(viz), node_size=tam * 2.0,
                               node_color="#dfe5fb", linewidths=0)
        nx.draw_networkx_nodes(G, pos, ax=ax, nodelist=[destaque], node_size=tam * 2.8,
                               node_color="#2540d9", linewidths=0)
        nx.draw_networkx_edges(G, pos, ax=ax, edgelist=[(destaque, u) for u in viz],
                               edge_color="#2540d9", width=1.2, node_size=tam, arrows=True,
                               arrowstyle="-", connectionstyle="arc3,rad=0.2")

    fundo = [PALETA[x - 1] if x else "#ffffff" for x in valores]
    nx.draw_networkx_nodes(
        G, pos, ax=ax, node_size=tam, node_color=fundo,
        edgecolors=[TINTA if p else "#9aa3b2" for p in eh_pista],
        linewidths=[2.4 if p else 0.8 for p in eh_pista])
    for v in range(NV):
        if valores[v]:
            ax.text(pos[v][0], pos[v][1], str(valores[v]), ha="center", va="center",
                    fontsize=7 if circ else 12, fontweight="bold",
                    color=_cor_texto(PALETA[valores[v] - 1]))

    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"Grafo do Sudoku  ·  {NV} vértices  ·  {G.number_of_edges()} arestas",
                 fontsize=11, color=TINTA, pad=10)
    legenda = [Line2D([0], [0], marker="o", linestyle="", markersize=9, markerfacecolor=c,
                      markeredgecolor="none", label=str(i + 1)) for i, c in enumerate(PALETA)]
    legenda.append(Line2D([0], [0], marker="o", linestyle="", markersize=9, markerfacecolor="white",
                          markeredgecolor=TINTA, markeredgewidth=2, label="pista"))
    fig.legend(handles=legenda, loc="lower center", ncol=10, frameon=False, fontsize=9,
               handletextpad=0.2, columnspacing=1.1, labelcolor=TINTA)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def desenhar_b64(valores, eh_pista, layout="tabuleiro", destaque=None, todas=False):
    png = desenhar(tuple(valores), tuple(eh_pista), layout, destaque, todas)
    return base64.b64encode(png).decode("ascii")
