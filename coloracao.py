"""
Sudoku como problema de coloração de grafos.

Modelagem
---------
* Cada célula do tabuleiro 9x9 é um vértice (81 vértices, numerados 0..80 por linha).
* Dois vértices são adjacentes se as células estão na mesma linha, na mesma coluna
  ou no mesmo bloco 3x3  ->  cada vértice tem grau 20 e o grafo tem 810 arestas.
* Os números 1..9 são as 9 cores disponíveis.
* As pistas são vértices pré-coloridos (cores fixas).

Resolver o Sudoku = estender a pré-coloração a uma coloração própria com 9 cores.

Algoritmos implementados
------------------------
1. "dsatur_bt"      DSATUR + backtracking (exato) - algoritmo principal.
2. "bt_simples"     Backtracking sequencial, sem heurística (para comparação).
3. "dsatur_guloso"  DSATUR guloso, sem retrocesso (para comparação).

Todas as contagens de "tentativas" correspondem ao número de cores atribuídas
a vértices durante a busca (nós visitados da árvore de busca).
"""
import random
import time
from dataclasses import dataclass, field

import networkx as nx

N = 9
NV = N * N
TODAS = (1 << N) - 1                       # máscara 0b111111111: as 9 cores livres
POP = [bin(m).count("1") for m in range(1 << N)]   # nº de bits ligados (tamanho do domínio)

ALGORITMOS = {
    "dsatur_bt": "DSATUR + backtracking (exato)",
    "bt_simples": "Backtracking sequencial (sem heurística)",
    "dsatur_guloso": "DSATUR guloso (sem retrocesso)",
}


