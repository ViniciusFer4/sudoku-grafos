"""
Atividade 4 - Sudoku como coloração de grafos (interface web em Streamlit).

Execute localmente com:   streamlit run app.py
"""
import io
import random

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import streamlit as st

import coloracao as col

st.set_page_config(page_title="Sudoku e coloração de grafos", page_icon="🧩",
                   layout="centered", initial_sidebar_state="collapsed")

N, NV = col.N, col.NV
LIMITE_S = 10          # limite de tempo (s) do botão "Resolver"
LIMITE_COMP = 5        # limite de tempo (s) de cada algoritmo na comparação
PAGINAS = ["🎮 Tabuleiro", "🕸️ Grafo", "⚖️ Comparar", "📘 Sobre"]
CURTO = {"dsatur_bt": "DSATUR + BT", "bt_simples": "BT simples", "dsatur_guloso": "DSATUR guloso"}
# uma cor para cada número 1..9 (as "cores" do grafo)
PALETA = ["#fca5a5", "#fdba74", "#fde047", "#86efac", "#5eead4",
          "#93c5fd", "#c4b5fd", "#f9a8d4", "#d6d3d1"]

CSS = """
<style>
div.stButton > button {width: 100%;}
.sdk {border-collapse: collapse !important; margin: .5rem auto; border: 3px solid #0f172a !important;
      table-layout: fixed; --s: min(calc(100vw - 3.4rem), 440px); width: var(--s) !important;}
.sdk td {width: calc(var(--s) / 9) !important; height: calc(var(--s) / 9) !important;
         padding: 0 !important; text-align: center !important; vertical-align: middle !important;
         border: 1px solid #94a3b8 !important; background: #ffffff; color: #0f172a;
         font-size: calc(var(--s) / 16); line-height: 1; font-weight: 600;
         font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;}
.sdk td.bd {border-bottom: 3px solid #0f172a !important;}
.sdk td.br {border-right: 3px solid #0f172a !important;}
.sdk td.pista {background: #e2e8f0; color: #0f172a; font-weight: 800;}
.sdk td.algo  {background: #dcfce7; color: #15803d;}
.sdk td.user  {background: #dbeafe; color: #1d4ed8;}
.sdk td.erro  {background: #fee2e2 !important; color: #b91c1c !important;}
.sdk td.cor   {color: #0f172a !important;}
.sdk td.cor.pista {box-shadow: inset 0 0 0 2px #0f172a; font-weight: 800;}
.sdk td.novo  {background: #fef08a !important; color: #0f172a !important;}
.sdk td.sel   {box-shadow: inset 0 0 0 3px #f59e0b !important;}
.leg {display: flex; gap: .4rem; justify-content: center; flex-wrap: wrap; margin: .2rem 0 .9rem;
      font: 600 .8rem system-ui, sans-serif;}
.leg i {font-style: normal; padding: .15rem .6rem; border-radius: .4rem; border: 1px solid #94a3b8;}
.leg .pista {background: #e2e8f0; color: #0f172a; font-weight: 800;}
.leg .algo  {background: #dcfce7; color: #15803d;}
.leg .user  {background: #dbeafe; color: #1d4ed8;}
.leg .erro  {background: #fee2e2; color: #b91c1c;}
.leg .cor   {background: #fde047; color: #0f172a; box-shadow: inset 0 0 0 2px #0f172a;}
.cards {display: flex; gap: .5rem; flex-wrap: wrap; margin: .4rem 0;}
.card {flex: 1 1 100px; background: #f1f5f9; color: #0f172a; border-radius: .6rem;
       padding: .45rem .6rem; text-align: center;}
.card small {display: block; font-size: .72rem; color: #475569;}
.card b {font-size: 1.1rem;}
</style>
"""


# --------------------------------------------------------------------------- #
#  Estado
# --------------------------------------------------------------------------- #
def novo_tabuleiro(n):
    ss = st.session_state
    ss.pistas = col.gerar_tabuleiro(n)
    ss.user = [0] * NV
    ss.res = None
    ss.unic = "pendente"
    ss.comp = None
    ss.venceu = False
    ss.msg = None
    ss.pop("passo", None)


