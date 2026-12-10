"""Desenha o mapa da Treva (o subterrâneo de Drayone) no estilo dos mapas de Dyson Logos.

Mesma grade de hexágonos do mapa da região (mapa.py), com o lago e a costa da
superfície em tracejado por cima, para saber o que fica embaixo de quê.

    python campanhas/aethelgard/treva.py

Grava campanhas/aethelgard/mapa-treva.png. Os lugares estão em LUGARES e as
ligações em TUNEIS, em pixels do mapa da região (1500 x 1029).
"""
import math
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import mapa
from regioes import LUGARES as REGIOES

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI / 'mapa-treva.png'
PINTADO = mapa.PASTA / 'mapa-drayone-pintado.webp'  # recortado em (47, 20) do mapa da região
E = 2                    # desenha no dobro do tamanho e reduz no fim
W, H = 1500 * E, 1029 * E
TINTA = (24, 22, 20)
GRADE = (168, 52, 44)
SUPERFICIE = (78, 112, 156)  # azul apagado: o que está lá em cima
SEMENTE = 7

# Cavernas: (x, y, raio x, raio y, lóbulos). Lóbulos dão o contorno irregular.
CAVERNAS = {
    'mar': (560, 500, 300, 150, 14),
    'mina': (930, 235, 45, 30, 4),
    'gnomos': (1030, 100, 70, 45, 5),
    'cidadela': (640, 205, 34, 46, 3),
    'mofos': (135, 205, 95, 70, 7),
    'forja': (240, 560, 70, 50, 5),
    'peixes': (905, 520, 55, 45, 4),
    'teia': (720, 770, 95, 70, 7),
    'piramide': (190, 830, 70, 55, 5),
    'devoradores': (95, 620, 50, 42, 4),
    'ecos': (360, 700, 55, 40, 4),
    'portal': (1225, 380, 30, 30, 3),
    'trogloditas': (1065, 500, 48, 36, 4),
    'goblins': (1318, 772, 50, 32, 6),
}
# O Olho Que Sonha: uma caverna redonda demais, com túneis retos (o observador desintegra a rocha).
OLHO = (1150, 690, 62)
# O Ossuário: catacumbas de salas retas.
OSSUARIO = [(900, 880, 60, 34), (975, 915, 40, 26), (860, 945, 34, 30), (950, 845, 30, 22), (1010, 870, 26, 30)]
# Túneis: pontos de passagem e largura.
TUNEIS = [
    ([(1225, 380), (1120, 330), (1010, 260), (930, 235)], 9),          # portal de Java até a mina
    ([(930, 235), (980, 170), (1030, 100)], 7),                         # mina até os gnomos
    ([(930, 235), (900, 330), (905, 520)], 9),                          # mina até os homens-peixe
    ([(905, 520), (840, 520)], 10),
    ([(905, 520), (1000, 510), (1065, 500)], 8),                       # homens-peixe até os trogloditas
    ([(1065, 500), (1110, 580), (1135, 630)], 7),                      # trogloditas até o olho
    ([(640, 205), (610, 280), (575, 360)], 8),                          # Cidadela até o mar (Rio Negro)
    ([(135, 205), (180, 330), (210, 450), (240, 560)], 9),              # mofos até a forja
    ([(240, 560), (300, 530)], 10),                                     # forja até o mar
    ([(240, 560), (160, 590), (95, 620)], 6),                           # forja até os devoradores
    ([(98, 598), (104, 565), (112, 530)], 5),                             # devoradores, sobe até a pousada da Colina Mansa
    ([(640, 640), (690, 700), (720, 770)], 10),                         # mar até a cidade-teia
    ([(720, 770), (600, 800), (500, 815)], 9),                          # cidade-teia até a garganta
    ([(500, 815), (420, 760), (360, 700)], 8),                          # garganta até os ecos
    ([(360, 700), (380, 620)], 8),                                      # ecos até o mar
    ([(360, 700), (270, 780), (190, 830)], 8),                          # ecos até a pirâmide
    ([(720, 770), (800, 830), (870, 870)], 9),                                      # cidade-teia até o ossuário
    ([(135, 205), (60, 120), (20, 60)], 6),                             # mofos para o desconhecido
    ([(1318, 772), (1265, 735), (1210, 728), (1165, 700)], 6),          # tocas dos goblins até o olho
    ([(1335, 752), (1350, 700), (1360, 650)], 5),                      # tocas dos goblins, sobe para as colinas
    ]
