"""O mapa do mundo de Aethelgard, para a Área do Mestre.

Junta as folhas de hexágonos de Dyson Logos em três continentes, cada um num
recorte em tinta como os de regioes.py (cortado na borda dos hexágonos, grade
cinza), mais uma vista do mundo com os três. Drayone, a região da campanha
(a folha A de The Autumn Lands), fica marcada de vermelho.

    python campanhas/aethelgard/mundo.py

Baixa as folhas que faltarem para campanhas/aethelgard/dyson/ (fora do git) e
grava campanhas/aethelgard/mundo/*.webp; o area_mestre.py embute as imagens,
cifradas, na página "O Mundo: o Mapa".

Como as folhas se encaixam (medido uma vez, guardado aqui):
- GRADE: lado do hexágono e centro do hexágono (0, 0) de cada folha, em pixels
  da folha com 2400 px de largura;
- CONTINENTES: em que hexágono da grade do continente cai o (0, 0) de cada
  folha. Autumn e Midsummer saíram das montagens do próprio Dyson; Serpent,
  do desenho que continua de uma folha para a outra.
Nome e epíteto de continente: mude em CONTINENTES. Lugar marcado: MARCAS do regioes.py.
"""
import math
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from mapa import FONTES, SANGUE
from regioes import MARCAS

AQUI = Path(__file__).resolve().parent
FOLHAS = AQUI / 'dyson'
SAIDA = AQUI / 'mundo'
R3 = math.sqrt(3)
TINTA = (20, 18, 16)
L_TRABALHO = 64          # lado do hexágono enquanto monta (desenha grande e reduz no fim)
L_FINAL = 34             # lado do hexágono nos mapas dos continentes
L_MUNDO = 11             # lado do hexágono na vista do mundo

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
    'aldmere': (('Aldmere', None), {
        'aut-a': (18, 3), 'aut-b': (36, -6), 'aut-c': (17, -8), 'aut-d': (36, -17), 'aut-e': (-1, 1),
        'aut-f': (0, 12), 'aut-g': (0, 22), 'aut-h': (19, 14), 'aut-i': (37, 4)}),
    'sylmareth': (('Sylmareth', 'As Terras Velhas'), {
        'mid-6': (0, 0), 'mid-2': (10, -5), 'mid-5': (0, 8), 'mid-1': (10, 3), 'mid-4': (0, 16), 'mid-3': (10, 11)}),
    'ophidra': (('Ophidra', 'O Império Afogado'), {
        'ser-4': (0, 0), 'ser-3': (12, -6), 'ser-2': (24, -12), 'ser-1': (37, -18)}),
}
DRAYONE = ('aldmere', 'aut-a', 'DRAYONE')
# Hexágono (q, r) do mapa.py dentro da folha A -> hexágono da folha: (q - 1, r - 1)
DE_MAPA_PARA_FOLHA = (-1, -1)

# Vista do mundo: onde fica o hexágono (0, 0) de cada continente, em hexágonos.
# Sylmareth (Midsummer) fica ao norte de Aldmere (Autumn) e Ophidra (Serpent) ao sul, com mar entre eles.
MUNDO = {'sylmareth': (16, -40), 'aldmere': (0, 0), 'ophidra': (2, 41)}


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
    papel = np.percentile(cinza[valido > 0], 75)   # o JPG da folha F tem papel cinza
    if papel < 250:
        cinza = np.clip(cinza.astype(float) * 255 / papel, 0, 255).astype(np.uint8)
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


def hexagonos_do_continente(tela, dono, origem, L0, folga=3):
    """Os hexágonos inteiros com mapa, até `folga` casas de terra, sem buracos."""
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
    perto, borda = set(terra), set(terra)
    for _ in range(folga):
        borda = {(q + dq, r + dr) for q, r in borda for dq, dr in VIZINHOS} & todos - perto
        perto |= borda
    return sem_buracos(perto)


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
    """Texto com contorno branco; espaco separa as letras, como nos nomes de região do mapa.py."""
    if not espaco:
        d.text(xy, texto, font=f, fill=cor, anchor=ancora, stroke_width=contorno_branco, stroke_fill='white')
        return
    larg = sum(d.textlength(c, font=f) for c in texto) + espaco * (len(texto) - 1)
    x = xy[0] - larg / 2 if ancora[0] == 'm' else xy[0]
    for camada in ('contorno', 'letra'):
        xi = x
        for c in texto:
            if camada == 'contorno':
                d.text((xi, xy[1]), c, font=f, fill='white', anchor='l' + ancora[1],
                       stroke_width=contorno_branco, stroke_fill='white')
            else:
                d.text((xi, xy[1]), c, font=f, fill=cor, anchor='l' + ancora[1])
            xi += d.textlength(c, font=f) + espaco