# --------------------------------------------------------------------------- #
#  Grafo do Sudoku
# --------------------------------------------------------------------------- #
def construir_grafo() -> nx.Graph:
    """Grafo G=(V,E): 81 vértices; arestas entre células da mesma linha, coluna ou bloco."""
    G = nx.Graph()
    G.add_nodes_from(range(NV))
    for v in range(NV):
        rv, cv = divmod(v, N)
        for u in range(v + 1, NV):
            ru, cu = divmod(u, N)
            if rv == ru or cv == cu or (rv // 3 == ru // 3 and cv // 3 == cu // 3):
                G.add_edge(v, u)
    return G


GRAFO = construir_grafo()
VIZINHOS = [tuple(sorted(GRAFO.neighbors(v))) for v in range(NV)]
ARESTAS = list(GRAFO.edges())


# --------------------------------------------------------------------------- #
#  Resultado
# --------------------------------------------------------------------------- #
class LimiteExcedido(Exception):
    """Levantada quando a busca passa do limite de tempo ou de nós."""


@dataclass
class Resultado:
    algoritmo: str
    ok: bool
    status: str
    cores: list                                   # coloração final (ou parcial, se falhou)
    ordem: list = field(default_factory=list)     # vértices coloridos pelo algoritmo, em ordem
    tentativas: int = 0
    retrocessos: int = 0
    tempo: float = 0.0                            # segundos


# --------------------------------------------------------------------------- #
#  DSATUR (com ou sem backtracking)
# --------------------------------------------------------------------------- #
class DSATUR:
    """
    Mantém, para cada vértice, o conjunto de cores ainda possíveis (máscara de bits).
    Saturação de v = nº de cores diferentes já usadas pelos vizinhos = 9 - |domínio(v)|.

    Regra DSATUR: colorir o vértice de MAIOR saturação (menor domínio); empate -> o que
    tem mais vizinhos ainda sem cor. Se algum vértice sem cor ficar sem nenhuma cor
    possível, o ramo é abandonado (verificação adiante + backtracking).
    """

    def __init__(self, pistas, limite_tempo=None, limite_nos=None, embaralhar=False):
        self.cor = [0] * NV
        self.cnt = [[0] * (N + 1) for _ in range(NV)]   # cnt[v][c] = vizinhos de v com cor c
        self.dom = [TODAS] * NV                          # cores possíveis para v
        self.sem_cor = [len(VIZINHOS[v]) for v in range(NV)]  # vizinhos ainda sem cor
        self.ordem = []
        self.tentativas = 0
        self.retrocessos = 0
        self.falha = None
        self.embaralhar = embaralhar
        self.limite_nos = limite_nos
        self._fim = None if limite_tempo is None else time.perf_counter() + limite_tempo
        self.invalido = False
        for v, c in enumerate(pistas):               # vértices pré-coloridos (pistas)
            if c:
                if not (self.dom[v] >> (c - 1)) & 1:  # cor já proibida por outra pista vizinha
                    self.invalido = True
                self.atribuir(v, c)

    # -- operações básicas -------------------------------------------------- #
    def atribuir(self, v, c):
        """Colore v com c. Retorna False se algum vizinho sem cor ficou sem opções."""
        self.cor[v] = c
        bit = 1 << (c - 1)
        ok = True
        for u in VIZINHOS[v]:
            self.sem_cor[u] -= 1
            k = self.cnt[u]
            k[c] += 1
            if k[c] == 1:
                self.dom[u] &= ~bit
            if self.cor[u] == 0 and self.dom[u] == 0:
                ok = False
        return ok

    def desfazer(self, v):
        c = self.cor[v]
        bit = 1 << (c - 1)
        self.cor[v] = 0
        for u in VIZINHOS[v]:
            self.sem_cor[u] += 1
            k = self.cnt[u]
            k[c] -= 1
            if k[c] == 0:
                self.dom[u] |= bit

    def escolher(self):
        """Próximo vértice pela regra DSATUR (None se todos já têm cor)."""
        melhor, menor_dom, desempate = None, N + 1, -1
        for v in range(NV):
            if self.cor[v]:
                continue
            d = POP[self.dom[v]]
            if d < menor_dom or (d == menor_dom and self.sem_cor[v] > desempate):
                melhor, menor_dom, desempate = v, d, self.sem_cor[v]
                if d <= 1:          # vértice forçado (ou sem saída): não há o que comparar
                    break
        return melhor

    def candidatas(self, v):
        d = self.dom[v]
        cs = [c for c in range(1, N + 1) if (d >> (c - 1)) & 1]
        if self.embaralhar:
            random.shuffle(cs)
        return cs

    def _checar(self):
        if self.limite_nos is not None and self.tentativas > self.limite_nos:
            raise LimiteExcedido
        if self._fim is not None and (self.tentativas & 255) == 0 and time.perf_counter() > self._fim:
            raise LimiteExcedido

    # -- variantes ------------------------------------------------------------ #
    def busca(self):
        """DSATUR + backtracking: encontra UMA coloração (ou prova que não existe)."""
        v = self.escolher()
        if v is None:
            return True
        for c in self.candidatas(v):
            self.tentativas += 1
            self._checar()
            ok = self.atribuir(v, c)
            self.ordem.append(v)
            if ok and self.busca():
                return True
            self.ordem.pop()
            self.desfazer(v)
            self.retrocessos += 1
        return False

    def contar(self, limite=2):
        """Conta colorações completas distintas, parando ao atingir `limite`."""
        v = self.escolher()
        if v is None:
            return 1
        total = 0
        for c in self.candidatas(v):
            self.tentativas += 1
            self._checar()
            if self.atribuir(v, c):
                total += self.contar(limite - total)
            self.desfazer(v)
            if total >= limite:
                break
        return total

    def guloso(self):
        """DSATUR clássico: sempre a menor cor disponível, sem nunca voltar atrás."""
        while True:
            v = self.escolher()
            if v is None:
                return True
            if self.dom[v] == 0:
                self.falha = v
                return False
            c = (self.dom[v] & -self.dom[v]).bit_length()   # menor cor possível
            self.tentativas += 1
            self.atribuir(v, c)
            self.ordem.append(v)


# --------------------------------------------------------------------------- #
#  Backtracking sequencial (sem heurística) - baseline para comparação
# --------------------------------------------------------------------------- #
def _bt_simples(pistas, limite_tempo):
    cor = list(pistas)
    livres = [v for v in range(NV) if not cor[v]]
    n = len(livres)
    ultima = [0] * (n + 1)
    fim = None if limite_tempo is None else time.perf_counter() + limite_tempo
    tentativas = retro = 0
    i = 0
    while 0 <= i < n:
        v = livres[i]
        viz = VIZINHOS[v]
        for c in range(ultima[i] + 1, N + 1):
            if all(cor[u] != c for u in viz):
                cor[v] = c
                ultima[i] = c
                tentativas += 1
                break
        else:                                  # nenhuma cor serve: volta um nível
            cor[v] = 0
            ultima[i] = 0
            retro += 1
            i -= 1
            continue
        if fim is not None and (tentativas & 1023) == 0 and time.perf_counter() > fim:
            return None, cor, livres[:i], tentativas, retro
        i += 1
        if i < n:
            ultima[i] = 0
    return i >= n, cor, livres, tentativas, retro


# --------------------------------------------------------------------------- #
#  Interface pública
# --------------------------------------------------------------------------- #
def resolver(pistas, algoritmo="dsatur_bt", limite_tempo=None, embaralhar=False) -> Resultado:
    """Completa a coloração parcial `pistas` (lista de 81 ints, 0 = vazio)."""
    t0 = time.perf_counter()
    if algoritmo == "bt_simples":
        if conflitos(pistas):
            return Resultado(algoritmo, False, "As pistas estão em conflito", list(pistas),
                             tempo=time.perf_counter() - t0)
        ok, cor, ordem, tent, retro = _bt_simples(pistas, limite_tempo)
        if ok is None:
            status = f"Tempo limite ({limite_tempo:g} s) excedido"
        else:
            status = "Resolvido" if ok else "Sem solução"
        return Resultado(algoritmo, bool(ok), status, cor, ordem if ok is not False else [],
                         tent, retro, time.perf_counter() - t0)

    b = DSATUR(pistas, limite_tempo=limite_tempo, embaralhar=embaralhar)
    if b.invalido:
        return Resultado(algoritmo, False, "As pistas estão em conflito", list(pistas),
                         tempo=time.perf_counter() - t0)
    try:
        if algoritmo == "dsatur_guloso":
            ok = b.guloso()
            status = "Resolvido" if ok else "Travou: um vértice ficou sem cor possível (sem retrocesso)"
        else:
            ok = b.busca()
            status = "Resolvido" if ok else "Sem solução"
    except LimiteExcedido:
        ok, status = False, f"Tempo limite ({limite_tempo:g} s) excedido"
    return Resultado(algoritmo, ok, status, list(b.cor), list(b.ordem),
                     b.tentativas, b.retrocessos, time.perf_counter() - t0)


def contar_solucoes(pistas, limite=2, limite_nos=300_000):
    """Nº de soluções (até `limite`). None = indeterminado (estourou o limite de busca)."""
    b = DSATUR(pistas, limite_nos=limite_nos)
    if b.invalido:
        return 0
    try:
        return b.contar(limite)
    except LimiteExcedido:
        return None


# --------------------------------------------------------------------------- #
#  Geração de tabuleiros
# --------------------------------------------------------------------------- #
def gerar_solucao_completa():
    """Coloração completa aleatória: 3 blocos diagonais sorteados + DSATUR com cores embaralhadas."""
    base = [0] * NV
    for b in range(3):
        nums = random.sample(range(1, N + 1), N)
        for k, num in enumerate(nums):
            base[(3 * b + k // 3) * N + 3 * b + k % 3] = num
    return resolver(base, "dsatur_bt", embaralhar=True).cores


def gerar_tabuleiro(n_pistas):
    """
    Tabuleiro com `n_pistas` pistas em posições aleatórias. Como as pistas são copiadas de
    uma coloração completa válida, existe PELO MENOS UMA solução (a solução-semente).
    """
    completo = gerar_solucao_completa()
    manter = set(random.sample(range(NV), n_pistas))
    return [completo[v] if v in manter else 0 for v in range(NV)]


def gerar_tabuleiro_unico(n_pistas, tempo_max=4.0):
    """
    Tabuleiro com SOLUÇÃO ÚNICA. Parte de uma coloração completa e vai apagando células
    em ordem aleatória, mantendo cada apagamento só se o tabuleiro continuar com uma única
    solução. Devolve (pistas, quantidade_real, unica). Se não for possível chegar a
    `n_pistas` dentro do tempo, devolve o menor tabuleiro obtido (quantidade_real > n_pistas).
    """
    fim = time.perf_counter() + tempo_max
    melhor = None
    while True:
        pistas = gerar_solucao_completa()
        qtd = NV
        for v in random.sample(range(NV), NV):
            if qtd <= n_pistas or time.perf_counter() > fim:
                break
            guardado, pistas[v] = pistas[v], 0
            if contar_solucoes(pistas, 2, 100_000) == 1:
                qtd -= 1
            else:
                pistas[v] = guardado
        if qtd <= n_pistas:
            return pistas, qtd, True
        if melhor is None or qtd < melhor[1]:
            melhor = (list(pistas), qtd, True)
        if time.perf_counter() > fim:
            return melhor


def dica(valores, preferida=None):
    """
    Sugere uma célula. Usa a `preferida` (se estiver vazia) ou o vértice que o DSATUR
    escolheria agora: o mais restrito. Devolve dict, ou um texto de erro.
    """
    if conflitos(valores):
        return "conflito"
    r = resolver(valores, "dsatur_bt", limite_tempo=3)
    if not r.ok:
        return "tempo" if r.status.startswith("Tempo") else "sem_solucao"
    b = DSATUR(valores)
    v = preferida if preferida is not None and not valores[preferida] else b.escolher()
    if v is None:
        return "completo"
    return {"cell": v, "value": r.cores[v], "restr": POP[b.dom[v]]}


# --------------------------------------------------------------------------- #
#  Validação
# --------------------------------------------------------------------------- #
def conflitos(valores):
    """Vértices que fazem parte de alguma aresta cujas pontas têm a mesma cor."""
    ruins = set()
    for v, u in ARESTAS:
        if valores[v] and valores[v] == valores[u]:
            ruins.update((v, u))
    return ruins


def validar(valores, pistas):
    """Checa se `valores` é uma coloração própria completa que respeita as pistas."""
    arestas_ruins = sum(1 for v, u in ARESTAS if valores[v] and valores[v] == valores[u])
    return {
        "coloridos": sum(1 for x in valores if x),
        "arestas_ruins": arestas_ruins,
        "pistas_ok": all(p == 0 or valores[i] == p for i, p in enumerate(pistas)),
        "valida": all(valores) and arestas_ruins == 0
                  and all(p == 0 or valores[i] == p for i, p in enumerate(pistas)),
    }