def iniciar():
    ss = st.session_state
    for chave, padrao in {"n_pistas": 30, "alg": "dsatur_bt", "sel_r": 1, "sel_c": 1,
                          "modo_cor": False, "pagina": PAGINAS[0], "g_layout": "Tabuleiro",
                          "g_todas": False, "g_dest": True, "g_r": 1, "g_c": 1}.items():
        ss.setdefault(chave, padrao)
    if "pistas" not in ss:
        novo_tabuleiro(ss.n_pistas)
    # mantém o valor dos widgets mesmo quando eles saem da tela (troca de seção)
    for chave in ("n_pistas", "alg", "sel_r", "sel_c", "modo_cor", "g_layout",
                  "g_todas", "g_dest", "g_r", "g_c", "passo"):
        if chave in ss:
            ss[chave] = ss[chave]


def cb_gerar():
    novo_tabuleiro(st.session_state.n_pistas)


def cb_resolver():
    ss = st.session_state
    r = col.resolver(ss.pistas, ss.alg, limite_tempo=LIMITE_S)
    ss.res = r
    ss.passo = len(r.ordem)


def cb_voltar():
    st.session_state.res = None
    st.session_state.pop("passo", None)


def cb_unicidade():
    st.session_state.unic = col.contar_solucoes(st.session_state.pistas)


def cb_jogar():
    ss = st.session_state
    val = ss.get("val")
    if val is None:
        return
    ss.val = None
    r, c = ss.get("sel_r"), ss.get("sel_c")
    if not (r and c):
        ss.msg = "Escolha a linha e a coluna antes do número."
        return
    v = (r - 1) * N + (c - 1)
    if ss.pistas[v]:
        ss.msg = "Essa célula é uma pista fixa e não pode ser alterada."
        return
    ss.user[v] = val
    ss.venceu = False


def cb_limpar():
    st.session_state.user = [0] * NV
    st.session_state.venceu = False


def cb_dica():
    ss = st.session_state
    atual = [p or u for p, u in zip(ss.pistas, ss.user)]
    if col.conflitos(atual):
        ss.msg = "Corrija os conflitos (células vermelhas) antes de pedir uma dica."
        return
    r = col.resolver(atual, "dsatur_bt", limite_tempo=3)
    if not r.ok:
        ss.msg = "Com as jogadas atuais não existe solução. Apague alguma jogada e tente de novo."
        return
    vazios = [v for v in range(NV) if not atual[v]]
    if vazios:
        v = random.choice(vazios)
        ss.user[v] = r.cores[v]
        ss.sel_r, ss.sel_c = v // N + 1, v % N + 1


def cb_comparar():
    ss = st.session_state
    linhas = []
    for chave, nome in col.ALGORITMOS.items():
        r = col.resolver(ss.pistas, chave, limite_tempo=LIMITE_COMP)
        linhas.append({"Algoritmo": nome, "curto": CURTO[chave],
                       "Resultado": "✅ resolveu" if r.ok else f"❌ {r.status}",
                       "Tempo (ms)": round(r.tempo * 1000, 2),
                       "Tentativas": r.tentativas, "Retrocessos": r.retrocessos})
    ss.comp = pd.DataFrame(linhas)


# --------------------------------------------------------------------------- #
#  Apresentação
# --------------------------------------------------------------------------- #
def estado_atual():
    """(pistas, números do algoritmo, jogadas do usuário, vértice do passo atual)."""
    ss = st.session_state
    res = ss.res
    if res is None:
        return ss.pistas, [0] * NV, ss.user, None
    passo = ss.get("passo", len(res.ordem))
    algo = [0] * NV
    for v in res.ordem[:passo]:
        algo[v] = res.cores[v]
    return ss.pistas, algo, [0] * NV, (res.ordem[passo - 1] if passo else None)


