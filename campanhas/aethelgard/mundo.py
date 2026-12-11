"""O mapa do mundo de Aethelgard, para a Área do Mestre.

Junta as folhas de hexágonos de Dyson Logos num mapa só de Aethelgard, com os
três continentes encostados na mesma grade, e num mapa de cada continente. Tudo
em tinta como os recortes de regioes.py (cortado na borda dos hexágonos, grade
cinza, o mar das folhas incluído). Drayone, a região da campanha (a folha A de
The Autumn Lands), fica marcada de vermelho.

    python campanhas/aethelgard/mundo.py

Baixa as folhas que faltarem para campanhas/aethelgard/dyson/ (fora do git) e
grava campanhas/aethelgard/mundo/*.webp (um por continente, o do mundo e o recorte de
Drayone); o area_mestre.py embute cada um na página do lugar que ele mostra.

Como as folhas se encaixam (medido uma vez, guardado aqui):
- GRADE: lado do hexágono e centro do hexágono (0, 0) de cada folha, em pixels
  da folha com 2400 px de largura;
- CONTINENTES: em que hexágono da grade do continente cai o (0, 0) de cada
  folha. Autumn e Midsummer saíram das montagens do próprio Dyson; Serpent,
  do desenho que continua de uma folha para a outra.
Nome e epíteto de continente: mude em CONTINENTES. Lugar marcado: MARCAS do regioes.py.
"""
import heapq
import math
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

from mapa import FONTES, SANGUE
from regioes import MARCAS, lugar_do_nome

AQUI = Path(__file__).resolve().parent
FOLHAS = AQUI / 'dyson'
SAIDA = AQUI / 'mundo'
PUBLICO = AQUI.parent.parent / 'docs' / 'assets' / 'images' / 'aethelgard'   # mapas da wiki dos jogadores
# Lugares de Drayone que o grupo já conhece: só esses aparecem no mapa de Aldmere dos jogadores.
# Quando o grupo descobrir um lugar, ponha o nome dele aqui (igual ao de MARCAS, no regioes.py).
CONHECIDOS = {'Java', 'Torre Vermelha', 'Cidadela', 'Cidade Perdida'}
R3 = math.sqrt(3)
TINTA = (20, 18, 16)
L_TRABALHO = 64          # lado do hexágono enquanto monta (desenha grande e reduz no fim)
L_FINAL = 34             # lado do hexágono nos mapas dos continentes
L_DRAYONE = 50           # lado do hexágono no recorte de Drayone
L_TRABALHO_MUNDO = 48    # lado enquanto monta Aethelgard inteira
L_MUNDO = 22             # lado do hexágono no mapa de Aethelgard

SITE = 'https://dysonlogos.blog/wp-content/uploads/'
ARQUIVOS = {
    'aut-a': '2024/09/random-hexmap-a.png', 'aut-b': '2024/09/random-hexmap-b.png',
    'aut-c': '2024/10/autumn-lands-map-3.png', 'aut-d': '2024/11/autumn-lands-4.png',
    'aut-e': '2024/12/autumn-lands-5.png', 'aut-f': '2025/01/autumn-lands-map-6.jpg',
    'aut-g': '2025/02/random-hexmap-7.png', 'aut-h': '2025/03/autumn-lands-map-8.png',
    'aut-i': '2025/04/autumn-lands-map-i.png',
    'ser-1': '2025/10/serpent-lands-1.png', 'ser-2': '2025/11/serpent-lands-2.png',
    'ser-3': '2025/12/serpent-lands-3.png', 'ser-4': '2026/04/serpent-lands-map-4.png',
    'mid-1': '2022/06/junehexes-1.png', 'mid-2': '2022/06/junehexes-2.png', 'mid-3': '2022/06/junehexes-3.png',
    'mid-4': '2022/06/junehexes-4.png', 'mid-5': '2022/06/junehexes-5.png', 'mid-6': '2022/06/junehexes-6.png',
}

# folha: (lado, centro x, centro y do hexágono (0, 0)), em pixels da folha com 2400 px de largura
GRADE = {
    'aut-a': (79.2, 68.0, 68.0), 'aut-b': (79.2, 68.0, 68.0), 'aut-c': (79.15, -50.0, 0.0),
    'aut-d': (79.15, -48.0, 68.0), 'aut-e': (79.15, -50.0, 0.0), 'aut-f': (79.25, 46.0, 68.0),
    'aut-g': (79.15, 48.0, -68.0), 'aut-h': (77.0, 26.0, 74.0), 'aut-i': (77.0, -58.0, -2.0),
    'mid-1': (138.65, -154.0, 118.0), 'mid-2': (138.7, -154.0, 118.0), 'mid-3': (138.65, -154.0, 118.0),
    'mid-4': (138.65, -154.0, 118.0), 'mid-5': (138.65, -154.0, 118.0), 'mid-6': (138.7, -154.0, 118.0),
    'ser-1': (115.5, 110.0, 140.0), 'ser-2': (115.55, 156.0, 40.0), 'ser-3': (115.55, 156.0, 40.0),
    'ser-4': (115.55, 156.0, 40.0),
}

# O que apagar de cada folha: a tarja "Supported on Patreon" (lado, largura) e o título com a rosa dos ventos
TARJA = {
    'aut-a': {'esq': 72}, 'aut-b': {'esq': 72}, 'aut-c': {'esq': 70}, 'aut-d': {'dir': 70}, 'aut-e': {'esq': 70},
    'aut-f': {'esq': 70}, 'aut-g': {'esq': 70}, 'aut-h': {'esq': 70},
    'aut-i': {'caixas': [(1580, 1480, 2170, 1600), (2090, 1200, 2330, 1600)]},
    'ser-1': {'topo': 95}, 'ser-3': {'topo': 105}, 'ser-4': {'dir': 70},
    'mid-1': {'dir': 75}, 'mid-2': {'dir': 75}, 'mid-3': {'dir': 75}, 'mid-4': {'dir': 75},
    'mid-5': {'dir': 75}, 'mid-6': {'dir': 75},
}