VERME = [(1495, 960), (1380, 930), (1300, 980), (1180, 900), (1060, 930), (990, 860), (980, 760),
         (1050, 640), (1150, 600), (1250, 520), (1330, 560), (1420, 470), (1495, 430)]
OLHO_TUNEIS = [((1150, 690), (1225, 380)), ((1150, 690), (1035, 780))]
# Túnel dos escravos, em obras: sobe da cidade-teia por baixo do mar até Ilvaren.
ESCRAVOS = [(720, 770), (760, 690), (300, 420), (250, 300), (330, 190), (395, 120)]
RIO = [(640, 230), (612, 290), (585, 350), (560, 400)]
VEIO = [(605, 0), (636, 213), (600, 420), (520, 620), (488, 815), (470, 1029)]
GARGANTA = (488, 815)

# Regiões da superfície em tracejado: (nome, hexágonos, x e y do nome)
SUPERFICIE_REGIOES = [('Colinas da Horda', REGIOES['as-colinas-da-horda'][1], 1385, 620),
                      ('Colina Mansa', REGIOES['a-colina-mansa'][1], 115, 455)]

# Superfície: (rótulo, x, y)
SUPERFICIE_PONTOS = [('Java', 1231, 385), ('Torre Vermelha', 711, 256), ('Ilvaren', 413, 85)]

ROTULOS = [  # (texto, x, y, tamanho, estilo); estilo: 'lugar', 'regiao' ou 'nota'
    ('A TREVA', 1330, 48, 50, 'regiao'),
    ('MAR SEM SOL', 560, 505, 34, 'regiao'),
    ('MINA DA TREVA', 930, 285, 17, 'lugar'),
    ('PEDRA QUIETA', 1030, 160, 19, 'lugar'),
    ('gnomos das profundezas', 1030, 182, 15, 'nota'),
    ('CIDADELA ESCARLATE', 640, 140, 17, 'lugar'),
    ('níveis 1 a 6, a esfera', 640, 160, 14, 'nota'),
    ('Rio Negro', 560, 300, 15, 'nota'),
    ('JARDIM DOS MOFOS', 135, 290, 19, 'lugar'),
    ('fungos que pensam', 135, 312, 15, 'nota'),
    ('FORJA CINZENTA', 245, 625, 19, 'lugar'),
    ('anões cinzentos', 245, 647, 15, 'nota'),
    ('ESCAMALODO', 905, 585, 19, 'lugar'),
    ('homens-peixe', 905, 607, 15, 'nota'),
    ('CIDADE-TEIA', 720, 850, 22, 'lugar'),
    ('drows de Lolth, casa Xalvyra', 720, 875, 15, 'nota'),
    ('A GARGANTA', 488, 885, 22, 'lugar'),
    ('o Abismo, altar de Lolth', 488, 908, 15, 'nota'),
    ('SOB A PIRÂMIDE', 190, 900, 19, 'lugar'),
    ('a Cidade Perdida', 190, 922, 15, 'nota'),
    ('DEVORADORES', 95, 680, 17, 'lugar'),
    ('DE MENTE', 95, 700, 17, 'lugar'),
    ('cérebro ancião', 95, 720, 14, 'nota'),
    ('DESFILADEIRO', 380, 735, 15, 'lugar'),
    ('DOS ECOS', 380, 753, 15, 'lugar'),
    ('TOCA DOS', 1065, 448, 15, 'lugar'),
    ('TROGLODITAS', 1065, 466, 15, 'lugar'),
    ('algo enorme dorme no fundo', 560, 600, 14, 'nota'),
    ('TOCAS DOS GOBLINS', 1330, 826, 16, 'lugar'),
    ('cavaram até o Olho', 1330, 846, 14, 'nota'),
    ('O OLHO QUE SONHA', 1150, 775, 19, 'lugar'),
    ('um observador', 1150, 797, 15, 'nota'),
    ('OSSUÁRIO', 935, 985, 19, 'lugar'),
    ('do senhor da terra morta', 935, 1007, 15, 'nota'),
    ('túneis do verme púrpura', 1210, 905, 16, 'nota'),
    ('túnel dos escravos (em obras)', 225, 375, 14, 'nota'),
    ('veio de magia', 545, 690, 14, 'nota'),
    ('portal das criptas', 1225, 425, 14, 'nota'),
    ('?', 1370, 260, 60, 'regiao'),
    ('?', 1400, 700, 48, 'regiao'),
    ('?', 60, 950, 48, 'regiao'),
    ('?', 30, 380, 44, 'regiao'),
    ('ninguém mapeou a Treva inteira', 1330, 85, 15, 'nota'),
]