def html_tabuleiro(pistas, algo, user, erros, sel, novo, modo_cor):
    linhas = []
    for r in range(N):
        cels = []
        for c in range(N):
            v = r * N + c
            if pistas[v]:
                val, cls = pistas[v], "pista"
            elif algo[v]:
                val, cls = algo[v], "algo"
            elif user[v]:
                val, cls = user[v], "user"
            else:
                val, cls = "", "vazia"
            if v in erros:
                cls += " erro"
            if modo_cor and val:
                cls += " cor"
            if v == novo:
                cls += " novo"
            if v == sel:
                cls += " sel"
            if r in (2, 5):
                cls += " bd"
            if c in (2, 5):
                cls += " br"
            estilo = f' style="background:{PALETA[val - 1]}"' if (modo_cor and val and v not in erros) else ""
            cels.append(f'<td class="{cls}"{estilo}>{val}</td>')
        linhas.append("<tr>" + "".join(cels) + "</tr>")
    return '<table class="sdk">' + "".join(linhas) + "</table>"


def cartoes(itens):
    html = "".join(f"<div class='card'><small>{r}</small><b>{v}</b></div>" for r, v in itens)
    st.markdown(f"<div class='cards'>{html}</div>", unsafe_allow_html=True)


def fmt_tempo(s):
    return f"{s * 1000:.2f} ms" if s < 1 else f"{s:.2f} s"


def fmt_int(n):
    return f"{n:,}".replace(",", ".")


# --------------------------------------------------------------------------- #
#  Seção: tabuleiro
# --------------------------------------------------------------------------- #
def bloco_jogo(pistas, atual):
    ss = st.session_state
    st.markdown("**Jogue você mesmo:** toque na linha, na coluna e depois no número "
                "(🗑 apaga a célula). Pistas não podem ser alteradas.")
    st.pills("Linha", list(range(1, N + 1)), key="sel_r")
    st.pills("Coluna", list(range(1, N + 1)), key="sel_c")
    st.pills("Número", list(range(1, N + 1)) + [0], key="val", on_change=cb_jogar,
             format_func=lambda x: "🗑" if x == 0 else str(x))
    a, b = st.columns(2)
    a.button("💡 Dica", on_click=cb_dica)
    b.button("🧹 Limpar jogadas", on_click=cb_limpar)

    v = col.validar(atual, pistas)
    st.caption(f"Células preenchidas: {v['coloridos']}/81 · Arestas em conflito: {v['arestas_ruins']}")
    if v["valida"]:
        st.success("🎉 Parabéns! Você completou uma coloração própria com 9 cores.")
        if not ss.venceu:
            st.balloons()
            ss.venceu = True


def bloco_resultado(res, pistas):
    if res.ok:
        st.success("Tabuleiro resolvido: coloração própria com 9 cores.")
    else:
        st.error(f"{res.status}.")
    cartoes([("⏱️ Tempo de execução", fmt_tempo(res.tempo)),
             ("Tentativas", fmt_int(res.tentativas)),
             ("Retrocessos", fmt_int(res.retrocessos))])
    if res.ok:
        v = col.validar(res.cores, pistas)
        st.caption(f"Validação: {v['coloridos']}/81 vértices coloridos · "
                   f"{v['arestas_ruins']} de {len(col.ARESTAS)} arestas com cores iguais · "
                   f"pistas preservadas: {'sim' if v['pistas_ok'] else 'não'}")
    if res.ordem:
        st.slider("Passo a passo: vértices coloridos pelo algoritmo", 0, len(res.ordem), key="passo")
        st.caption("O vértice em amarelo é o último que o algoritmo coloriu neste passo.")
    st.button("↩️ Voltar a jogar", on_click=cb_voltar)


def bloco_solver():
    ss = st.session_state
    st.divider()
    st.selectbox("Algoritmo de coloração", list(col.ALGORITMOS), key="alg",
                 format_func=col.ALGORITMOS.get)
    a, b = st.columns(2)
    a.button("🧠 Resolver com coloração de grafos", on_click=cb_resolver, type="primary")
    b.button("🔎 Verificar unicidade", on_click=cb_unicidade)
    u = ss.unic
    if u == "pendente":
        return
    if u is None:
        st.info("Não deu para decidir a unicidade dentro do limite de busca.")
    elif u == 1:
        st.success("Solução única: existe exatamente uma coloração que respeita as pistas.")
    elif u >= 2:
        st.info("Este tabuleiro tem **mais de uma solução**. Isso é esperado quando há poucas pistas "
                "sorteadas ao acaso; o algoritmo encontra uma delas.")
    else:
        st.error("Nenhuma solução: as pistas são incompatíveis.")


