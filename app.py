"""
Atividade 4 - Sudoku como coloração de grafos.

A tela é um componente web próprio (pasta `componente/`): o tabuleiro é clicável, tem anotações,
desfazer, cronômetro e teclado. O Python (este arquivo + coloracao.py + grafo_viz.py) cuida do
grafo, da geração dos tabuleiros, dos algoritmos de coloração e da validação.

Execute localmente com:   streamlit run app.py
"""
from pathlib import Path

import networkx as nx
import streamlit as st
import streamlit.components.v1 as components

import coloracao as col
import grafo_viz

RAIZ = Path(__file__).parent
ICONE = RAIZ / "icone.png"
LIMITE_RESOLVER = 10     # segundos
LIMITE_COMPARAR = 5      # segundos por algoritmo

st.set_page_config(page_title="Sudoku e coloração de grafos",
                   page_icon=str(ICONE) if ICONE.exists() else "🧩",
                   layout="wide", initial_sidebar_state="collapsed")

# esconde a moldura do Streamlit e combina o fundo da página com o do componente
st.markdown("""
<style>
:root{--bg:#f4f5f7}
@media (prefers-color-scheme:dark){:root{--bg:#0f1218}}
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:var(--bg)!important}
header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],
[data-testid="stStatusWidget"],footer,#MainMenu{display:none!important}
.block-container{max-width:1100px!important;padding:.9rem .9rem 2rem!important}
[data-testid="stElementContainer"],[data-stale="true"],.stale-element{opacity:1!important;transition:none!important}
iframe{border:0!important;color-scheme:normal}
</style>
""", unsafe_allow_html=True)

componente = components.declare_component("sudoku_ui", path=str(RAIZ / "componente"))


@st.cache_resource
def dados_grafo():
    """Arestas e posições circulares do grafo (modelo NetworkX) enviadas ao componente."""
    pos = nx.circular_layout(col.GRAFO)
    return {"arestas": [list(e) for e in col.ARESTAS],
            "circular": [[float(pos[v][0]), float(pos[v][1])] for v in range(col.NV)]}


# --------------------------------------------------------------------------- #
#  Estado
# --------------------------------------------------------------------------- #
def novo_jogo(n, unica):
    ss = st.session_state
    if unica:
        pistas, real, ok = col.gerar_tabuleiro_unico(n)
    else:
        pistas, real, ok = col.gerar_tabuleiro(n), n, False
    ss.pistas = pistas
    ss.user = [0] * col.NV
    ss.notas = [0] * col.NV
    ss.tempo = 0
    ss.stats = {"erros": 0, "dicas": 0}
    ss.res = None
    ss.unic = None
    ss.comp = None
    ss.png = None
    ss.dica = None
    ss.info = {"pedido": n, "real": real, "unica": ok}
    ss.versao = ss.get("versao", 0) + 1


def iniciar():
    ss = st.session_state
    if "pistas" not in ss:
        ss.ack = None
        ss.ultimo_uid = None
        ss.msg = None
        ss.n_pistas = 30
        novo_jogo(30, True)


def _lista81(x, maximo):
    ok = (isinstance(x, list) and len(x) == col.NV
          and all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i <= maximo for i in x))
    return x if ok else None


def tratar(ev):
    """Executa a ação pedida pelo componente."""
    ss = st.session_state
    acao, uid = ev.get("acao"), ev["uid"]
    if acao == "novo":
        n = max(17, min(81, int(ev.get("n", 30))))
        ss.n_pistas = n
        novo_jogo(n, bool(ev.get("unica")))
    elif acao == "sync":
        user, notas = _lista81(ev.get("user"), 9), _lista81(ev.get("notas"), 511)
        if user is not None and notas is not None:
            ss.user, ss.notas = user, notas
            ss.tempo = max(0, int(ev.get("tempo", 0)))
            ss.stats = {"erros": max(0, int(ev.get("erros", 0))), "dicas": max(0, int(ev.get("dicas", 0)))}
    elif acao == "resolver":
        alg = ev.get("alg") if ev.get("alg") in col.ALGORITMOS else "dsatur_bt"
        r = col.resolver(ss.pistas, alg, limite_tempo=LIMITE_RESOLVER)
        ss.res = {"id": uid, "alg": alg, "nome": col.ALGORITMOS[alg], "ok": r.ok, "status": r.status,
                  "cores": r.cores, "ordem": r.ordem, "tentativas": r.tentativas,
                  "retrocessos": r.retrocessos, "tempo": r.tempo,
                  "valid": col.validar(r.cores, ss.pistas) if r.ok else None}
    elif acao == "voltar":
        ss.res = None
    elif acao == "unic":
        ss.unic = {"id": uid, "valor": col.contar_solucoes(ss.pistas)}
    elif acao == "dica":
        user = _lista81(ev.get("user"), 9)
        if user is not None:
            ss.user = user
            atual = [p or u for p, u in zip(ss.pistas, user)]
            sel = ev.get("sel")
            sel = sel if isinstance(sel, int) and 0 <= sel < col.NV else None
            d = col.dica(atual, sel)
            ss.dica = {"id": uid, **(d if isinstance(d, dict) else {"erro": d})}
    elif acao == "comparar":
        linhas = []
        for chave, nome in col.ALGORITMOS.items():
            r = col.resolver(ss.pistas, chave, limite_tempo=LIMITE_COMPARAR)
            linhas.append({"nome": nome, "ok": r.ok, "status": r.status, "tempo_ms": r.tempo * 1000,
                           "tentativas": r.tentativas, "retrocessos": r.retrocessos})
        ss.comp = {"id": uid, "linhas": linhas}
    elif acao == "png":
        valores = _lista81(ev.get("valores"), 9)
        if valores is not None:
            layout = "circular" if ev.get("layout") == "circular" else "tabuleiro"
            dest = ev.get("destaque")
            dest = dest if isinstance(dest, int) and 0 <= dest < col.NV else None
            b64 = grafo_viz.desenhar_b64(valores, [1 if p else 0 for p in ss.pistas],
                                         layout, dest, bool(ev.get("todas")))
            ss.png = {"id": uid, "b64": b64}


iniciar()
ss = st.session_state

ev = ss.get("ui")
if isinstance(ev, dict) and ev.get("uid") and ev["uid"] != ss.ultimo_uid:
    ss.ultimo_uid = ev["uid"]
    try:
        tratar(ev)
    except Exception as erro:                       # nunca deixa a interface esperando
        ss.msg = {"id": ev["uid"], "texto": f"Não foi possível concluir a ação ({erro.__class__.__name__})."}
    ss.ack = ev["uid"]

png, ss.png = ss.png, None          # a imagem só viaja uma vez
componente(
    versao=ss.versao, pistas=ss.pistas, user=ss.user, notas=ss.notas, tempo=ss.tempo,
    stats=ss.stats, res=ss.res, unic=ss.unic, comp=ss.comp, dica=ss.dica, png=png,
    info=ss.info, msg=ss.msg, ack=ss.ack, n_pistas=ss.n_pistas, algs=col.ALGORITMOS,
    grafo=dados_grafo(), key="ui", default=None,
)