FONTE_LUGAR = r'C:\Windows\Fonts\BOOKOSB.TTF'
FONTE_REGIAO = r'C:\Windows\Fonts\BOOKOSBI.TTF'
FONTE_NOTA = r'C:\Windows\Fonts\BOOKOSI.TTF'


def ruido(escala, amplitude, rng):
    """Campo suave de deslocamento, do tamanho do mapa."""
    pequeno = rng.standard_normal((H // escala + 2, W // escala + 2)).astype(np.float32)
    return cv2.resize(pequeno, (W, H), interpolation=cv2.INTER_CUBIC) * amplitude


def entortar(mascara, rng):
    dx = ruido(90, 10, rng) + ruido(28, 4, rng)
    dy = ruido(90, 10, rng) + ruido(28, 4, rng)
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    torto = cv2.remap(mascara, X + dx, Y + dy, cv2.INTER_LINEAR)
    torto = cv2.GaussianBlur(torto, (0, 0), 2)
    return (torto > 127).astype(np.uint8) * 255


def caminho(pontos, rng, passo=18, desvio=6):
    """Subdivide a linha e sacode os pontos de lado, para o túnel não ficar reto."""
    saida = []
    for (x0, y0), (x1, y1) in zip(pontos, pontos[1:]):
        n = max(1, int(math.dist((x0, y0), (x1, y1)) / passo))
        nx, ny = -(y1 - y0), x1 - x0
        norma = math.hypot(nx, ny) or 1
        for i in range(n):
            t = i / n
            s = rng.normal(0, desvio) if 0 < i else 0
            saida.append((x0 + (x1 - x0) * t + nx / norma * s, y0 + (y1 - y0) * t + ny / norma * s))
    saida.append(pontos[-1])
    return saida


def esc(p):
    return int(p[0] * E), int(p[1] * E)


def desenhar_cavernas(rng):
    m = np.zeros((H, W), np.uint8)
    for x, y, rx, ry, lobos in CAVERNAS.values():
        cv2.ellipse(m, esc((x, y)), (rx * E, ry * E), 0, 0, 360, 255, -1)
        for _ in range(lobos):
            a = rng.uniform(0, 2 * math.pi)
            d = rng.uniform(0.5, 0.95)
            cx, cy = x + math.cos(a) * rx * d, y + math.sin(a) * ry * d
            r = rng.uniform(0.25, 0.5) * min(rx, ry) + 8
            cv2.circle(m, esc((cx, cy)), int(r * E), 255, -1)
    for pontos, largura in TUNEIS:
        p = np.array([esc(q) for q in caminho(pontos, rng)], np.int32)
        cv2.polylines(m, [p], False, 255, int(largura * 1.6) * E, cv2.LINE_AA)
    p = np.array([esc(q) for q in caminho(VERME, rng, desvio=10)], np.int32)
    cv2.polylines(m, [p], False, 255, 22 * E, cv2.LINE_AA)
    m = entortar(m, rng)
    # ilhas de pedra no mar
    for x, y, r in [(470, 470, 28), (650, 545, 20), (430, 560, 14)]:
        ilha = np.zeros_like(m)
        cv2.circle(ilha, esc((x, y)), r * E, 255, -1)
        m[entortar(ilha, rng) > 0] = 0
    # partes retas, que não entortam
    ox, oy, orr = OLHO
    cv2.circle(m, esc((ox, oy)), orr * E, 255, -1)
    for a, b in OLHO_TUNEIS:
        cv2.line(m, esc(a), esc(b), 255, 12 * E)
    for x, y, w, h in OSSUARIO:
        cv2.rectangle(m, esc((x - w / 2, y - h / 2)), esc((x + w / 2, y + h / 2)), 255, -1)
    for (x0, y0, *_), (x1, y1, *_) in zip(OSSUARIO, OSSUARIO[1:]):
        cv2.line(m, esc((x0, y0)), esc((x1, y1)), 255, 8 * E)
    return m


def agua(cavernas, rng):
    """A água é a caverna do mar encolhida: assim acompanha a margem."""
    x, y, rx, ry, _ = CAVERNAS['mar']
    regiao = np.zeros_like(cavernas)
    cv2.ellipse(regiao, esc((x, y)), ((rx + 40) * E, (ry + 40) * E), 0, 0, 360, 255, -1)
    mar = cv2.bitwise_and(cavernas, regiao)
    a = cv2.erode(mar, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (44 * E, 44 * E)))
    a = cv2.morphologyEx(a, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (20 * E, 20 * E)))
    p = np.array([esc(q) for q in caminho(RIO, rng, desvio=3)], np.int32)
    cv2.polylines(a, [p], False, 255, 5 * E, cv2.LINE_AA)
    return cv2.bitwise_and(a, cavernas)


