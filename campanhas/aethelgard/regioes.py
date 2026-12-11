"""Mapas de cada lugar do mundo, para a Área do Mestre.

Recorte em tinta do mapa de Dyson Logos (o mesmo estilo do exemplo de viagem do
livro), cortado na borda dos hexágonos, com a região do lugar pintada de
vermelho e os lugares vizinhos marcados. Grava campanhas/aethelgard/regioes/*.webp;
o mundo-mestre.md usa as imagens e o area_mestre.py as embute, cifradas.

    python campanhas/aethelgard/regioes.py

Lugar novo: acrescente uma linha em LUGARES (e, se ele aparece no mapa dos
outros, em MARCAS).
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

from mapa import PASTA, FONTES, centro, cantos, SANGUE

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI / 'regioes'
PUBLICO = AQUI.parent.parent / 'docs' / 'assets' / 'images' / 'aethelgard' / 'regioes'
ESCALA = 2
LARGURA_FINAL = 1000
TINTA = (20, 18, 16)
LADOS = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]  # lado i liga o canto i ao i+1

# arquivo: (hexágono do lugar, hexágonos da região)
LUGARES = {
    'o-reino-elfico': ((6, -1), [(4, 0), (4, 1), (4, 2), (5, -1), (5, 0), (5, 1), (5, 2), (6, -1), (6, 0),
                                 (6, 1), (7, -2), (7, -1), (7, 0), (8, -2), (8, -1), (8, 0)]),
    'a-corte-das-fadas': ((2, 1), [(1, 1), (2, 0), (2, 1), (3, 0), (3, 1)]),
    'a-fortaleza-ana': ((5, 4), [(4, 4), (4, 5), (5, 4), (5, 5)]),
    'a-torre-da-ilha': ((8, 2), [(7, 3), (8, 2), (8, 3), (9, 1), (9, 2), (10, 1), (10, 2), (11, 1), (11, 2)]),
    'a-grande-fenda': ((7, 7), [(5, 7), (5, 8), (5, 9), (6, 7), (6, 8), (6, 9), (7, 6), (7, 7), (7, 8),
                                (8, 6), (8, 7)]),
    'a-cidade-perdida': ((3, 9), [(3, 9), (4, 9), (4, 8), (3, 8), (2, 9), (2, 10), (3, 10)]),
    'a-terra-morta': ((12, 5), [(9, 6), (9, 7), (10, 5), (10, 6), (10, 7), (11, 5), (11, 6), (11, 7), (12, 4),
                                (12, 5), (12, 6), (13, 4), (13, 5), (13, 6), (14, 4), (14, 5), (15, 4), (15, 5)]),
    'java': ((17, -3), [(17, -4), (17, -3), (18, -4), (18, -3)]),
    'torre-vermelha': ((10, -1), [(9, -1), (10, -1)]),
    'as-colinas-da-horda': ((15, 2), [(12, 3), (13, 3), (14, 2), (14, 3), (15, 1), (15, 2), (15, 3), (16, 0),
                                      (16, 1), (16, 2), (16, 3), (17, 0), (17, 1), (17, 2), (17, 3), (18, 1),
                                      (18, 2), (18, 3)]),
    'a-colina-mansa': ((2, 6), [(2, 6)]),
}

# Fora do recorte, uma seta aponta para eles
REFERENCIAS = {(17, -3): 'Java', (10, -1): 'Torre Vermelha'}

# Pontos de referência que aparecem no mapa dos outros: hexágono -> nome
MARCAS = {
    (6, -1): 'Ilvaren',
    (2, 1): 'Corte das Fadas',
    (5, 4): 'Durnhal',
    (8, 2): 'Torre da Ilha',
    (7, 7): 'A Fenda',
    (3, 9): 'Cidade Perdida',
    (4, 9): 'Oásis',
    (12, 5): 'Fortaleza Vermelha',
    (17, -3): 'Java',
    (10, -1): 'Torre Vermelha',
    (9, -1): 'Cidadela',
    (15, 3): 'Forte de Ulgrath',
    (2, 6): 'Colina Mansa',
}

# O que o grupo já conhece: só esses nomes entram nos mapas dos jogadores (aqui e em mundo.py).
# Quando o grupo descobrir um lugar, ponha o nome de MARCAS aqui e rode os dois scripts.
CONHECIDOS = {'Java', 'Torre Vermelha', 'Cidadela', 'Cidade Perdida'}
# Lugares cujo hexágono exato o grupo não sabe: no mapa dos jogadores, só a região e o nome, sem ponto.
SEM_PONTO = {'a-cidade-perdida'}


def distancia(a, b):
    dq, dr = a[0] - b[0], a[1] - b[1]
    return (abs(dq) + abs(dr) + abs(dq + dr)) // 2


def base_em_tinta():
    """O mapa limpo em preto e branco, com a grade vermelha em cinza, ampliado."""
    im = Image.open(PASTA / 'mapa-drayone-limpo.webp').convert('RGB')
    vermelho = ImageChops.subtract(im.getchannel('R'), im.getchannel('G')).point(lambda v: 255 if v > 50 else 0)
    cinza = im.convert('L')
    cinza.paste(185, mask=vermelho)
    return cinza.convert('RGB').resize((im.width * ESCALA, im.height * ESCALA), Image.LANCZOS)


def no_mapa(h):
    return all(8 < x < 1488 and 8 < y < 1020 for x, y in cantos(*h))


def borda(h):
    return [(x * ESCALA, y * ESCALA) for x, y in cantos(*h)]


def ponto(h):
    x, y = centro(*h)
    return x * ESCALA, y * ESCALA


def contorno(d, grupo, cor, largura):
    for q, r in grupo:
        c = borda((q, r))
        for i, (dq, dr) in enumerate(LADOS):
            if (q + dq, r + dr) not in grupo:
                d.line([c[i], c[(i + 1) % 6]], fill=cor, width=largura)


OCUPADO = []  # caixas dos nomes já escritos no mapa atual

# Onde o nome de um ponto pode ir: âncora do texto, direção a partir do ponto e preferência (menor = melhor)
EM_VOLTA = [('mt', 0, 1, 0), ('mb', 0, -1, .04), ('lm', 1, 0, .08), ('rm', -1, 0, .08),
            ('lt', .75, .75, .12), ('rt', -.75, .75, .12), ('lb', .75, -.75, .16), ('rb', -.75, -.75, .16)]


def _fracao(mascara, b):
    """Fração da caixa b em que a máscara (array numpy de 0 e 1) vale 1; o que sai da imagem conta como 0."""
    h, w = mascara.shape
    x0, y0, x1, y1 = (int(v) for v in b)
    area = max(1, (x1 - x0) * (y1 - y0))
    a, c, e, f = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
    if a >= e or c >= f:
        return 0
    return float(mascara[c:f, a:e].sum()) / area


def _sobra(a, b):
    """Quanto da caixa a fica embaixo da caixa b (fração da área de a)."""
    x = min(a[2], b[2]) - max(a[0], b[0])
    y = min(a[3], b[3]) - max(a[1], b[1])
    return 0 if x <= 0 or y <= 0 else x * y / max(1, (a[2] - a[0]) * (a[3] - a[1]))


def lugar_do_nome(d, texto, fonte, x, y, raio, tinta, ocupado, dentro, contorno=0, longe=1, limite=None,
                  com_custo=False, custo_passo=0.6):
    """O nome de um ponto no lado em que cobre menos desenho, sem bater em outro nome ou ponto nem sair do
    recorte. tinta e dentro: arrays numpy (1 = desenho; 1 = dentro do recorte). Com longe > 1, tenta também
    mais afastado do ponto (cada passo custa um pouco). limite: caixa da imagem final; o nome nunca passa dela
    (se passar dos lados, desliza para dentro). Texto em duas linhas vai centrado. Devolve (âncora, xy, caixa),
    e o custo no fim com com_custo."""
    melhor = None
    linhas = '\n' in texto
    extra = {'align': 'center'} if linhas else {}
    for passo in range(longe):
        r = raio * (1 + 1.5 * passo)
        for ancora, ux, uy, preferencia in EM_VOLTA:
            if linhas:  # texto de várias linhas só aceita topo (a), meio (m) e base (d)
                ancora = ancora[0] + {'t': 'a', 'b': 'd'}.get(ancora[1], ancora[1])
            xy = (x + ux * r, y + uy * r)
            b = d.textbbox(xy, texto, font=fonte, anchor=ancora, stroke_width=contorno, **extra)
            if limite:  # desliza para dentro, pelos lados
                dx = max(0, limite[0] + 4 - b[0]) - max(0, b[2] - limite[2] + 4)
                if dx:
                    xy = (xy[0] + dx, xy[1])
                    b = (b[0] + dx, b[1], b[2] + dx, b[3])
            custo = (preferencia + custo_passo * passo + 5 * _fracao(tinta, b) + 200 * sum(_sobra(b, o) for o in ocupado)
                     + 20 * (1 - _fracao(dentro, b)))
            if limite and (b[0] < limite[0] or b[1] < limite[1] or b[2] > limite[2] or b[3] > limite[3]):
                custo += 1000
            if melhor is None or custo < melhor[0]:
                melhor = (custo, ancora, xy, b)
    if not com_custo:
        ocupado.append(melhor[3])
        return melhor[1:]
    return melhor[1:] + (melhor[0],)


def lugar_do_ponto(h, raio, tinta, ocupado, dentro):
    """Onde pôr o marcador de um lugar: na borda do hexágono, nunca no meio, onde fica a arte do lugar (castelo,
    muralha, torre). Vai para o lado com menos desenho, dentro do recorte e sem bater em outro marcador ou seta.
    Devolve (x, y)."""
    cx, cy = ponto(h)
    meio = math.dist((cx, cy), borda(h)[0]) * math.sqrt(3) / 2  # do centro até o meio de um lado
    melhor = None
    for dist in (.9, 1.05):
        for i in range(12):
            a = math.pi * i / 6 + math.pi / 12
            x, y = cx + math.cos(a) * meio * dist, cy + math.sin(a) * meio * dist
            b = (x - raio * 1.4, y - raio * 1.4, x + raio * 1.4, y + raio * 1.4)
            custo = (4 * _fracao(tinta, b) + .3 * (dist > 1) + 50 * sum(_sobra(b, o) for o in ocupado)
                     + 50 * (1 - _fracao(dentro, b)))
            if melhor is None or custo < melhor[0]:
                melhor = (custo, x, y)
    return melhor[1:]


def seta(d, mascara, lugar, alvo, nome, fonte, k, caixa):
    """Seta na borda do recorte, apontando para um lugar que ficou de fora."""
    (x0, y0), (x1, y1) = ponto(lugar), ponto(alvo)
    dist = math.dist((x0, y0), (x1, y1))
    ux, uy = (x1 - x0) / dist, (y1 - y0) / dist
    t = 0
    while mascara.getpixel((int(x0 + ux * t), int(y0 + uy * t))) and t < dist:
        t += 4
    x, y = x0 + ux * (t - 30 * k), y0 + uy * (t - 30 * k)  # ponta da seta
    px, py = -uy, ux
    c, m = 40 * k, 22 * k
    d.polygon([(x, y), (x - ux * c + px * m, y - uy * c + py * m), (x - ux * c - px * m, y - uy * c - py * m)],
              fill=TINTA, outline='white')
    pontas = [(x, y), (x - ux * c + px * m, y - uy * c + py * m), (x - ux * c - px * m, y - uy * c - py * m)]
    OCUPADO.append((min(p[0] for p in pontas), min(p[1] for p in pontas),
                    max(p[0] for p in pontas), max(p[1] for p in pontas)))  # nome nenhum por cima da seta
    texto = f'{nome} ({distancia(lugar, alvo)})'
    return texto, x - ux * c / 2, y - uy * c / 2   # o nome vai depois dos pontos, para não cobrir nenhum


def gerar(arquivo, lugar, regiao, base, jogadores=False):
    OCUPADO.clear()
    folga = 2 if len(regiao) > 2 else 3
    recorte_hex = {(q, r) for q in range(-2, 34) for r in range(-18, 16)
                   if no_mapa((q, r)) and min(distancia((q, r), h) for h in regiao) <= folga}
    mascara = Image.new('L', base.size, 0)
    dm = ImageDraw.Draw(mascara)
    for h in recorte_hex:
        dm.polygon(borda(h), fill=255)
    caixa = mascara.getbbox()
    k = max(1, (caixa[2] - caixa[0]) / LARGURA_FINAL)  # tudo cresce se a imagem vai encolher
    im = Image.new('RGB', base.size, 'white')
    im.paste(base, mask=mascara)
    im = im.convert('RGBA')

    camada = Image.new('RGBA', im.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(camada)
    for h in regiao:
        dc.polygon(borda(h), fill=SANGUE + (55,))
    if not (jogadores and arquivo in SEM_PONTO):  # o hexágono do lugar, mais escuro
        dc.polygon(borda(lugar), fill=SANGUE + (70,))
    im.alpha_composite(camada)
    d = ImageDraw.Draw(im)
    contorno(d, set(regiao), SANGUE, round(7 * k))
    im.paste((255, 255, 255, 255), mask=ImageOps.invert(mascara))  # nada fora do recorte
    d = ImageDraw.Draw(im)
    contorno(d, recorte_hex, TINTA, round(5 * k))

    fonte = ImageFont.truetype(FONTES['lugar'][0], round(34 * k))
    nomes_de_setas = [seta(d, mascara, lugar, h, nome, fonte, k, caixa)
                      for h, nome in REFERENCIAS.items() if h not in recorte_hex]
    vizinhos = [h for h in MARCAS if h in recorte_hex and h != lugar
                and (not jogadores or MARCAS[h] in CONHECIDOS)]
    arte = (np.asarray(im.convert('L')) < 140).astype(np.float32)  # o desenho do mapa, antes dos marcadores
    recorte = (np.asarray(mascara) > 0).astype(np.uint8)
    pontos = {}
    for h in vizinhos:  # os vizinhos, em tinta
        x, y = pontos[h] = lugar_do_ponto(h, 13 * k, arte, OCUPADO, recorte)
        r = 13 * k
        d.ellipse([x - r, y - r, x + r, y + r], fill='white', outline=TINTA, width=round(6 * k))
        OCUPADO.append((x - r, y - r, x + r, y + r))
    x, y = ponto(lugar)  # o lugar, em vermelho
    r1, r2 = 26 * k, 9 * k
    sem_ponto = jogadores and arquivo in SEM_PONTO
    if sem_ponto:  # o nome no meio da região, sem dizer o hexágono
        x = sum(ponto(h)[0] for h in regiao) / len(regiao)
        y = sum(ponto(h)[1] for h in regiao) / len(regiao)
    else:
        x, y = lugar_do_ponto(lugar, r1, arte, OCUPADO, recorte)
        d.ellipse([x - r1, y - r1, x + r1, y + r1], fill=SANGUE, outline='white', width=round(7 * k))
        d.ellipse([x - r2, y - r2, x + r2, y + r2], fill='white')
        OCUPADO.append((x - r1, y - r1, x + r1, y + r1))

    # os nomes: cada um no lado do ponto que cobre menos desenho
    tinta = (np.asarray(im.convert('L')) < 140).astype(np.float32)
    dentro = (np.asarray(mascara) > 0).astype(np.uint8)
    # para os nomes dos outros: a região pintada pesa como desenho grosso, para nenhum nome ficar em cima dela
    mancha = Image.new('L', im.size, 0)
    dmancha = ImageDraw.Draw(mancha)
    for h in regiao:
        dmancha.polygon(borda(h), fill=255)
    fora = tinta + 30 * (np.asarray(mancha) > 0)
    nome = MARCAS.get(lugar)
    if nome:
        f = ImageFont.truetype(FONTES['lugar'][0], round(40 * k))
        if sem_ponto:
            ancora, xy = 'mm', (x, y)
            OCUPADO.append(d.textbbox(xy, nome, font=f, anchor=ancora, stroke_width=round(7 * k)))
        else:
            ancora, xy, _ = lugar_do_nome(d, nome, f, x, y, r1 + 8 * k, tinta, OCUPADO, dentro, round(7 * k))
        d.text(xy, nome, font=f, fill=SANGUE, anchor=ancora, stroke_width=round(7 * k), stroke_fill='white')
    for texto, x, y in nomes_de_setas:  # perto da seta, no lado com menos desenho e fora da região
        jeitos = [(texto, 0), (texto.replace(' (', '\n('), 1.5)]  # numa linha, ou o número embaixo
        opcoes = [(lugar_do_nome(d, t, fonte, x, y, 34 * k, fora, OCUPADO, dentro, round(7 * k), longe=6,
                                 limite=caixa, com_custo=True, custo_passo=1.2), t, c) for t, c in jeitos]
        (ancora, xy, b, _), t, _ = min(opcoes, key=lambda o: o[0][3] + o[2])
        OCUPADO.append(b)
        d.multiline_text(xy, t, font=fonte, fill=TINTA, anchor=ancora, align='center', stroke_width=round(7 * k),
                         stroke_fill='white')
    for h in vizinhos:
        x, y = pontos[h]
        evitar = tinta if h in regiao else fora  # quem fica dentro da região pode ter o nome nela
        ancora, xy, _ = lugar_do_nome(d, MARCAS[h], fonte, x, y, 13 * k + 7 * k, evitar, OCUPADO, dentro, round(7 * k),
                                      longe=2, limite=caixa)
        d.text(xy, MARCAS[h], font=fonte, fill=TINTA, anchor=ancora, stroke_width=round(7 * k), stroke_fill='white')

    x0, y0, x1, y1 = caixa
    im = im.crop((x0 - 6, y0 - 6, x1 + 6, y1 + 6)).convert('RGB')
    if im.width > LARGURA_FINAL:
        im = im.resize((LARGURA_FINAL, im.height * LARGURA_FINAL // im.width), Image.LANCZOS)
    pasta = PUBLICO if jogadores else SAIDA
    pasta.mkdir(parents=True, exist_ok=True)
    im.save(pasta / f'{arquivo}.webp', quality=85)
    return im.size


def main():
    base = base_em_tinta()
    for arquivo, (lugar, regiao) in LUGARES.items():
        print(arquivo, gerar(arquivo, lugar, regiao, base))
        if MARCAS.get(lugar) in CONHECIDOS:  # a versão da wiki dos jogadores
            print(arquivo, '(jogadores)', gerar(arquivo, lugar, regiao, base, jogadores=True))


if __name__ == '__main__':
    main()