# arquivo: ((nome, epíteto ou None), folhas -> hexágono da folha no continente). A primeira folha ganha nas sobras.
CONTINENTES = {
    'aldmere': (('Aldmere', 'O Império'), {
        'aut-a': (18, 3), 'aut-b': (36, -6), 'aut-c': (17, -8), 'aut-d': (36, -17), 'aut-e': (-1, 1),
        'aut-f': (0, 12), 'aut-g': (0, 22), 'aut-h': (19, 14), 'aut-i': (37, 4)}),
    'sylmareth': (('Sylmareth', 'As Terras Velhas'), {
        'mid-6': (0, 0), 'mid-2': (10, -5), 'mid-5': (0, 8), 'mid-1': (10, 3), 'mid-4': (0, 16), 'mid-3': (10, 11)}),
    'ophidra': (('Ophidra', 'O Império Afogado'), {
        'ser-4': (0, 0), 'ser-3': (12, -6), 'ser-2': (24, -12), 'ser-1': (37, -18)}),
}
DRAYONE = ('aldmere', 'aut-a', 'DRAYONE')
# As outras regiões do Império de Aldmere: folha de onde a região nasce, nome (no meio da terra da
# folha), deslocamento em hexágonos a partir dali (para fugir de montanha ou de mar) e cor.
# O território não é a folha: cada região cresce a partir do nome, e custa mais atravessar
# montanha, floresta fechada e mar (veja territorios). Drayone fica como está, em vermelho.
REGIOES = {
    'aut-f': ('TERRAS DA COROA', (0, -2), (34, 74, 178)), 'aut-e': ('VALDREK', (0, 0), (96, 100, 116)),
    'aut-c': ('LORVANE', (0, 0), (14, 140, 150)), 'aut-d': ('ILHAS DE SAL', (0, 0), (126, 62, 170)),
    'aut-b': ('ILHAS DO MEIO', (0, 0), (222, 96, 12)), 'aut-i': ('COSTA ÂMBAR', (0, 0), (214, 168, 0)),
    'aut-h': ('MARCA DO SUL', (0, 0), (122, 70, 30)), 'aut-g': ('BRENHOLD', (0, 0), (30, 120, 50)),
}
# Quanto cada região se estende além do normal (menor = vai mais longe): a Coroa é a maior.
_DONO_ALDMERE = {}   # as regiões do mapa de Aldmere, guardadas para o mapa do mundo
ALCANCE = {'aut-f': 0.82, 'aut-g': 0.95}
MAR = (172, 202, 222)      # o oceano do mapa do mundo
COR_DRAYONE_MUNDO = (178, 34, 28)   # Drayone no mapa do mundo: vermelha como no mapa de Aldmere, sem o contorno
MAR_GRADE = (140, 172, 196)
# A capital: folha e hexágono da folha
CAPITAL = ('aut-f', (7, 9), 'Valcorte')
# Hexágono (q, r) do mapa.py dentro da folha A -> hexágono da folha: (q - 1, r - 1)
DE_MAPA_PARA_FOLHA = (-1, -1)

# Aethelgard inteira: onde cai o hexágono (0, 0) de cada continente na grade de Aldmere.
# Sylmareth (Midsummer) encosta no norte de Aldmere (Autumn C) como na montagem do Dyson; Ophidra
# (Serpent) encosta no sul, na posição em que mais terra encontra terra e mar encontra mar na emenda,
# com a ponta leste (as ilhas do Serpent 1) embaixo do mar de ilhas do Autumn I.
MUNDO_NOME = 'Aethelgard'
MUNDO = {'aldmere': (0, 0), 'sylmareth': (16, -32), 'ophidra': (7, 30)}
# onde vai o nome de cada continente no mapa de Aethelgard: perto das folhas da lista
ROTULOS = {'aldmere': ['aut-f'], 'sylmareth': ['mid-5', 'mid-1'], 'ophidra': ['ser-3', 'ser-2']}