def hachura(cavernas, rng):
    """Traços curtos em grupos, colados à parede, como nos mapas de Dyson."""
    pedra = (cavernas == 0).astype(np.uint8)
    dist = cv2.distanceTransform(pedra, cv2.DIST_L2, 5)
    largura = 21 * E + ruido(60, 5 * E, rng)
    faixa = (dist > 0) & (dist < largura)
    camada = np.full((H, W), 255, np.uint8)
    passo = 10 * E
    for gy in range(0, H, passo):
        for gx in range(0, W, passo):
            x = gx + rng.integers(0, passo)
            y = gy + rng.integers(0, passo)
            if x >= W or y >= H or not faixa[y, x]:
                continue
            ang = rng.uniform(0, math.pi)
            dx, dy = math.cos(ang), math.sin(ang)
            px, py = -dy, dx
            comp = rng.uniform(5, 8) * E
            for k in range(-1, 2):
                cx, cy = x + px * k * 3 * E, y + py * k * 3 * E
                cv2.line(camada, (int(cx - dx * comp), int(cy - dy * comp)),
                         (int(cx + dx * comp), int(cy + dy * comp)), 0, max(1, int(0.9 * E)), cv2.LINE_AA)
    camada[~faixa] = 255
    return camada


def tracejado(d, pontos, cor, largura, traco=14, vazio=10):
    resto, desenhando = traco, True
    for a, b in zip(pontos, pontos[1:]):
        comp = math.dist(a, b)
        t = 0
        while t < comp:
            passo = min(resto, comp - t)
            p0 = (a[0] + (b[0] - a[0]) * t / comp, a[1] + (b[1] - a[1]) * t / comp)
            p1 = (a[0] + (b[0] - a[0]) * (t + passo) / comp, a[1] + (b[1] - a[1]) * (t + passo) / comp)
            if desenhando:
                d.line([p0, p1], fill=cor, width=largura)
            t += passo
            resto -= passo
            if resto <= 0:
                desenhando = not desenhando
                resto = traco if desenhando else vazio