def pagina_tabuleiro():
    ss = st.session_state
    if ss.get("msg"):
        st.toast(ss.msg)
        ss.msg = None
    st.slider("Quantidade de pistas iniciais", 17, 81, key="n_pistas")
    st.button("🎲 Gerar novo tabuleiro", on_click=cb_gerar, type="primary")
    st.toggle("🎨 Colorir as células pelo número (visão de grafo)", key="modo_cor")

    pistas, algo, user, novo = estado_atual()
    atual = [p or a or u for p, a, u in zip(pistas, algo, user)]
    erros = {v for v in col.conflitos(atual) if not pistas[v]}
    sel = None
    if ss.res is None and ss.get("sel_r") and ss.get("sel_c"):
        sel = (ss.sel_r - 1) * N + (ss.sel_c - 1)

    st.markdown(html_tabuleiro(pistas, algo, user, erros, sel, novo, ss.modo_cor), unsafe_allow_html=True)
    if ss.modo_cor:
        st.markdown('<div class="leg"><i class="cor">Contorno escuro = pista</i></div>',
                    unsafe_allow_html=True)
    else:
        st.markdown('<div class="leg"><i class="pista">Pista</i><i class="algo">Algoritmo</i>'
                    '<i class="user">Você</i><i class="erro">Conflito</i></div>', unsafe_allow_html=True)

    if ss.res is None:
        bloco_jogo(pistas, atual)
    else:
        bloco_resultado(ss.res, pistas)
    bloco_solver()