def baixar():
    FOLHAS.mkdir(exist_ok=True)
    for n, caminho in ARQUIVOS.items():
        destino = FOLHAS / f'{n}.png'
        if destino.exists():
            continue
        pedido = urllib.request.Request(f'{SITE}{caminho}?w=2400', headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(pedido) as resposta:
            dados = resposta.read()
        bruto = FOLHAS / f'{n}.tmp'
        bruto.write_bytes(dados)
        Image.open(bruto).convert('RGB').save(destino)
        bruto.unlink()
        print('baixada', n)
        time.sleep(4)   # o site recusa pedidos em sequência rápida


def hexagono(cx, cy, L):
    return np.array([(cx + L * math.cos(math.radians(60 * i)), cy + L * math.sin(math.radians(60 * i)))
                     for i in range(6)], np.float32)


def recorte_local(img, p):
    """Parte de img sob o polígono p: (pedaço, máscara do polígono no pedaço)."""
    x0, y0 = np.floor(p.min(axis=0)).astype(int)
    x1, y1 = np.ceil(p.max(axis=0)).astype(int) + 1
    h, w = img.shape[:2]
    a, b, c, d = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
    if a >= c or b >= d:
        return None, None, 0
    m = np.zeros((d - b, c - a), np.uint8)
    cv2.fillPoly(m, [np.round(p - (a, b)).astype(np.int32)], 1)
    cheio = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.fillPoly(cheio, [np.round(p - (x0, y0)).astype(np.int32)], 1)
    return img[b:d, a:c], m, cheio.sum()


def preparar(n, L0):
    """Folha sem tarja nem grade vermelha, escalada para lado L0, com a área que tem mapa."""
    im = cv2.imdecode(np.fromfile(FOLHAS / f'{n}.png', np.uint8), cv2.IMREAD_COLOR)  # imread não aceita acento
    h, w = im.shape[:2]
    valido = np.full((h, w), 255, np.uint8)
    for lado, larg in TARJA.get(n, {}).items():
        if lado == 'caixas':
            for x0, y0, x1, y1 in larg:
                im[y0:y1, x0:x1] = 255
            continue
        faixa = {'esq': np.s_[:, :larg], 'dir': np.s_[:, w - larg:], 'topo': np.s_[:larg, :],
                 'base': np.s_[h - larg:, :]}[lado]
        im[faixa] = 255
        valido[faixa] = 0
    b, g, r = [im[:, :, k].astype(int) for k in range(3)]
    vermelho = (r - g) > 25
    cinza = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    # papel branco: o JPG da folha F tem papel cinza, mais escuro na borda. O fundo de cada ponto é
    # o bloco mais claro em volta (média de blocos de 16 px, para o ruído do JPG não contar)
    so_mapa = cinza.astype(np.float32)
    so_mapa[valido == 0] = np.nan
    hb, wb = h // 16, w // 16
    blocos = np.nanmean(so_mapa[:hb * 16, :wb * 16].reshape(hb, 16, wb, 16), axis=(1, 3))
    blocos = np.nan_to_num(blocos, nan=0).astype(np.float32)
    blocos = cv2.dilate(blocos, np.ones((7, 7), np.uint8))
    fundo = cv2.resize(cv2.GaussianBlur(blocos, (0, 0), 2), (w, h), interpolation=cv2.INTER_LINEAR)
    fundo = np.clip(fundo - 4, 170, 255)        # um pouco abaixo da média, para o papel virar branco
    cinza = np.clip(cinza.astype(np.float32) * 255 / fundo, 0, 255).astype(np.uint8)
    grade = vermelho | (cinza < 110)
    cinza[vermelho] = 255
    cinza[cinza > 215] = 255        # sobras claras da grade vermelha
    L, ox, oy = GRADE[n]
    s = L0 / L
    cinza = cv2.resize(cinza, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    H, W = cinza.shape
    valido = cv2.resize(valido, (W, H), interpolation=cv2.INTER_NEAREST)
    grade = cv2.resize(grade.astype(np.uint8) * 255, (W, H), interpolation=cv2.INTER_AREA)
    ox, oy = ox * s, oy * s
    tinta = (cinza < 140).astype(np.uint8)
    area = np.zeros((H, W), np.uint8)
    qs = int(W / (1.5 * L0)) + 3
    for q in range(-3, qs):
        for rr in range(-qs // 2 - 4, int(H / (R3 * L0)) + qs // 2 + 4):
            cx, cy = ox + 1.5 * L0 * q, oy + R3 * L0 * (rr + q / 2)
            if not (-L0 < cx < W + L0 and -L0 < cy < H + L0):
                continue
            p = hexagono(cx, cy, L0)
            t, mi, _ = recorte_local(tinta, hexagono(cx, cy, L0 * 0.8))
            gr, mg, _ = recorte_local(grade, p)
            if t is None:
                continue
            sinal_tinta = t[mi > 0].mean() if mi.any() else 0
            sinal_grade = (gr[mg > 0] > 60).mean() if mg.any() else 0
            if sinal_tinta > 0.01 or sinal_grade > 0.12:
                cv2.fillPoly(area, [np.round(p).astype(np.int32)], 1)
    return cinza, ((valido > 0) & (area > 0)).astype(np.uint8), (ox, oy)


def montar(folhas, L0):
    """As folhas numa tela só. Devolve tinta, cobertura, dono de cada pixel e o centro do hexágono (0, 0)."""
    prep = {n: preparar(n, L0) for n in folhas}
    pos = {n: (1.5 * L0 * q - prep[n][2][0], R3 * L0 * (r + q / 2) - prep[n][2][1]) for n, (q, r) in folhas.items()}
    x0 = min(p[0] for p in pos.values()) - 2 * L0
    y0 = min(p[1] for p in pos.values()) - 2 * L0
    W = int(max(pos[n][0] + prep[n][0].shape[1] for n in folhas) + 2 * L0 - x0)
    H = int(max(pos[n][1] + prep[n][0].shape[0] for n in folhas) + 2 * L0 - y0)
    tela = np.full((H, W), 255, np.uint8)
    dono = np.full((H, W), -1, np.int16)
    for k, n in enumerate(folhas):
        cinza, valido, _ = prep[n]
        mover = np.float32([[1, 0, pos[n][0] - x0], [0, 1, pos[n][1] - y0]])
        c = cv2.warpAffine(cinza, mover, (W, H), flags=cv2.INTER_LINEAR, borderValue=255)
        v = cv2.warpAffine(valido, mover, (W, H), flags=cv2.INTER_NEAREST, borderValue=0)
        c[v == 0] = 255
        tela = np.minimum(tela, c)       # o que uma folha tem em branco, a outra completa
        dono[(v > 0) & (dono < 0)] = k
    return tela, dono, (-x0, -y0)


VIZINHOS = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]  # lado i liga o canto i ao i+1


def ler_hexagonos(tela, dono, origem, L0):
    """Os hexágonos inteiros cobertos pelas folhas, e quais deles têm terra (tinta dentro)."""
    H, W = tela.shape
    tinta = (tela < 140).astype(np.uint8)
    coberto = (dono >= 0).astype(np.uint8)
    ox, oy = origem
    todos, terra = set(), set()
    for q in range(int(-ox / (1.5 * L0)) - 2, int((W - ox) / (1.5 * L0)) + 2):
        for r in range(int(-oy / (R3 * L0) - q / 2) - 2, int((H - oy) / (R3 * L0) - q / 2) + 2):
            cx, cy = ox + 1.5 * L0 * q, oy + R3 * L0 * (r + q / 2)
            c, m, cheio = recorte_local(coberto, hexagono(cx, cy, L0))
            if c is None or cheio == 0 or c[m > 0].sum() < 0.97 * cheio:
                continue
            todos.add((q, r))
            t, mi, _ = recorte_local(tinta, hexagono(cx, cy, L0 * 0.8))
            if t[mi > 0].mean() > 0.02:
                terra.add((q, r))
    return todos, terra


def hexagonos_do_recorte(tela, dono, origem, L0):
    """Todo hexágono coberto entra, mar também; buracos e reentrâncias são preenchidos."""
    return sem_reentrancias(sem_buracos(fechar(ler_hexagonos(tela, dono, origem, L0)[0], 3)))


def fechar(grupo, n):
    """Fecha as baías estreitas de fora (até 2n hexágonos de largura) com mar: cresce n e encolhe n."""
    def crescer(g):
        return g | {(q + dq, r + dr) for q, r in g for dq, dr in VIZINHOS}
    def encolher(g):
        return {h for h in g if all((h[0] + dq, h[1] + dr) in g for dq, dr in VIZINHOS)}
    g = set(grupo)
    for _ in range(n):
        g = crescer(g)
    for _ in range(n):
        g = encolher(g)
    return g | set(grupo)


def sem_reentrancias(grupo):
    """Preenche os dentes da borda: hexágono de fora com 4 ou mais vizinhos dentro entra."""
    grupo = set(grupo)
    while True:
        novos = {(q + dq, r + dr) for q, r in grupo for dq, dr in VIZINHOS} - grupo
        novos = {h for h in novos if sum((h[0] + dq, h[1] + dr) in grupo for dq, dr in VIZINHOS) >= 4}
        if not novos:
            return grupo
        grupo |= novos


def sem_buracos(grupo):
    """O grupo com os buracos (lagos e baías fechadas) preenchidos."""
    qs = [q for q, _ in grupo]
    rs = [r for _, r in grupo]
    caixa = {(q, r) for q in range(min(qs) - 1, max(qs) + 2) for r in range(min(rs) - 1, max(rs) + 2)}
    fora, pilha = set(), [(min(qs) - 1, min(rs) - 1)]
    while pilha:
        h = pilha.pop()
        if h in fora or h in grupo or h not in caixa:
            continue
        fora.add(h)
        pilha.extend((h[0] + dq, h[1] + dr) for dq, dr in VIZINHOS)
    return caixa - fora


def centro(h, origem, L):
    return origem[0] + 1.5 * L * h[0], origem[1] + R3 * L * (h[1] + h[0] / 2)


def contorno(d, grupo, origem, L, cor, largura):
    for h in grupo:
        c = hexagono(*centro(h, origem, L), L)
        for i, (dq, dr) in enumerate(VIZINHOS):
            if (h[0] + dq, h[1] + dr) not in grupo:
                d.line([tuple(c[i]), tuple(c[(i + 1) % 6])], fill=cor, width=largura)


def fonte(estilo, tamanho):
    return ImageFont.truetype(FONTES[estilo][0], round(tamanho))


def escrever(d, xy, texto, f, cor, contorno_branco, ancora='mm', espaco=0):
    """Texto com contorno branco; espaco separa as letras, como nos nomes de região do mapa.py.
    Devolve a caixa que o texto ocupa."""
    if not espaco:
        d.text(xy, texto, font=f, fill=cor, anchor=ancora, stroke_width=contorno_branco, stroke_fill='white')
        return d.textbbox(xy, texto, font=f, anchor=ancora, stroke_width=contorno_branco)
    larg = sum(d.textlength(c, font=f) for c in texto) + espaco * (len(texto) - 1)
    x = xy[0] - larg / 2 if ancora[0] == 'm' else xy[0]
    caixas = []
    for camada in ('contorno', 'letra'):
        xi = x
        for c in texto:
            if camada == 'contorno':
                d.text((xi, xy[1]), c, font=f, fill='white', anchor='l' + ancora[1],
                       stroke_width=contorno_branco, stroke_fill='white')
                caixas.append(d.textbbox((xi, xy[1]), c, font=f, anchor='l' + ancora[1],
                                         stroke_width=contorno_branco))
            else:
                d.text((xi, xy[1]), c, font=f, fill=cor, anchor='l' + ancora[1])
            xi += d.textlength(c, font=f) + espaco
    return (min(b[0] for b in caixas), min(b[1] for b in caixas), max(b[2] for b in caixas), max(b[3] for b in caixas))


def em_tinta(folhas, L, drayone_folha=None, borda=True):
    """Monta as folhas e pinta o recorte: tinta, grade cinza, borda, e Drayone em vermelho se estiver ali."""
    tela, dono, origem = montar(folhas, L)
    grupo = hexagonos_do_recorte(tela, dono, origem, L)
    k = L / 40     # espessuras pensadas para lado 40
    grade = Image.new('L', (tela.shape[1], tela.shape[0]), 255)
    dg = ImageDraw.Draw(grade)
    dentro = Image.new('L', grade.size, 0)
    dd = ImageDraw.Draw(dentro)
    for h in grupo:
        v = [tuple(p) for p in hexagono(*centro(h, origem, L), L)]
        dg.polygon(v, outline=190, width=max(1, round(1.3 * k)))
        dd.polygon(v, fill=255)
    base = np.minimum(tela, np.asarray(grade))      # grade cinza por baixo da tinta
    base[np.asarray(dentro) == 0] = 255
    im = Image.fromarray(base).convert('RGBA')
    nomes = list(folhas)
    de_quem = {}   # hexágono -> folha que o desenhou
    for h in grupo:
        x, y = centro(h, origem, L)
        i = dono[int(y), int(x)]
        de_quem[h] = nomes[i] if i >= 0 else None
    drayone = set()
    if drayone_folha in folhas:
        drayone = sem_buracos({h for h, n in de_quem.items() if n == drayone_folha}) & grupo
        camada = Image.new('RGBA', im.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(camada)
        for h in drayone:
            dc.polygon([tuple(p) for p in hexagono(*centro(h, origem, L), L)], fill=SANGUE + (38,))
        im.alpha_composite(camada)
    d = ImageDraw.Draw(im)
    if drayone:
        contorno(d, drayone, origem, L, SANGUE, round(5 * k))
    if borda:
        contorno(d, grupo, origem, L, TINTA, round(4 * k))
    return dict(im=im, d=d, grupo=grupo, origem=origem, drayone=drayone, de_quem=de_quem, k=k, L=L, tela=tela,
                dentro=(np.asarray(dentro) > 0).astype(np.uint8))


def meio(hexs, r):
    xs = [centro(h, r['origem'], r['L'])[0] for h in hexs]
    ys = [centro(h, r['origem'], r['L'])[1] for h in hexs]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


def nome_drayone(r):
    if r['drayone']:
        k = r['k']
        return [escrever(r['d'], meio(r['drayone'], r), DRAYONE[2], fonte('regiao', 46 * k), SANGUE, round(9 * k),
                         espaco=round(7 * k))]
    return []


def salvar(r, nome, epiteto, arquivo, L_saida, tamanho=42):
    """Corta no recorte, põe o nome no alto e reduz para lado L_saida."""
    k, L, origem = r['k'], r['L'], r['origem']
    xs = [p[0] for h in r['grupo'] for p in hexagono(*centro(h, origem, L), L)]
    ys = [p[1] for h in r['grupo'] for p in hexagono(*centro(h, origem, L), L)]
    m = 8 * k
    t = tamanho / 42
    titulo = (112 if epiteto else 70) * k * t
    im = r['im'].crop((int(min(xs) - m), int(min(ys) - m), int(max(xs) + m), int(max(ys) + m))).convert('RGB')
    final = Image.new('RGB', (im.width, im.height + int(titulo)), 'white')
    final.paste(im, (0, int(titulo)))
    df = ImageDraw.Draw(final)
    escrever(df, (m, 38 * k * t), nome.upper(), fonte('regiao', tamanho * k), TINTA, 0, 'lm', espaco=round(6 * k * t))
    if epiteto:
        escrever(df, (m + 2 * k, 82 * k * t), epiteto, fonte('regiao', 28 * k * t), TINTA, 0, 'lm',
                 espaco=round(2 * k * t))
    final = final.resize((round(final.width * L_saida / L), round(final.height * L_saida / L)), Image.LANCZOS)
    SAIDA.mkdir(exist_ok=True)
    final.save(SAIDA / f'{arquivo}.webp', quality=86, method=6)
    print(arquivo, final.size, f'{len(r["grupo"])} hexágonos')


def desenhar(arquivo, jogadores=False):
    """Um continente em tinta, cortado nos hexágonos, com os lugares de Drayone se ela estiver nele.
    Com jogadores, só os lugares de CONHECIDOS, e o mapa sai como <arquivo>-jogadores."""
    (nome, epiteto), folhas = CONTINENTES[arquivo]
    marcas = {h: t for h, t in MARCAS.items() if not jogadores or t in CONHECIDOS}
    r = em_tinta(folhas, L_TRABALHO, DRAYONE[1])
    if r['drayone']:  # os lugares de Drayone, como nos mapas das regiões
        k, d = r['k'], r['d']
        fq, fr = folhas[DRAYONE[1]]
        f = fonte('lugar', 27 * k)
        ocupado, nomes = [], []   # primeiro os pontos e os nomes grandes; depois cada nome no melhor lado
        for (q, rr), texto in marcas.items():
            x, y = centro((q + DE_MAPA_PARA_FOLHA[0] + fq, rr + DE_MAPA_PARA_FOLHA[1] + fr), r['origem'], r['L'])
            raio = 8 * k
            d.ellipse([x - raio, y - raio, x + raio, y + raio], fill='white', outline=TINTA, width=round(3 * k))
            ocupado.append((x - raio, y - raio, x + raio, y + raio))
            nomes.append((texto, f, x, y, raio))
        territorios(r, folhas, r['drayone'])
        ocupado += nome_drayone(r)
        ocupado += nomes_regioes(r, folhas, nomes)
        tinta = (np.asarray(r['im'].convert('L')) < 140).astype(np.uint8)
        for texto, f, x, y, raio in nomes:
            ancora, xy, _ = lugar_do_nome(d, texto, f, x, y, raio + 4 * k, tinta, ocupado, r['dentro'], round(6 * k))
            escrever(d, xy, texto, f, TINTA, round(6 * k), ancora)
        if not jogadores:
            salvar_drayone(r)
    salvar(r, nome, epiteto, f'{arquivo}-jogadores' if jogadores else arquivo, L_FINAL)


def salvar_drayone(r):
    """Drayone com os lugares, recortada do mapa do continente, para a página da região."""
    L, origem = r['L'], r['origem']
    pontos = [p for h in r['drayone'] for p in hexagono(*centro(h, origem, L), L)]
    m = 1.6 * L
    caixa = (int(min(p[0] for p in pontos) - m), int(min(p[1] for p in pontos) - m),
             int(max(p[0] for p in pontos) + m), int(max(p[1] for p in pontos) + m))
    im = r['im'].crop(caixa).convert('RGB')
    im = im.resize((round(im.width * L_DRAYONE / L), round(im.height * L_DRAYONE / L)), Image.LANCZOS)
    SAIDA.mkdir(exist_ok=True)
    im.save(SAIDA / 'drayone.webp', quality=86, method=6)
    print('drayone', im.size)


def ponto_regiao(r, folha):
    """Onde vai o nome da região (e de onde o território dela cresce)."""
    _, (dq, dr), _ = REGIOES[folha]
    x, y = meio([h for h, n in r['de_quem'].items() if n == folha], r)
    return x + dq * 1.5 * r['L'], y + (dr + dq / 2) * R3 * r['L']


def terra_de(r):
    """Os hexágonos com terra: o desenho fechado (as marcas de capim e árvore viram mancha) cobre
    mais da metade do hexágono. Mar e lago ficam em branco, mesmo com a costa passando perto."""
    if 'terra' not in r:
        L = r['L']
        tinta = (r['tela'] < 140).astype(np.uint8) * 255
        s = 0.25
        peq = (cv2.resize(tinta, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) > 20).astype(np.uint8)
        raio = max(1, int(L * 0.32 * s))
        fechado = cv2.morphologyEx(peq, cv2.MORPH_CLOSE,
                                   cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * raio + 1, 2 * raio + 1)))
        fechado = cv2.resize(fechado, (tinta.shape[1], tinta.shape[0]), interpolation=cv2.INTER_NEAREST)
        r['fechado'] = fechado
        r['terra'], r['cobertura'] = set(), {}
        for h in r['grupo']:
            t, m, _ = recorte_local(fechado, hexagono(*centro(h, r['origem'], L), L * 0.85))
            r['cobertura'][h] = v = float(t[m > 0].mean()) if t is not None and m.any() else 0.0
            if v > 0.6:
                r['terra'].add(h)
    return r['terra']


def vizinhos(h):
    return [(h[0] + dq, h[1] + dr) for dq, dr in VIZINHOS]


def tracejado(d, p0, p1, L, k, cor, largura):
    traco, vao = 11 * k, 8 * k
    (x0, y0), (x1, y1) = p0, p1
    a = 0
    while a < 1:
        b = min(1, a + traco / L)
        d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)],
               fill=cor, width=largura)
        a += (traco + vao) / L