def superficie():
    """Contorno do lago e das ilhas da superfície, tirado do mapa pintado."""
    im = cv2.cvtColor(np.array(Image.open(PINTADO).convert('RGB')), cv2.COLOR_RGB2BGR)  # cv2.imread não abre caminho com acento
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    azul = ((hsv[..., 0] > 92) & (hsv[..., 0] < 118) & (hsv[..., 1] > 225) & (hsv[..., 2] > 150)).astype(np.uint8) * 255
    azul = cv2.morphologyEx(azul, cv2.MORPH_CLOSE, np.ones((31, 31), np.uint8))  # fecha os nomes escritos no lago
    azul = cv2.morphologyEx(azul, cv2.MORPH_OPEN, np.ones((17, 17), np.uint8))   # tira os rios
    cheio = np.zeros((1029, 1500), np.uint8)
    cheio[20:20 + azul.shape[0], 47:47 + azul.shape[1]] = azul
    cheio[:, :47] = cheio[:, 47:48]
    contornos, _ = cv2.findContours(cheio, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)  # lago, mar e as ilhas
    return [[(float(x) * E, float(y) * E) for x, y in c[:, 0]] for c in contornos
            if cv2.contourArea(c) > 6000 and c[:, 0, 0].mean() < 1200]  # só o lago e as ilhas; o mar fica de fora


def rotulo(d, texto, x, y, tamanho, estilo):
    arquivo = {'lugar': FONTE_LUGAR, 'regiao': FONTE_REGIAO, 'nota': FONTE_NOTA}[estilo]
    fonte = ImageFont.truetype(arquivo, int(tamanho * E))
    contorno = int((6 if estilo != 'nota' else 4) * E)
    d.text((x * E, y * E), texto, font=fonte, fill='white', anchor='mm', stroke_width=contorno, stroke_fill='white')
    d.text((x * E, y * E), texto, font=fonte, fill=TINTA if estilo != 'nota' else (60, 56, 52), anchor='mm')