def desenhar(arquivo):
    """Um continente em tinta, cortado nos hexágonos. Devolve a imagem e o necessário para a vista do mundo."""
    nome, folhas = CONTINENTES[arquivo]
    L = L_TRABALHO
    tela, dono, origem = montar(folhas, L)
    grupo = hexagonos_do_continente(tela, dono, origem, L)
    k = L / 40     # espessuras pensadas para lado 40

    # grade cinza por baixo da tinta, só dentro do recorte
    grade = Image.new('L', (tela.shape[1], tela.shape[0]), 255)
    dg = ImageDraw.Draw(grade)
    for h in grupo:
        dg.polygon([tuple(p) for p in hexagono(*centro(h, origem, L), L)], outline=190, width=max(1, round(1.3 * k)))
    base = np.minimum(tela, np.asarray(grade))
    dentro = Image.new('L', grade.size, 0)
    dd = ImageDraw.Draw(dentro)
    for h in grupo:
        dd.polygon([tuple(p) for p in hexagono(*centro(h, origem, L), L)], fill=255)
    base[np.asarray(dentro) == 0] = 255
    im = Image.fromarray(base).convert('RGBA')

    # Drayone em vermelho
    drayone = set()
    if DRAYONE[0] == arquivo:
        idx = list(folhas).index(DRAYONE[1])
        for h in grupo:
            x, y = centro(h, origem, L)
            if dono[int(y), int(x)] == idx:
                drayone.add(h)
        drayone = sem_buracos(drayone) & grupo
        camada = Image.new('RGBA', im.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(camada)
        for h in drayone:
            dc.polygon([tuple(p) for p in hexagono(*centro(h, origem, L), L)], fill=SANGUE + (38,))
        im.alpha_composite(camada)
    d = ImageDraw.Draw(im)
    if drayone:
        contorno(d, drayone, origem, L, SANGUE, round(5 * k))
    contorno(d, grupo, origem, L, TINTA, round(4 * k))

    if drayone:  # os lugares de Drayone, como nos mapas das regiões
        fq, fr = folhas[DRAYONE[1]]
        f = fonte('lugar', 27 * k)
        for (q, r), texto in MARCAS.items():
            x, y = centro((q + DE_MAPA_PARA_FOLHA[0] + fq, r + DE_MAPA_PARA_FOLHA[1] + fr), origem, L)
            raio = 8 * k
            d.ellipse([x - raio, y - raio, x + raio, y + raio], fill='white', outline=TINTA, width=round(3 * k))
            escrever(d, (x, y + 12 * k), texto, f, TINTA, round(6 * k), 'mt')
        xs = [centro(h, origem, L)[0] for h in drayone]
        ys = [centro(h, origem, L)[1] for h in drayone]
        escrever(d, ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2), DRAYONE[2], fonte('regiao', 46 * k),
                 SANGUE, round(9 * k), espaco=round(7 * k))

    # corta, põe o nome no alto e reduz
    xs = [p[0] for h in grupo for p in hexagono(*centro(h, origem, L), L)]
    ys = [p[1] for h in grupo for p in hexagono(*centro(h, origem, L), L)]
    m = 8 * k
    titulo = (112 if nome[1] else 70) * k
    caixa = (int(min(xs) - m), int(min(ys) - m), int(max(xs) + m), int(max(ys) + m))
    im = im.crop(caixa).convert('RGB')
    final = Image.new('RGB', (im.width, im.height + int(titulo)), 'white')
    final.paste(im, (0, int(titulo)))
    df = ImageDraw.Draw(final)
    escrever(df, (m, 38 * k), nome[0].upper(), fonte('regiao', 42 * k), TINTA, 0, 'lm', espaco=round(6 * k))
    if nome[1]:
        escrever(df, (m + 2 * k, 82 * k), nome[1], fonte('regiao', 28 * k), TINTA, 0, 'lm', espaco=round(2 * k))
    final = final.resize((round(final.width * L_FINAL / L), round(final.height * L_FINAL / L)), Image.LANCZOS)
    SAIDA.mkdir(exist_ok=True)
    final.save(SAIDA / f'{arquivo}.webp', quality=86, method=6)
    print(arquivo, final.size, f'{len(grupo)} hexágonos')
    # para a vista do mundo: o recorte sem nomes, a máscara e onde fica o hexágono (0, 0)
    sem_nomes = Image.fromarray(base).convert('RGB')
    return dict(img=sem_nomes, dentro=dentro, origem=origem, grupo=grupo, drayone=drayone, nome=nome)