# --------------------------------------------------------------------------- #
#  Seção: grafo
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner=False, max_entries=64)
def desenhar_grafo(valores, eh_pista, layout, destaque, todas):
    """Desenha G com NetworkX/Matplotlib e devolve a imagem PNG (bytes)."""
    G = col.GRAFO
    circ = layout == "Circular"
    pos = nx.circular_layout(G) if circ else {v: (v % N, N - 1 - v // N) for v in range(NV)}
    tam = 230 if circ else 640
    fig, ax = plt.subplots(figsize=(7, 7))

    if todas:
        nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#cbd5e1", width=0.35, alpha=0.55)
    if destaque is not None:
        viz = col.VIZINHOS[destaque]
        nx.draw_networkx_nodes(G, pos, nodelist=[destaque], node_size=tam * 2.6,
                               node_color="#fcd34d", ax=ax)
        nx.draw_networkx_nodes(G, pos, nodelist=list(viz), node_size=tam * 1.9,
                               node_color="#fecaca", ax=ax)
        nx.draw_networkx_edges(G, pos, ax=ax, edgelist=[(destaque, u) for u in viz],
                               edge_color="#dc2626", width=1.3, node_size=tam,
                               arrows=True, arrowstyle="-", connectionstyle="arc3,rad=0.22")
    nx.draw_networkx_nodes(
        G, pos, ax=ax, node_size=tam,
        node_color=[PALETA[x - 1] if x else "#ffffff" for x in valores],
        edgecolors=["#0f172a" if p else "#64748b" for p in eh_pista],
        linewidths=[2.6 if p else 0.8 for p in eh_pista])
    nx.draw_networkx_labels(G, pos, ax=ax, font_size=7 if circ else 11, font_weight="bold",
                            labels={v: (str(x) if x else "") for v, x in enumerate(valores)})
    ax.set_aspect("equal")
    ax.axis("off")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def pagina_grafo():
    ss = st.session_state
    st.markdown(f"O tabuleiro é o grafo **G = (V, E)** com **|V| = {NV}** vértices e "
                f"**|E| = {len(col.ARESTAS)}** arestas. Cada vértice tem grau 20 "
                "(8 na linha + 8 na coluna + 4 no bloco).")
    st.radio("Disposição dos vértices", ["Tabuleiro", "Circular"], horizontal=True, key="g_layout")
    st.checkbox("Mostrar todas as 810 arestas", key="g_todas")
    destaque = None
    if st.checkbox("Destacar os 20 vizinhos de um vértice", key="g_dest"):
        a, b = st.columns(2)
        a.selectbox("Linha do vértice", list(range(1, N + 1)), key="g_r")
        b.selectbox("Coluna do vértice", list(range(1, N + 1)), key="g_c")
        destaque = (ss.g_r - 1) * N + (ss.g_c - 1)

    pistas, algo, user, _ = estado_atual()
    valores = tuple(p or a or u for p, a, u in zip(pistas, algo, user))
    img = desenhar_grafo(valores, tuple(1 if p else 0 for p in pistas),
                         ss.g_layout, destaque, ss.g_todas)
    st.image(img)
    st.caption("Cada cor é um número de 1 a 9. Contorno escuro = pista (cor fixa). "
               "Vértices brancos ainda não foram coloridos. Arestas vermelhas ligam o vértice "
               "escolhido aos seus vizinhos: nenhum deles pode ter a mesma cor.")
    st.caption("A imagem acompanha o tabuleiro: use o passo a passo na seção Tabuleiro para ver "
               "a coloração sendo construída.")


# --------------------------------------------------------------------------- #
#  Seção: comparação e sobre
# --------------------------------------------------------------------------- #
def pagina_comparar():
    ss = st.session_state
    st.markdown("Roda os três algoritmos no tabuleiro atual "
                f"(limite de {LIMITE_COMP} s por algoritmo).")
    st.button("▶️ Rodar comparação", on_click=cb_comparar, type="primary")
    if ss.comp is None:
        st.caption("Ainda não rodou neste tabuleiro.")
        return
    df = ss.comp
    st.table(df.drop(columns="curto").set_index("Algoritmo"))
    st.caption("Tempo (ms) por algoritmo")
    st.bar_chart(df.set_index("curto")["Tempo (ms)"])
    st.markdown("- **DSATUR + backtracking** escolhe sempre o vértice mais restrito e volta atrás "
                "quando precisa: resolve qualquer tabuleiro.\n"
                "- **Backtracking sequencial** testa as células na ordem do tabuleiro, sem "
                "heurística: pode explodir com poucas pistas.\n"
                "- **DSATUR guloso** nunca volta atrás: é rápido, mas pode travar.")


def pagina_sobre():
    st.markdown(f"""
**Modelagem.** Cada célula é um vértice (81). Dois vértices são adjacentes se as células estão na
mesma linha, coluna ou bloco 3×3 (810 arestas, grau 20). Os números 1–9 são as 9 cores e as pistas
são vértices pré-coloridos. Resolver o Sudoku é **estender uma pré-coloração a uma coloração
própria com 9 cores**.

**Algoritmo principal: DSATUR + backtracking.** A *saturação* de um vértice é o número de cores
diferentes já usadas por seus vizinhos. O algoritmo colore sempre o vértice de maior saturação
(empate: mais vizinhos sem cor), testa as cores possíveis e, se algum vértice ficar sem cor
disponível, desfaz a última escolha. Como o espaço de busca é percorrido por completo, ele
sempre encontra uma solução quando ela existe.

**Geração de tabuleiros.** Sorteia-se uma coloração completa (3 blocos diagonais aleatórios +
DSATUR com cores embaralhadas) e mantêm-se `n` células sorteadas como pistas. Assim o tabuleiro
tem pelo menos uma solução.

**Validação.** Percorre as 810 arestas e confere que nenhuma tem pontas com a mesma cor, que
todos os 81 vértices têm cor e que as pistas não mudaram.

**Unicidade.** O mesmo algoritmo conta soluções e para ao achar a segunda.
""")


# --------------------------------------------------------------------------- #
#  Programa principal
# --------------------------------------------------------------------------- #
st.markdown(CSS, unsafe_allow_html=True)
iniciar()
st.header("🧩 Sudoku e coloração de grafos")
st.caption("Cada célula é um vértice; células na mesma linha, coluna ou bloco são adjacentes; "
           "os números 1 a 9 são as nove cores.")
pagina = st.radio("Seção", PAGINAS, horizontal=True, key="pagina", label_visibility="collapsed")
if pagina == PAGINAS[0]:
    pagina_tabuleiro()
elif pagina == PAGINAS[1]:
    pagina_grafo()
elif pagina == PAGINAS[2]:
    pagina_comparar()
else:
    pagina_sobre()