def cogumelo(d, x, y, t):
    d.line([(x, y), (x, y - t)], fill=TINTA, width=max(2, t // 6))
    d.chord([x - t * 0.7, y - t * 1.45, x + t * 0.7, y - t * 0.55], 180, 360, fill='white', outline=TINTA, width=max(2, t // 7))


def teia(d, x, y, r):
    for k in range(8):
        a = k * math.pi / 4
        d.line([(x, y), (x + math.cos(a) * r, y + math.sin(a) * r)], fill=TINTA, width=2)
    for f in (0.35, 0.65, 0.95):
        pts = [(x + math.cos(k * math.pi / 4) * r * f, y + math.sin(k * math.pi / 4) * r * f) for k in range(9)]
        d.line(pts, fill=TINTA, width=2)


def agulha(d, x, y, h, w):
    d.polygon([(x - w, y), (x + w, y), (x, y - h)], fill=TINTA)
    d.line([(x, y - h), (x, y - h - h * 0.25)], fill=TINTA, width=2)


def main():
    rng = np.random.default_rng(SEMENTE)
    random.seed(SEMENTE)
    cav = desenhar_cavernas(rng)
    mar = agua(cav, rng)
    base = hachura(cav, rng)

    img = Image.fromarray(cv2.cvtColor(base, cv2.COLOR_GRAY2RGB))
    # água: cinza claro com marolas
    marolas = Image.new('L', (W, H), 255)
    dm = ImageDraw.Draw(marolas)
    for y in range(0, H, 14 * E):
        for x in range(int(rng.integers(0, 40 * E)), W, int(46 * E)):
            dm.arc([x, y, x + 18 * E, y + 8 * E], 200, 340, fill=90, width=max(1, E))
    cinza = Image.new('RGB', (W, H), (222, 222, 220))
    cinza.paste(Image.merge('RGB', [marolas] * 3), mask=Image.fromarray(255 - np.array(marolas)))
    img.paste(cinza, mask=Image.fromarray(mar))

    d = ImageDraw.Draw(img)
    # pedregulhos e estalagmites dentro das cavernas
    ys, xs = np.nonzero(cav & (255 - mar))
    for i in rng.choice(len(xs), 380, replace=False):
        x, y = xs[i], ys[i]
        r = rng.uniform(1.2, 3) * E
        d.ellipse([x - r, y - r, x + r, y + r], outline=TINTA, width=max(1, E))

    # parede: contorno grosso
    contornos, _ = cv2.findContours(cav, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    arte = np.array(img)
    cv2.drawContours(arte, contornos, -1, TINTA, int(2.6 * E), cv2.LINE_AA)
    img = Image.fromarray(arte)
    d = ImageDraw.Draw(img)

    # a Garganta: rasgo negro dentado
    gx, gy = GARGANTA
    pts = []
    for k in range(26):
        a = k * 2 * math.pi / 26
        rr = (46 if k % 2 else 24) + rng.uniform(-6, 6)
        pts.append(((gx + math.cos(a) * rr * 1.5) * E, (gy + math.sin(a) * rr * 0.8) * E))
    d.polygon(pts, fill=TINTA)

    # mofos: cogumelos
    x0, y0, rx, ry, _ = CAVERNAS['mofos']
    for _ in range(26):
        x, y = x0 + rng.uniform(-0.8, 0.8) * rx, y0 + rng.uniform(-0.5, 0.75) * ry
        if cav[int(y * E), int(x * E)]:
            cogumelo(d, x * E, y * E, int(rng.uniform(7, 14) * E))
    # cidade-teia: agulhas e teias
    x0, y0 = CAVERNAS['teia'][:2]
    for dx, h in [(-50, 34), (-25, 52), (0, 70), (24, 48), (48, 30), (-10, 40), (12, 36)]:
        agulha(d, (x0 + dx) * E, (y0 + 22) * E, h * E, 8 * E)
    teia(d, (x0 + 60) * E, (y0 - 38) * E, 20 * E)
    teia(d, (x0 - 66) * E, (y0 - 30) * E, 16 * E)
    teia(d, 760 * E, 700 * E, 14 * E)
    # forja cinzenta e pedra quieta: casinhas quadradas
    for nome, n in (('forja', 9), ('gnomos', 7)):
        x0, y0, rx, ry, _ = CAVERNAS[nome]
        for _ in range(n):
            x, y = x0 + rng.uniform(-0.6, 0.6) * rx, y0 + rng.uniform(-0.5, 0.4) * ry
            s = rng.uniform(5, 8) * E
            d.rectangle([x * E - s, y * E - s, x * E + s, y * E + s], fill='white', outline=TINTA, width=2 * E)
    # escamalodo: cabanas redondas na margem
    x0, y0 = CAVERNAS['peixes'][:2]
    for dx, dy in [(-20, -10), (5, -18), (22, 4), (-5, 12), (18, -28)]:
        r = 7 * E
        d.ellipse([(x0 + dx) * E - r, (y0 + dy) * E - r, (x0 + dx) * E + r, (y0 + dy) * E + r], fill='white', outline=TINTA, width=2 * E)
    # pirâmide em degraus
    x0, y0 = CAVERNAS['piramide'][:2]
    for k in range(4):
        w, h = (40 - k * 9) * E, 7 * E
        d.rectangle([x0 * E - w, (y0 + 10) * E - h * (k + 1), x0 * E + w, (y0 + 10) * E - h * k], fill='white', outline=TINTA, width=2 * E)
    # devoradores: casulos
    x0, y0 = CAVERNAS['devoradores'][:2]
    for dx, dy in [(-15, -8), (8, -14), (16, 8), (-6, 12), (0, -2)]:
        d.ellipse([(x0 + dx - 6) * E, (y0 + dy - 9) * E, (x0 + dx + 6) * E, (y0 + dy + 9) * E], fill='white', outline=TINTA, width=2 * E)
    # tocas dos goblins: buracos e estacas
    x0, y0 = CAVERNAS['goblins'][:2]
    for dx, dy in [(-30, -6), (-8, -16), (16, -4), (34, 8), (-14, 12), (6, 14)]:
        r = 5 * E
        d.ellipse([(x0 + dx) * E - r, (y0 + dy) * E - r, (x0 + dx) * E + r, (y0 + dy) * E + r], fill=TINTA)
    for dx in (-44, -36, 40, 48):
        d.line([((x0 + dx) * E, (y0 + 2) * E), ((x0 + dx + 3) * E, (y0 - 12) * E)], fill=TINTA, width=2 * E)
    # olho que sonha: um olho no meio
    ox, oy, _ = OLHO
    d.ellipse([(ox - 26) * E, (oy - 14) * E, (ox + 26) * E, (oy + 14) * E], fill='white', outline=TINTA, width=3 * E)
    d.ellipse([(ox - 9) * E, (oy - 9) * E, (ox + 9) * E, (oy + 9) * E], fill=TINTA)
    # ossuário: sarcófagos
    for x, y, w, h in OSSUARIO:
        for k in range(-1, 2, 2):
            d.rectangle([(x + k * w * 0.25 - 4) * E, (y - 8) * E, (x + k * w * 0.25 + 4) * E, (y + 8) * E], outline=TINTA, width=2 * E)
    # mina: trilhos
    d.line([(905 * E, 240 * E), (955 * E, 232 * E)], fill=TINTA, width=2 * E)
    d.line([(905 * E, 246 * E), (955 * E, 238 * E)], fill=TINTA, width=2 * E)

    # túnel dos escravos, tracejado (em obras) e com um ? no fim
    tracejado(d, [(x * E, y * E) for x, y in caminho(ESCRAVOS, rng, desvio=3)], TINTA, 3 * E, 12 * E, 9 * E)
    rotulo(d, '?', 412, 100, 30, 'regiao')
    # veio de magia: pontilhado
    for x, y in caminho(VEIO, rng, passo=11, desvio=4):
        r = 2.2 * E
        d.ellipse([x * E - r, y * E - r, x * E + r, y * E + r], fill=(90, 86, 82))

    # grade de hexágonos, tracejada como no mapa da região
    for q in range(-1, 22):
        for r in range(-12, 15):
            cs = mapa.cantos(q, r)
            if not any(-60 < x < 1560 and -60 < y < 1090 for x, y in cs):
                continue
            for i in range(3):
                a, b = cs[i], cs[(i + 1) % 6]
                tracejado(d, [(a[0] * E, a[1] * E), (b[0] * E, b[1] * E)], GRADE, max(1, E), 5 * E, 5 * E)

    # superfície: água em tracejado cinza e as cidades
    for c in superficie():
        tracejado(d, c + [c[0]], SUPERFICIE, int(2.2 * E), 10 * E, 7 * E)
    lados = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]
    for nome, hexagonos, lx, ly in SUPERFICIE_REGIOES:
        grupo = set(hexagonos)
        for q, r in grupo:
            c = mapa.cantos(q, r)
            for i, (dq, dr) in enumerate(lados):
                if (q + dq, r + dr) not in grupo:
                    a, b = c[i], c[(i + 1) % 6]
                    tracejado(d, [(a[0] * E, a[1] * E), (b[0] * E, b[1] * E)], SUPERFICIE, int(2.2 * E), 10 * E, 7 * E)
        fonte = ImageFont.truetype(FONTE_NOTA, 16 * E)
        d.text((lx * E, ly * E), nome, font=fonte, fill=SUPERFICIE, anchor='mm', stroke_width=3 * E, stroke_fill='white')
    for nome, x, y in SUPERFICIE_PONTOS:
        s = 9 * E
        d.polygon([(x * E, y * E - s), (x * E - s, y * E + s * 0.7), (x * E + s, y * E + s * 0.7)], fill='white', outline=SUPERFICIE, width=2 * E)
        fonte = ImageFont.truetype(FONTE_NOTA, 15 * E)
        d.text((x * E + 14 * E, y * E - 12 * E), nome, font=fonte, fill=SUPERFICIE, stroke_width=3 * E, stroke_fill='white')

    for texto, x, y, t, estilo in ROTULOS:
        rotulo(d, texto, x, y, t, estilo)
    # legenda
    fonte = ImageFont.truetype(FONTE_NOTA, 14 * E)
    d.text((18 * E, 1005 * E), 'tracejado azul: o lago, as ilhas, as Colinas da Horda, a Colina Mansa e as cidades da superfície', font=fonte, fill=SUPERFICIE,
           stroke_width=3 * E, stroke_fill='white')

    img = img.resize((W // E, H // E), Image.LANCZOS)
    img.save(SAIDA)
    print(SAIDA)


if __name__ == '__main__':
    main()