def vista_do_mundo(partes):
    """Os três continentes juntos, pequenos, com o nome de cada um e Drayone marcada."""
    e = L_MUNDO / L_TRABALHO
    pos = {}
    for arq, p in partes.items():
        dq, dr = MUNDO[arq]
        # canto da imagem do continente na grade do mundo
        x, y = 1.5 * L_MUNDO * dq - p['origem'][0] * e, R3 * L_MUNDO * (dr + dq / 2) - p['origem'][1] * e
        pos[arq] = (x, y)
    x0 = min(pos[a][0] for a in partes) - 40
    y0 = min(pos[a][1] for a in partes) - 120
    x1 = max(pos[a][0] + partes[a]['img'].width * e for a in partes) + 40
    y1 = max(pos[a][1] + partes[a]['img'].height * e for a in partes) + 40
    ES = 3   # desenha no triplo e reduz
    W, H = int((x1 - x0) * ES), int((y1 - y0) * ES)
    mundo = Image.new('RGBA', (W, H), 'white')
    for arq, p in partes.items():
        tam = (round(p['img'].width * e * ES), round(p['img'].height * e * ES))
        canto = (round((pos[arq][0] - x0) * ES), round((pos[arq][1] - y0) * ES))
        mundo.paste(p['img'].resize(tam, Image.LANCZOS), canto, p['dentro'].resize(tam, Image.LANCZOS))
    d = ImageDraw.Draw(mundo)
    Lm = L_MUNDO * ES

    def c(arq, h):
        dq, dr = MUNDO[arq]
        q, r = h[0] + dq, h[1] + dr
        return (1.5 * Lm * q - x0 * ES, R3 * Lm * (r + q / 2) - y0 * ES)

    camada = Image.new('RGBA', mundo.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(camada)
    for arq, p in partes.items():
        for h in p['drayone']:
            dc.polygon([tuple(v) for v in hexagono(*c(arq, h), Lm)], fill=SANGUE + (70,))
    mundo.alpha_composite(camada)
    d = ImageDraw.Draw(mundo)
    for arq, p in partes.items():
        for grupo, cor, larg in ((p['drayone'], SANGUE, 5), (p['grupo'], TINTA, 5)):
            for h in grupo:
                v = hexagono(*c(arq, h), Lm)
                for i, (dq, dr) in enumerate(VIZINHOS):
                    if (h[0] + dq, h[1] + dr) not in grupo:
                        d.line([tuple(v[i]), tuple(v[(i + 1) % 6])], fill=cor, width=larg)
    for arq, p in partes.items():
        xs = [c(arq, h)[0] for h in p['grupo']]
        ys = [c(arq, h)[1] for h in p['grupo']]
        nome, epiteto = p['nome']
        meio = (min(xs) + max(xs)) / 2
        escrever(d, (meio, min(ys) - (4.4 if epiteto else 2.2) * Lm), nome.upper(), fonte('regiao', 84),
                 TINTA, 16, espaco=14)
        if epiteto:
            escrever(d, (meio, min(ys) - 1.9 * Lm), epiteto, fonte('regiao', 54), TINTA, 12, espaco=4)
        if p['drayone']:
            xs = [c(arq, h)[0] for h in p['drayone']]
            ys = [c(arq, h)[1] for h in p['drayone']]
            escrever(d, ((min(xs) + max(xs)) / 2, max(ys) + 2.2 * Lm), 'DRAYONE', fonte('regiao', 60), SANGUE, 12,
                     espaco=8)
    mundo = mundo.convert('RGB').resize((W // ES, H // ES), Image.LANCZOS)
    mundo.save(SAIDA / 'mundo.webp', quality=88, method=6)
    print('mundo', mundo.size)


def main():
    baixar()
    partes = {arq: desenhar(arq) for arq in CONTINENTES}
    vista_do_mundo(partes)


if __name__ == '__main__':
    main()