def territorios(r, folhas, drayone=None, pintar_drayone=False, so_terra=False, reusar=False):
    """Pinta as regiões do Império: cada uma cresce a partir do nome, hexágono por hexágono, e o
    caminho custa mais em montanha e floresta fechada (muita tinta) e no mar; um relevo fixo deixa
    as fronteiras tortas. Só a terra e os lagos ganham cor; entre duas regiões vai uma fronteira
    tracejada. Drayone já vem pronta (a folha A) e não entra na disputa; com pintar_drayone ela
    ganha a cor dela como as outras (no mapa do mundo, sem o destaque)."""
    L, origem, grupo, k = r['L'], r['origem'], r['grupo'], r['k']
    drayone = drayone or set()
    imperio = {h for h in grupo if r['de_quem'].get(h) in CONTINENTES['aldmere'][1]}
    for _ in range(4):   # hexágono em branco (sem folha que o desenhou) cercado pelo Império é do Império
        imperio |= {h for h in grupo if r['de_quem'].get(h) is None and h not in imperio
                    and sum(v in imperio for v in vizinhos(h)) >= 3}
    terra = terra_de(r)
    tinta = (r['tela'] < 140).astype(np.uint8)
    dens = {}
    for h in imperio:
        t, m, _ = recorte_local(tinta, hexagono(*centro(h, origem, L), L * 0.8))
        dens[h] = float(t[m > 0].mean()) if t is not None and m.any() else 0.0

    def hex_de(x, y):
        q = round((x - origem[0]) / (1.5 * L))
        candidatos = [(q + a, round((y - origem[1]) / (R3 * L) - (q + a) / 2) + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        return min(candidatos, key=lambda h: math.dist(centro(h, origem, L), (x, y)))

    sementes = {}
    for folha in REGIOES:
        if folha not in folhas:
            continue
        h = hex_de(*ponto_regiao(r, folha))
        visto, fila = {h}, [h]
        while h not in terra or h in drayone:   # o nome caiu no mar: a terra mais perto
            h = fila.pop(0)
            for v in vizinhos(h):
                if v in imperio and v not in visto:
                    visto.add(v)
                    fila.append(v)
        sementes[folha] = [h]
    if CAPITAL[0] in folhas and 'aut-f' in sementes:   # a capital é da Coroa, onde quer que caia
        f, (cq, cr), _ = CAPITAL
        sementes['aut-f'].append((cq + folhas[f][0], cr + folhas[f][1]))

    # cada região cresce a partir das sementes medindo num espaço entortado (um relevo de ondas
    # largas desloca cada ponto até uns seis hexágonos), e atravessar o mar custa caro: as fronteiras
    # saem curvas e uma região não pula para a ilha da outra
    # medido na grade do continente (no mapa do mundo a grade anda), para as fronteiras saírem
    # iguais nos dois mapas
    base = CONTINENTES['aldmere'][1]['aut-a']
    dq0, dr0 = folhas['aut-a'][0] - base[0], folhas['aut-a'][1] - base[1]

    def torto(h):
        q, rr = h[0] - dq0, h[1] - dr0
        x, y = 1.5 * q, R3 * (rr + q / 2)
        A = 6.0
        return (x + A * (math.sin(y * 0.10 + 1.3) + 0.5 * math.sin(x * 0.23 + y * 0.07 + 2.1)),
                y + A * (math.sin(x * 0.11 + 0.4) + 0.5 * math.cos(y * 0.21 - x * 0.06 + 1.1)))
    tt = {h: torto(h) for h in imperio}
    dono, heap = {}, [(0.0, f, h) for f, hs in sementes.items() for h in hs]
    if reusar and _DONO_ALDMERE:   # no mapa do mundo, as mesmas regiões do mapa de Aldmere
        dono = {(q + dq0, rr + dr0): f for (q, rr), f in _DONO_ALDMERE.items()}
        dono = {h: f for h, f in dono.items() if h in imperio and h not in drayone}
        heap = []
    while heap:
        dist, f, h = heapq.heappop(heap)
        if h in dono:
            continue
        dono[h] = f
        for v in vizinhos(h):
            if v in imperio and v not in dono and v not in drayone:
                passo = (math.dist(tt[h], tt[v]) if v in terra
                         else 3 * math.dist(centro(h, origem, L), centro(v, origem, L)) / L)
                heapq.heappush(heap, (dist + passo * ALCANCE.get(f, 1), f, v))
    if not reusar:
        _DONO_ALDMERE.update(dono)
    # ilha que a grade não liga a nada: fica com a região do hexágono mais perto
    soltos = [h for h in imperio if h not in dono and h not in drayone]
    if soltos:
        ja = [(centro(h, origem, L), f) for h, f in dono.items()]
        for h in soltos:
            c = centro(h, origem, L)
            dono[h] = min(ja, key=lambda e: math.dist(e[0], c))[1]
    # o mar aberto fica sem cor; lago (mar sem saída) é da região em volta
    mar = grupo - terra
    aberto = {h for h in mar if any(v not in grupo for v in vizinhos(h))}
    pilha = list(aberto)
    while pilha:
        for v in vizinhos(pilha.pop()):
            if v in mar and v not in aberto:
                aberto.add(v)
                pilha.append(v)
    # ganha cor (e fronteira) o que tem terra: a terra cheia, o lago no meio dela e a ilha pequena
    pintado = {h: f for h, f in dono.items() if h not in aberto or r['cobertura'].get(h, 0) > 0.15}
    for _ in range(4):   # sem pedacinho de uma região perdido dentro da outra
        for h, f in list(pintado.items()):
            outros = [pintado.get(v) for v in vizinhos(h)]
            for g in set(outros) - {None, f}:
                if outros.count(g) >= 4:
                    pintado[h] = g
    if pintar_drayone:
        pintado.update({h: DRAYONE[1] for h in drayone if h not in aberto})
    r['territorios'] = pintado
    cores = {f: REGIOES[f][2] for f in REGIOES}
    cores[DRAYONE[1]] = COR_DRAYONE_MUNDO

    # a cor segue a costa desenhada, não o hexágono: a mancha de cada região é cortada pela terra
    # (o desenho fechado, mais os hexágonos de terra inteira e, fora do mapa do mundo, os lagos)
    camada = Image.new('RGBA', r['im'].size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(camada)
    chao = Image.fromarray((r['fechado'] > 0).astype(np.uint8) * 255)
    dch = ImageDraw.Draw(chao)
    for h, f in pintado.items():
        poli = [tuple(p) for p in hexagono(*centro(h, origem, L), L)]
        dc.polygon(poli, fill=cores[f] + (255,))
        if h in terra or (not so_terra and h not in aberto):
            dch.polygon(poli, fill=255)
    alfa = ImageChops.multiply(camada.getchannel('A'), chao.point(lambda v: 66 if v else 0))
    camada.putalpha(alfa)
    r['im'].alpha_composite(camada)
    d = r['d'] = ImageDraw.Draw(r['im'])
    for h, f in pintado.items():   # fronteira tracejada entre duas regiões (cada lado desenhado uma vez)
        c = hexagono(*centro(h, origem, L), L)
        for i, v in enumerate(vizinhos(h)):
            g = pintado.get(v)
            if g is None or g == f or v < h:
                continue
            tracejado(d, c[i], c[(i + 1) % 6], L, k, TINTA, round(4 * k))
    return pintado


def nomes_regioes(r, folhas, nomes):
    """Os nomes das outras regiões do Império, em tinta, e o ponto da capital (o nome dela vai para nomes).
    Devolve as caixas ocupadas."""
    k, d = r['k'], r['d']
    ocupado = []
    for folha, (texto, _, cor) in REGIOES.items():
        if folha not in folhas:
            continue
        escuro = tuple(round(c * 0.72) for c in cor)
        ocupado.append(escrever(d, ponto_regiao(r, folha), texto, fonte('regiao', 34 * k), escuro, round(8 * k),
                                espaco=round(5 * k)))
    folha, (q, rr), texto = CAPITAL
    if folha in folhas:
        fq, fr = folhas[folha]
        x, y = centro((q + fq, rr + fr), r['origem'], r['L'])
        raio = 10 * k
        d.ellipse([x - raio, y - raio, x + raio, y + raio], fill=TINTA, outline='white', width=round(3 * k))
        ocupado.append((x - raio, y - raio, x + raio, y + raio))
        nomes.append((texto, fonte('lugar', 30 * k), x, y, raio))
    return ocupado


def rosa_dos_ventos(d, x, y, R, k):
    """Uma rosa dos ventos simples, em tinta: anel, oito pontas e o N."""
    d.ellipse([x - R, y - R, x + R, y + R], outline=TINTA, width=round(3 * k))
    d.ellipse([x - R * 0.82, y - R * 0.82, x + R * 0.82, y + R * 0.82], outline=TINTA, width=round(1.5 * k))
    for i in range(8):
        a = math.radians(i * 45 - 90)
        comp = R * (1.15 if i % 2 == 0 else 0.7)
        larg = R * (0.16 if i % 2 == 0 else 0.11)
        ponta = (x + comp * math.cos(a), y + comp * math.sin(a))
        e = (x + larg * math.cos(a - math.pi / 2), y + larg * math.sin(a - math.pi / 2))
        dd = (x + larg * math.cos(a + math.pi / 2), y + larg * math.sin(a + math.pi / 2))
        d.polygon([ponta, e, (x, y)], fill=TINTA)
        d.polygon([ponta, dd, (x, y)], fill='white', outline=TINTA)
    escrever(d, (x, y - R * 1.15 - 6 * k), 'N', fonte('regiao', 34 * k), TINTA, round(5 * k), 'mb')


def erodir_costa(r):
    """Onde uma folha acaba em terra, a terra não termina em linha reta: um relevo fixo come de zero a
    quatro hexágonos a partir da borda, e o que sobrar solto vira ilha. Devolve o que virou mar."""
    grupo, terra = r['grupo'], terra_de(r)
    dist, fila = {}, []
    for h in grupo:
        if any(v not in grupo for v in vizinhos(h)):
            dist[h] = 1
            fila.append(h)
    i = 0
    while i < len(fila):
        h = fila[i]
        i += 1
        for v in vizinhos(h):
            if v in grupo and v not in dist:
                dist[v] = dist[h] + 1
                fila.append(v)

    def limite(h):
        q, rr = h
        v = (1.7 + 1.5 * math.sin(q * 0.37 + rr * 0.11 + 0.6) + 0.9 * math.sin(rr * 0.29 - q * 0.17 + 2.2)
             + 0.6 * math.cos((q + rr) * 0.71 + 1.3))
        return max(0.0, v)
    drayone_f = DRAYONE[1]
    cortado = {h for h in grupo if dist.get(h, 99) <= limite(h) and r['de_quem'].get(h) != drayone_f}
    return cortado


def agua_multiplicada(im, hexes, origem, L, cor):
    """Pinta a água multiplicando: o papel vira azul e a tinta (ondas, costa) continua aparecendo."""
    mascara = Image.new('L', im.size, 0)
    dm = ImageDraw.Draw(mascara)
    for h in hexes:
        dm.polygon([tuple(p) for p in hexagono(*centro(h, origem, L), L)], fill=255)
    azul = Image.new('RGB', im.size, cor)
    rgb = im.convert('RGB')
    mult = ImageChops.multiply(rgb, azul)
    rgb.paste(mult, (0, 0), mascara)
    return rgb.convert('RGBA')


def desenhar_mundo():
    """Aethelgard inteira como um mapa-múndi de hexágonos: os três continentes na mesma grade, no meio
    de um oceano que enche o retângulo todo, com as costas cortadas contornadas, as regiões do Império
    pintadas (Drayone em vermelho, com o nome), o nome do Império atravessando todas elas, moldura,
    título e rosa dos ventos."""
    folhas = {}
    for arq, (dq, dr) in MUNDO.items():   # Aldmere primeiro: nas emendas, ganha a folha dele
        for n, (q, r) in CONTINENTES[arq][1].items():
            folhas[n] = (q + dq, r + dr)
    r = em_tinta(folhas, L_TRABALHO_MUNDO, None, borda=False)
    L, k = r['L'], r['k']
    terra_de(r)
    cortado = erodir_costa(r)
    r['grupo'] = grupo = r['grupo'] - cortado
    r['terra'] = terra = r['terra'] - cortado
    drayone = sem_buracos({h for h, n in r['de_quem'].items() if n == DRAYONE[1]}) & grupo
    territorios(r, folhas, drayone, pintar_drayone=True, reusar=True)
    rotulos = [(arq, meio([h for h, n in r['de_quem'].items() if n in perto_de], r))
               for arq, perto_de in ROTULOS.items() if arq != 'aldmere']
    nomes = [(f, ponto_regiao(r, f)) for f in REGIOES if f in folhas]
    ponto_drayone = meio(drayone, r)
    # Aldmere é o Império todo: o nome atravessa a terra firme das regiões, entre a fileira de
    # Valdrek e Lorvane e a da Coroa e de Drayone, e não fica em cima de uma região só
    firme = [h for h, f in r['territorios'].items() if f in ('aut-e', 'aut-f', 'aut-g', 'aut-c', 'aut-a', 'aut-h')]
    xs_f = [centro(h, r['origem'], L)[0] for h in firme]
    y_imperio = (ponto_regiao(r, 'aut-c')[1] + ponto_regiao(r, 'aut-f')[1]) / 2
    imperio = ((min(xs_f) + max(xs_f)) / 2, y_imperio, max(xs_f) - min(xs_f))

    # a tela cresce até um retângulo com margem de mar em volta
    xs = [centro(h, r['origem'], L)[0] for h in grupo]
    ys = [centro(h, r['origem'], L)[1] for h in grupo]
    m = 3.2 * L
    x0, y0 = int(min(xs) - m), int(min(ys) - m)
    W, H = int(max(xs) + m) - x0, int(max(ys) + m) - y0
    im = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    im.paste(r['im'], (-x0, -y0))
    origem = (r['origem'][0] - x0, r['origem'][1] - y0)
    mover = lambda p: (p[0] - x0, p[1] - y0)

    # o oceano: todo hexágono do retângulo sem terra
    mar = grupo - terra
    aberto = {h for h in mar if any(v not in grupo for v in vizinhos(h))}
    pilha = list(aberto)
    while pilha:
        for v in vizinhos(pilha.pop()):
            if v in mar and v not in aberto:
                aberto.add(v)
                pilha.append(v)
    agua = set()
    qmin, qmax = int(-origem[0] / (1.5 * L)) - 2, int((W - origem[0]) / (1.5 * L)) + 2
    for q in range(qmin, qmax):
        for rr in range(int(-origem[1] / (R3 * L) - q / 2) - 2, int((H - origem[1]) / (R3 * L) - q / 2) + 2):
            if (q, rr) not in grupo or (q, rr) in aberto:
                agua.add((q, rr))
    d = ImageDraw.Draw(im)
    for h in agua | cortado:   # fora das folhas (e onde a costa foi comida), papel limpo antes do azul
        if h not in grupo:
            d.polygon([tuple(p) for p in hexagono(*centro(h, origem, L), L)], fill='white')
    im = agua_multiplicada(im, agua, origem, L, MAR)   # lago e campo em branco ficam no papel, como na folha
    d = ImageDraw.Draw(im)
    for h in agua:
        d.polygon([tuple(p) for p in hexagono(*centro(h, origem, L), L)], outline=MAR_GRADE, width=max(1, round(1.3 * k)))
    seco = grupo - aberto
    for h in seco:   # a costa onde a folha acabava: uma faixa de água rasa e a linha da terra
        c = hexagono(*centro(h, origem, L), L)
        for i, v in enumerate(vizinhos(h)):
            if v not in grupo:
                d.line([tuple(c[i]), tuple(c[(i + 1) % 6])], fill=MAR_GRADE, width=round(16 * k))
    for h in seco:
        c = hexagono(*centro(h, origem, L), L)
        for i, v in enumerate(vizinhos(h)):
            if v not in grupo:
                d.line([tuple(c[i]), tuple(c[(i + 1) % 6])], fill=TINTA, width=round(3.5 * k))

    # nomes: as regiões do Império, pequenas e na cor delas; os continentes, grandes
    for f, p in nomes:
        escuro = tuple(round(c * 0.7) for c in REGIOES[f][2])
        escrever(d, mover(p), REGIOES[f][0], fonte('regiao', 30 * k), escuro, round(7 * k), espaco=round(4 * k))
    x, y = mover(ponto_drayone)
    escrever(d, (x, y), DRAYONE[2], fonte('regiao', 36 * k), (120, 20, 16), round(8 * k), espaco=round(5 * k))
    # Aldmere: letras grandes e espaçadas de um lado ao outro da terra firme, como nos atlas
    x, y, larg = imperio
    x, y = mover((x, y))
    nome, epiteto = CONTINENTES['aldmere'][0]
    f = fonte('regiao', 96 * k)
    letras = sum(d.textlength(c, font=f) for c in nome.upper())
    espaco = max(12 * k, (0.7 * larg - letras) / (len(nome) - 1))
    escrever(d, (x, y), nome.upper(), f, TINTA, round(16 * k), espaco=round(espaco))
    escrever(d, (x, y + 82 * k), epiteto.upper(), fonte('regiao', 46 * k), TINTA, round(10 * k),
             espaco=round(16 * k))
    for arq, p in rotulos:
        nome, epiteto = CONTINENTES[arq][0]
        x, y = mover(p)
        escrever(d, (x, y), nome.upper(), fonte('regiao', 72 * k), TINTA, round(14 * k), espaco=round(12 * k))
        if epiteto:
            escrever(d, (x, y + 62 * k), epiteto, fonte('regiao', 40 * k), TINTA, round(10 * k), espaco=round(4 * k))

    # moldura, título e rosa dos ventos
    b = round(1.2 * L)
    d.rectangle([0, 0, W, b], fill='white')
    d.rectangle([0, H - b, W, H], fill='white')
    d.rectangle([0, 0, b, H], fill='white')
    d.rectangle([W - b, 0, W, H], fill='white')
    d.rectangle([b, b, W - b, H - b], outline=TINTA, width=round(5 * k))
    d.rectangle([b - 10 * k, b - 10 * k, W - b + 10 * k, H - b + 10 * k], outline=TINTA, width=round(2 * k))
    f = fonte('regiao', 64 * k)
    larg = sum(d.textlength(c, font=f) for c in MUNDO_NOME.upper()) + 14 * k * (len(MUNDO_NOME) - 1)
    caixa = [W / 2 - larg / 2 - 34 * k, b - 46 * k, W / 2 + larg / 2 + 34 * k, b + 46 * k]
    d.rectangle(caixa, fill='white', outline=TINTA, width=round(4 * k))
    escrever(d, (W / 2, b), MUNDO_NOME.upper(), f, TINTA, 0, espaco=round(14 * k))
    cantos = [(b + 4 * L, H - b - 4 * L), (W - b - 4 * L, H - b - 4 * L), (b + 4 * L, b + 4 * L), (W - b - 4 * L, b + 4 * L)]

    def mar_em_volta(p):
        return sum(1 for h in agua if math.dist(centro(h, origem, L), p) < 3.2 * L)
    rosa = max(cantos, key=mar_em_volta)
    rosa_dos_ventos(d, *rosa, 2.2 * L, k)

    final = im.convert('RGB').resize((round(W * L_MUNDO / L), round(H * L_MUNDO / L)), Image.LANCZOS)
    SAIDA.mkdir(exist_ok=True)
    final.save(SAIDA / 'mundo.webp', quality=86, method=6)
    print('mundo', final.size)


def publicar_jogadores():
    """Copia para o site os mapas que os jogadores podem ver: Aethelgard (sem lugares) e Aldmere só com
    os lugares conhecidos. Vão para a wiki da campanha, em Campanhas."""
    PUBLICO.mkdir(parents=True, exist_ok=True)
    for origem, destino in (('mundo', 'mapa-aethelgard'), ('aldmere-jogadores', 'mapa-aldmere')):
        im = Image.open(SAIDA / f'{origem}.webp')
        if im.width > 2000:
            im = im.resize((2000, round(im.height * 2000 / im.width)), Image.LANCZOS)
        im.save(PUBLICO / f'{destino}.webp', quality=80, method=6)
        print('site', destino, im.size)
        # miniatura 4:3 do meio do mapa, para os cartões da wiki
        w, h = im.size
        cw, ch = (w, w * 3 // 4) if h >= w * 3 // 4 else (h * 4 // 3, h)
        mini = im.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)).resize((480, 360), Image.LANCZOS)
        (PUBLICO / 'mini').mkdir(exist_ok=True)
        mini.save(PUBLICO / 'mini' / f'{destino}.webp', quality=78, method=6)


def main():
    baixar()
    for arq in CONTINENTES:
        desenhar(arq)
    desenhar('aldmere', jogadores=True)
    desenhar_mundo()
    publicar_jogadores()


if __name__ == '__main__':
    main()
