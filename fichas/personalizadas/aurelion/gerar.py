"""Ficha personalizada do Aurelion, o Sol da Meia-Noite (Empíreo draconato, nível 1).

Até 10/12/2026 o personagem se chamava Sarrath; o jogador trocou o nome.

Gera ficha-aurelion.html e imprime ficha-aurelion.pdf com o Chrome headless.
Fundo branco: a cor fica só nos detalhes (ouro, anil e um toque de brasa).

Retrato: usa retrato.png/.webp/.jpg desta pasta se existir (fundo transparente,
fica dentro do arco); senão, o selo das seis asas com a estrela caída.
Rode: python fichas/personalizadas/aurelion/gerar.py
"""
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BUILD = AQUI / 'build'

CHROMES = [
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    'google-chrome',
]

import json as _json
_J = Path(__file__).resolve().parent.parent / 'jogadores.json'  # fora do git: o repositório é público
JOGADOR = _json.loads(_J.read_text(encoding='utf-8')).get('aurelion', '') if _J.exists() else ''

# ------------------------------------------------------------ dados

# Atributos rolados em ordem (11, 9, 11, 18, 10, 10) + Despertar: +1 Força, +3 Constituição.
P = {
    'nome': 'Aurelion', 'alcunha': 'O Sol da Meia-Noite', 'titulo': 'Desperto', 'jogador': JOGADOR,
    'anc': 'Draconato', 'classe': 'Empíreo', 'nivel': 1,
    'antecedente': 'Marinheiro',
    'antecedente_txt': 'Vantagem para navegar, lidar com barcos e prever o tempo no mar.',
    'tendencia': 'Bem · Neutro',
    'principal': 'Inteligência',
    'divindade': 'Woltander',
    # nome, valor, mod, degraus abertos
    'atr': [('Força', 12, '+1', 1), ('Destreza', 9, '−1', 0), ('Constituição', 14, '+2', 2),
            ('Inteligência', 18, '+4', 4), ('Sabedoria', 10, '+0', 0), ('Carisma', 10, '+0', 0)],
    # PV 19: 7 do nível 0 + 10 no d12 + 2 de Con (informado pelo Mestre).
    'pv': 19, 'ca': 18, 'mana': 6, 'mana_extra': 1, 'sanidade': 14, 'cd': 14,
    'mov': 3, 'mov_normal': 6, 'morrendo': 2, 'xp_proximo': 10, 'espacos': 5, 'ouro': 30,
}

ATAQUES = [
    # nome, tipo, bônus, dano, alcance, nota
    ('Espada longa', 'corpo a corpo', '+1', '1d8 + 1', 'Adjacente',
     'Cortante. Com as duas mãos (sem o escudo): 1d10 + 1.'),
    ('Raio do Entendimento', '3 de Mana', 'CD 14', '2d6', 'Uma criatura até longe',
     'Radiante. Resistência de Destreza: metade se passar. +1 de Mana: 3d6.'),
    ('Sopro de fogo', '1× por descanso curto', 'CD 14', '2d6', 'Área pequena adjacente',
     'Fogo. Resistência de Destreza: metade se passar. Não gasta Mana.'),
    ('Arco curto', 'à distância', '−1', '1d6 − 1', 'Longe',
     'Perfurante. Duas mãos: largue o escudo. Gasta flecha.'),
]

# nome, custo, tipo, asa, efeito, cor do topo
DONS_ATIVOS = [
    ('Olhar que Pesa', '1', 'Ação', 'Inteligência 14',
     'Olhe uma criatura até perto. O Mestre diz os PV atuais, a CA e uma resistência ou fraqueza dela.'),
    ('Fôlego do Céu', '2', 'Ação', 'Constituição 14',
     'Cure 1d8 PV em você. Escalonamento: +1d8 por +1 de Mana.'),
    ('Raio do Entendimento', '3', 'Ação', 'Inteligência 18',
     'Um raio de luz contra uma criatura até longe: teste de resistência (Destreza) CD 14: 2d6 de dano '
     'radiante, metade se passar. Escalonamento: +1d6 por +1 de Mana.'),
]
SOPRO = ('Sopro de Fogo', 'Ação · 1× por descanso curto · sem Mana', 'Draconato',
         'Criaturas numa área pequena adjacente a você fazem um teste de resistência (Destreza) CD 14: '
         '2d6 de dano de fogo, metade se passar.')

DONS_PASSIVOS = [
    ('Braço do Céu', 'Força 12', 'Vantagem em testes de Força para erguer, empurrar e arrombar. +2 espaços de carga.'),
    ('Carne Abençoada', 'Constituição 12', 'Vantagem em resistência contra veneno e doença. Aguenta uma semana sem comer.'),
    ('Língua dos Anjos', 'Inteligência 12', 'Você lê qualquer idioma escrito, até os mortos e os mágicos.'),
    ('Memória Perfeita', 'Inteligência 16', 'Lembra tudo o que viu, leu ou ouviu, sem teste. Vantagem para decifrar '
                                            'códigos, mapas, runas e enigmas.'),
]

PROXIMOS = [
    # asa, valor que abre, dom, resumo
    ('Força', 14, 'Golpe Celeste', 'Custo 2. Ataque corpo a corpo +1d6; o alvo é empurrado 2 casas.'),
    ('Destreza', 12, 'Pena ao Vento', 'Sem dano de queda. Vantagem em equilíbrio.'),
    ('Constituição', 16, 'Pele de Mármore', 'Resistência a dano necrótico e de veneno.'),
    ('Inteligência', 20, 'Ápice: Mente do Empíreo', 'Não pode ficar enfeitiçado. Visão do Alto (custo 4).'),
    ('Sabedoria', 12, 'Olhos Atentos', 'Vantagem para perceber o escondido e rastrear.'),
    ('Carisma', 12, 'Presença', 'Vantagem em Carisma para acalmar, inspirar ou intimidar.'),
]

ORIGEM = (3, 'Uma estrela caiu na noite em que você nasceu.')
MARCAS = [
    (2, 'Penas finas nascem no meio do seu cabelo.'),
    (14, 'Seus dedos se alongam e ganham uma junta a mais.'),
]

# Woltander: deus da campanha Aethelgard (docs/campanhas/aethelgard.md). Não está no gerador.
WOLTANDER = [
    ('Domínio: Luz', 'Vantagem em testes para perceber o escondido e para resistir a cegueira.'),
    ('Bênção menor', 'Sua arma brilha como uma tocha quando você quiser.'),
    ('Responsabilidades (devoção)', 'Nunca minta a uma autoridade justa. Abrigue quem pedir.'),
    ('Se quebrar uma','Perde as bênçãos e 2 de Sanidade máxima até cumprir a penitência que o Mestre der.'),
]
WOLTANDER_DEPOIS = ('Nível 5: <b>Arma Sagrada</b> (custo 2, 10 rodadas, +1d6 radiante nos ataques com arma). '
                    'Nível 9: <b>Exílio</b> (manda até três criaturas de outro plano de volta).')
SIMBOLO = AQUI.parents[2] / 'docs' / 'assets' / 'images' / 'aethelgard' / 'woltander.svg'

TRACOS = [
    ('Tamanho', 'Médio.'),
    ('Linhagem: fogo', 'Resistência a dano de fogo.'),
    ('Escamas', '+1 de CA (já somado).'),
    ('Sopro', 'Ação, uma vez por descanso curto, sem Mana. Área pequena adjacente, resistência de Destreza: '
              '2d6 de fogo. 4d6 no nível 5, 6d6 no nível 9.'),
]

EQUIP_USADO = [
    ('Espada longa', '1d8, cortante, versátil 1d10'),
    ('Cota de anéis', 'pesada, CA 14, Força 13; desvantagem em furtividade e natação'),
    ('Escudo de torre', '+3 de CA, Força 13, ocupa uma mão; desvantagem em furtividade'),
]
CARGA = [
    ('Arco curto', 'duas mãos'),
    ('5 flechas', 'recupere metade após o combate'),
    ('Frasco de óleo', 'arremessado: área pequena pega fogo por 4 rodadas, 1d4 de fogo por rodada'),
    ('Saco de estrepes', 'área pequena; quem entra sofre 1 de dano e fica lento por 10 rodadas'),
]

# ------------------------------------------------------------ desenhos

OURO = '#b0862a'
ANIL = '#2b3a6b'
BRASA = '#c0502a'
TINTA = '#1d1a16'
BRANCO = '#ffffff'


def estrela4(cx, cy, r, cor, fino=0.38):
    q = r * fino
    return (f'<path d="M{cx},{cy - r} Q{cx + q * .25},{cy - q * .25} {cx + r},{cy} Q{cx + q * .25},{cy + q * .25} '
            f'{cx},{cy + r} Q{cx - q * .25},{cy + q * .25} {cx - r},{cy} Q{cx - q * .25},{cy - q * .25} {cx},{cy - r} Z" '
            f'fill="{cor}"/>')


def estrela8(cx, cy, r_ext, r_int, cor, rot=0.0, traco=None, tw=0.0):
    pts = []
    for i in range(16):
        r = r_ext if i % 2 == 0 else r_int
        a = rot + math.pi * i / 8 - math.pi / 2
        pts.append(f'{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}')
    st = f' stroke="{traco}" stroke-width="{tw}" stroke-linejoin="round"' if traco else ''
    return f'<polygon points="{" ".join(pts)}" fill="{cor}"{st}/>'


def pena(x, y, ang, comp, larg, fill=BRANCO, sw=0.5):
    """Uma pena: folha alongada com a haste no meio."""
    L, w = comp, larg
    return (f'<g transform="translate({x:.2f},{y:.2f}) rotate({ang:.1f})">'
            f'<path d="M0,0 C{L * .25:.2f},{-w:.2f} {L * .8:.2f},{-w * .9:.2f} {L:.2f},0 '
            f'C{L * .8:.2f},{w * .55:.2f} {L * .25:.2f},{w * .7:.2f} 0,0 Z" fill="{fill}" stroke="{TINTA}" '
            f'stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<line x1="{L * .05:.2f}" y1="0" x2="{L * .82:.2f}" y2="0" stroke="{TINTA}" stroke-width="{sw * .5:.2f}"/></g>')


def asa(cx, cy, ang, braco, s, penas=6, esc=1.0, cor_dentro=OURO, sw=0.5):
    """Asa: um braço saindo de (cx, cy) no ângulo `ang` com penas penduradas.
    s = +1 para a asa da direita, -1 para a da esquerda."""
    out = []
    a = math.radians(ang)
    for k in range(penas):
        t = 0.15 + 0.85 * k / (penas - 1)
        px, py = cx + braco * t * math.cos(a), cy + braco * t * math.sin(a)
        direc = ang + s * (95 - 75 * t)
        comp = (7 + 9 * t) * esc
        fill = cor_dentro if k == penas - 1 else BRANCO
        out.append(pena(px, py, direc, comp, 1.7 * esc, fill=fill, sw=sw))
    # o braço por cima
    bx, by = cx + braco * math.cos(a), cy + braco * math.sin(a)
    out.append(f'<path d="M{cx:.2f},{cy:.2f} L{bx:.2f},{by:.2f}" stroke="{TINTA}" stroke-width="{sw * 2.2:.2f}" '
               f'stroke-linecap="round"/>')
    return ''.join(reversed(out))


def selo(cx, cy, esc=1.0):
    """Seis asas em volta de uma estrela caída, com a auréola torta por cima."""
    e = esc
    g = [f'<g transform="translate({cx},{cy}) scale({e})">']
    # raios de luz atrás
    for i in range(16):
        a = math.pi * i / 8
        r1, r2 = 9, 15 if i % 2 == 0 else 12
        g.append(f'<line x1="{r1 * math.cos(a):.2f}" y1="{r1 * math.sin(a):.2f}" x2="{r2 * math.cos(a):.2f}" '
                 f'y2="{r2 * math.sin(a):.2f}" stroke="{OURO}" stroke-width="0.6" stroke-linecap="round"/>')
    # seis asas: baixo, meio, cima (as de cima por último, por cima)
    for ang_d, ang_e, braco, esc_p in ((50, 130, 13, .8), (-8, 188, 17, 1.0), (-62, 242, 15, .9)):
        g.append(asa(0, 0, ang_d, braco, +1, esc=esc_p))
        g.append(asa(0, 0, ang_e, braco, -1, esc=esc_p))
    # estrela
    g.append(f'<circle cx="0" cy="0" r="8.2" fill="{BRANCO}" stroke="{TINTA}" stroke-width="0.9"/>')
    g.append(f'<circle cx="0" cy="0" r="6.8" fill="none" stroke="{BRASA}" stroke-width="0.7" stroke-dasharray="2.2 1"/>')
    g.append(estrela8(0, 0, 6, 2.2, OURO, traco=TINTA, tw=0.35))
    g.append(f'<circle cx="0" cy="0" r="1.2" fill="{BRANCO}" stroke="{TINTA}" stroke-width="0.3"/>')
    # auréola torta
    g.append(f'<ellipse cx="1.5" cy="-24" rx="8.5" ry="2.4" transform="rotate(-9 1.5 -24)" fill="none" '
             f'stroke="{TINTA}" stroke-width="1.5"/>')
    g.append(f'<ellipse cx="1.5" cy="-24" rx="8.5" ry="2.4" transform="rotate(-9 1.5 -24)" fill="none" '
             f'stroke="{OURO}" stroke-width="0.8"/>')
    g.append('</g>')
    return ''.join(g)


def ogiva(x0, y0, x1, y1, ombro):
    """Arco gótico: lados retos até `ombro`, topo em ponta."""
    w = x1 - x0
    cx = (x0 + x1) / 2
    return (f'M{x0:.2f},{y1:.2f} L{x0:.2f},{ombro:.2f} A{w:.2f},{w:.2f} 0 0 1 {cx:.2f},{y0:.2f} '
            f'A{w:.2f},{w:.2f} 0 0 1 {x1:.2f},{ombro:.2f} L{x1:.2f},{y1:.2f} Z')


def constelacao(x0, x1, y, semente, h=2.4):
    """Estrelinhas e pontos ligados por fios, numa faixa horizontal."""
    import random
    rnd = random.Random(semente)
    pts = []
    x = x0
    while x < x1:
        pts.append((x, y + rnd.uniform(-h, h)))
        x += rnd.uniform(5, 9)
    out = []
    for i in range(len(pts) - 1):
        if rnd.random() < 0.55:
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            out.append(f'<line x1="{ax:.2f}" y1="{ay:.2f}" x2="{bx:.2f}" y2="{by:.2f}" stroke="{ANIL}" '
                       f'stroke-width="0.18" opacity=".6"/>')
    for i, (px, py) in enumerate(pts):
        if rnd.random() < 0.28:
            out.append(estrela4(px, py, 1.25, OURO))
        else:
            out.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="{rnd.choice((0.35, 0.45, 0.6))}" fill="{ANIL}"/>')
    return ''.join(out)


def moldura(semente):
    """Moldura A4 (mm): fio duplo, faixa de céu com constelações, estrelas nos cantos."""
    W, H = 210, 297
    o, i = 6.5, 12.5
    m = (o + i) / 2
    svg = [f'<svg class="moldura" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">']
    svg.append(f'<rect x="{o}" y="{o}" width="{W - 2 * o}" height="{H - 2 * o}" fill="none" stroke="{TINTA}" stroke-width="0.9"/>')
    svg.append(f'<rect x="{o + 1}" y="{o + 1}" width="{W - 2 * o - 2}" height="{H - 2 * o - 2}" fill="none" stroke="{OURO}" stroke-width="0.3"/>')
    svg.append(f'<rect x="{i}" y="{i}" width="{W - 2 * i}" height="{H - 2 * i}" fill="none" stroke="{TINTA}" stroke-width="0.45"/>')
    c = 15
    # constelações em cima e embaixo; nas laterais, em pé
    svg.append(constelacao(c, W / 2 - 9, m, semente))
    svg.append(constelacao(W / 2 + 9, W - c, m, semente + 1))
    svg.append(constelacao(c, W / 2 - 9, H - m, semente + 2))
    svg.append(constelacao(W / 2 + 9, W - c, H - m, semente + 3))
    for k, x in enumerate((m, W - m)):
        svg.append(f'<g transform="rotate(90 {x} {c}) translate(0 0)">'
                   f'{constelacao(x, x + H / 2 - c - 9, c, semente + 4 + k)}</g>')
        svg.append(f'<g transform="rotate(90 {x} {H / 2 + 9})">'
                   f'{constelacao(x, x + H / 2 - c - 9, H / 2 + 9, semente + 6 + k)}</g>')
    # estrelas dos cantos
    for cx, cy in ((m, m), (W - m, m), (m, H - m), (W - m, H - m)):
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="5.4" fill="{BRANCO}" stroke="{TINTA}" stroke-width="0.5"/>')
        svg.append(estrela8(cx, cy, 4.6, 1.6, OURO, traco=TINTA, tw=0.25))
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="0.8" fill="{BRANCO}"/>')
    # meio de cima e de baixo: um olho; meio dos lados: estrela
    for cy in (m, H - m):
        cx = W / 2
        svg.append(olho(cx, cy, 7.5))
    for cx in (m, W - m):
        cy = H / 2
        svg.append(estrela4(cx, cy, 3.6, OURO))
        svg.append(f'<circle cx="{cx}" cy="{cy - 6}" r="0.5" fill="{ANIL}"/><circle cx="{cx}" cy="{cy + 6}" r="0.5" fill="{ANIL}"/>')
    svg.append('</svg>')
    return ''.join(svg)


def olho(cx, cy, w):
    h = w * 0.42
    return (f'<path d="M{cx - w},{cy} Q{cx},{cy - h * 1.6} {cx + w},{cy} Q{cx},{cy + h * 1.6} {cx - w},{cy} Z" '
            f'fill="{BRANCO}" stroke="{TINTA}" stroke-width="0.45"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{h:.2f}" fill="{ANIL}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{h * .45:.2f}" fill="{BRANCO}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{h * .2:.2f}" fill="{OURO}"/>')


def estrela_cadente(w=150, h=34):
    """Estrela caindo com um rastro de penas: o fim da página 2."""
    g = [f'<svg viewBox="0 0 {w} {h}" class="cadente" xmlns="http://www.w3.org/2000/svg">']
    # rastro
    for k, (dy, sw, op) in enumerate(((0, 1.1, 1), (-2.4, .5, .7), (2.4, .5, .7), (-4.4, .25, .5), (4.4, .25, .5))):
        g.append(f'<path d="M12,{6 + dy * .3:.2f} Q60,{8 + dy:.2f} {w - 34},{h - 12 + dy * .4:.2f}" fill="none" '
                 f'stroke="{OURO if k == 0 else ANIL}" stroke-width="{sw}" stroke-linecap="round" opacity="{op}"/>')
    for t, ang in ((0.22, 150), (0.42, 160), (0.62, 170)):
        x = 12 + (w - 46) * t
        y = 6 + (h - 18) * t * t + 1.5
        g.append(pena(x, y, ang, 9 - t * 3, 1.5, fill=BRANCO, sw=.4))
    # estrela
    sx, sy = w - 30, h - 12
    for i in range(12):
        a = math.pi * i / 6
        g.append(f'<line x1="{sx + 6 * math.cos(a):.2f}" y1="{sy + 6 * math.sin(a):.2f}" x2="{sx + (10 if i % 2 else 12) * math.cos(a):.2f}" '
                 f'y2="{sy + (10 if i % 2 else 12) * math.sin(a):.2f}" stroke="{OURO}" stroke-width=".5" stroke-linecap="round"/>')
    g.append(estrela8(sx, sy, 7, 2.6, OURO, traco=TINTA, tw=.4))
    g.append(f'<circle cx="{sx}" cy="{sy}" r="1.6" fill="{BRASA}"/>')
    for px, py, r in ((30, 24, 1.6), (52, 28, 1.1), (100, 6, 1.4), (120, 12, 1), (70, 3, .9)):
        g.append(estrela4(px, py, r * 1.6, ANIL))
    g.append('</svg>')
    return ''.join(g)


# ------------------------------------------------------------ html

def pips(n, classe='pip'):
    return ''.join(f'<span class="{classe}"></span>' for _ in range(n))


def caixas(n):
    return ''.join('<span class="caixa"></span>' for _ in range(n))


def secao(titulo, corpo, classe=''):
    return (f'<section class="sec {classe}"><h2><span class="st">{estrela_svg()}</span>{titulo}</h2>'
            f'{corpo}</section>')


def estrela_svg(cor=OURO):
    return f'<svg viewBox="-5 -5 10 10">{estrela4(0, 0, 4.6, cor)}</svg>'


def cartao_asa(nome, valor, mod, degraus, principal):
    """Atributo como asa: arco gótico, valor, modificador e os 5 degraus."""
    marcas = []
    for k, limite in enumerate((12, 14, 16, 18, 20)):
        aberto = k < degraus
        marcas.append(f'<span class="degrau{" aberto" if aberto else ""}{" apice" if limite == 20 else ""}" '
                      f'title="{limite}"></span>')
    svg = (f'<svg viewBox="0 0 40 50" class="asa-svg" preserveAspectRatio="none">'
           f'<path d="{ogiva(1, 1, 39, 49, 18)}" fill="{BRANCO}" stroke="{TINTA}" stroke-width="1.3"/>'
           f'<path d="{ogiva(3.2, 4.2, 36.8, 46.8, 19)}" fill="none" stroke="{OURO if principal else TINTA}" '
           f'stroke-width="{0.7 if principal else 0.3}"/></svg>')
    selo_p = '<div class="principal">principal</div>' if principal else ''
    return (f'<div class="asa{" princ" if principal else ""}">{svg}<div class="asa-nome">{nome}</div>'
            f'<div class="asa-valor">{valor}</div><div class="asa-mod">{mod}</div>'
            f'<div class="degraus">{"".join(marcas)}</div>{selo_p}</div>')


def pagina1(retrato):
    p = P
    asas = ''.join(cartao_asa(n, v, m, d, n == p['principal']) for n, v, m, d in p['atr'])
    ataques = ''.join(
        f'<tr><td><b>{n}</b><span class="tipo">{t}</span></td><td class="num">{b}</td>'
        f'<td class="num dano">{d}</td><td>{a}</td><td class="nota">{nt}</td></tr>'
        for n, t, b, d, a, nt in ATAQUES)
    ativos = ''.join(
        f'<div class="dom"><div class="dom-topo"><span class="dom-nome">{n}</span>'
        f'<span class="dom-custo"><b>{c}</b></span></div>'
        f'<div class="dom-tipo">{t} · <span class="asa-tag">Asa: {a}</span></div><p>{e}</p></div>'
        for n, c, t, a, e in DONS_ATIVOS)
    sn, st, sa, se = SOPRO
    sopro = (f'<div class="dom fogo"><div class="dom-topo"><span class="dom-nome">{sn}</span>'
             f'<span class="usado">usado {caixas(1)}</span></div>'
             f'<div class="dom-tipo">{st}</div><p>{se}</p></div>')
    passivos = ''.join(f'<p><b>{n}.</b> <span class="asa-tag">{a}.</span> {e}</p>' for n, a, e in DONS_PASSIVOS)
    if retrato:
        # a arte já traz o arco gótico desenhado
        figura = f'<div class="retrato arte"><img src="{retrato}" alt=""></div>'
    else:
        figura = (f'<div class="retrato"><svg viewBox="0 0 100 120" class="arco">'
                  f'<path d="{ogiva(1.5, 1.5, 98.5, 118.5, 45)}" fill="{BRANCO}" stroke="{TINTA}" stroke-width="1.4"/>'
                  f'<path d="{ogiva(5, 5.5, 95, 115, 46)}" fill="none" stroke="{OURO}" stroke-width="0.6"/>'
                  f'{selo(50, 66, 1.42)}</svg></div>')
    return f'''
<div class="pagina">
  {moldura(7)}
  <div class="conteudo">
    <header class="cabeca">
      {figura}
      <div class="ident">
        <div class="forja">Forja RPG · Ficha de Personagem</div>
        <h1>{p['nome']}</h1>
        <div class="alcunha">{p['alcunha']}</div>
        <div class="linha-classe">{p['titulo']} · {p['anc']} · {p['classe']} · Nível {p['nivel']}</div>
        <dl class="fatos">
          <div><dt>Antecedente</dt><dd>{p['antecedente']}</dd></div>
          <div><dt>Tendência</dt><dd>{p['tendencia']}</dd></div>
          <div><dt>Atributo principal</dt><dd>{p['principal']}</dd></div>
          <div><dt>Divindade</dt><dd>{p['divindade']}</dd></div>
          <div><dt>Jogador</dt><dd>{p['jogador']}</dd></div>
          <div><dt>XP</dt><dd><span class="branco"></span> / {p['xp_proximo']}</dd></div>
        </dl>
        <div class="vocacao"><b>Vocação: Sangue do Céu.</b> Você sente quando um morto-vivo ou um demônio está
          até perto, mesmo escondido. Não sabe onde, só que está ali.</div>
      </div>
    </header>

    <div class="asas">{asas}</div>
    <div class="legenda-asas">Cada atributo é uma asa. Os losangos são os degraus abertos (12 · 14 · 16 · 18 · 20).</div>

    <div class="vitais">
      <div class="vital pv"><div class="v-rot">Pontos de Vida</div>
        <div class="pv-linha"><div><span class="v-grande">{p['pv']}</span><small>máximo</small></div>
        <div class="pv-atual"><span class="branco grande"></span><small>atuais</small></div></div></div>
      <div class="vital"><div class="v-rot">CA</div><span class="v-grande">{p['ca']}</span><small>cota + torre + escamas</small></div>
      <div class="vital mana"><div class="v-rot">Mana</div><span class="v-grande">{p['mana']}</span>
        <div class="pips">{pips(p['mana'])}</div><small>extra máx. {p['mana_extra']}</small></div>
      <div class="vital"><div class="v-rot">Sanidade</div><span class="v-grande">{p['sanidade']}</span><small>atual <span class="branco peq"></span></small></div>
      <div class="vital"><div class="v-rot">CD</div><span class="v-grande">{p['cd']}</span><small>Dons e Sopro</small></div>
      <div class="vital alerta"><div class="v-rot">Movimento</div><span class="v-grande">{p['mov']}</span><small>casas (metade)*</small></div>
    </div>

    {secao('Armas e Ataques', f"""<table class="ataques"><thead><tr><th>Ataque</th><th>Bônus</th><th>Dano</th>
      <th>Alcance</th><th>Notas</th></tr></thead><tbody>{ataques}</tbody></table>""")}

    {secao('Dons', f"""<p class="intro">Os Dons são magia. Os ativos gastam Mana e escalonam até {p['mana_extra']} de Mana extra.</p>
      <div class="dons">{ativos}{sopro}</div>
      <div class="passivos">{passivos}</div>""")}

    <div class="rodape-nota">* Força {p['atr'][0][1]}: a cota de anéis e o escudo de torre pedem Força 13, então o movimento cai à metade.
      Com Força 13, volta a {p['mov_normal']} casas.</div>
  </div>
</div>'''


def simbolo_woltander():
    """O símbolo do livro, com o sol em ouro."""
    import re
    svg = SIMBOLO.read_text(encoding='utf-8')
    svg = re.sub(r'<title>.*?</title>', '', svg)
    svg = svg.replace(' width="400" height="400"', ' class="simbolo"')
    return svg.replace('<g fill="#000">', f'<g fill="{OURO}">', 1)


def pagina2():
    p = P
    woltander = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in WOLTANDER)
    tracos = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in TRACOS)
    usados = ''.join(f'<li><b>{a}</b> <span class="cinza">({b})</span></li>' for a, b in EQUIP_USADO)
    linhas_carga = [f'<li><span class="nº">{k}</span><span><b>{n}</b> <span class="cinza">{t}</span></span></li>'
                    for k, (n, t) in enumerate(CARGA, 1)]
    for k in range(len(CARGA) + 1, p['espacos'] + 1):
        linhas_carga.append(f'<li><span class="nº">{k}</span></li>')
    exaustao = ''.join(f'<span class="exa"><span class="caixa"></span><small>{i} {t}</small></span>' for i, t in
                       enumerate(['testes', 'movimento', 'ataques', 'vida', 'imóvel', 'morte'], 1))
    marcas = ''.join(f'<li><span class="dado">{n}</span>{t}</li>' for n, t in MARCAS)
    marcas += ''.join('<li class="vazia"><span class="dado"></span></li>' for _ in range(3))
    proximos = ''.join(
        f'<tr><td>{a}</td><td class="num">{v}</td><td><b>{d}.</b> <span class="cinza">{r}</span></td></tr>'
        for a, v, d, r in PROXIMOS)
    return f'''
<div class="pagina">
  {moldura(21)}
  <div class="conteudo">
    <div class="colunas">
      <div class="col">
        {secao('Traços de Draconato', f'<div class="tracos">{tracos}</div>')}
        {secao('Antecedente', f"<p><b>{p['antecedente']}.</b> {p['antecedente_txt']}</p>")}
        {secao('Woltander', f"""<div class="deus">{simbolo_woltander()}<div>
           <p class="deus-sub">Deus da justiça, da luz e do sol nascente. Bem e Ordem.</p>{woltander}</div></div>
           <p class="peq">{WOLTANDER_DEPOIS}</p>""")}
        {secao('Idiomas','<p>Língua do seu povo e mais 4 (Int +4). <i>Língua dos Anjos: você lê qualquer idioma escrito.</i></p><div class="linhas l2"></div>')}
        {secao('Equipamento', f"""<p class="peq-t">Em uso (sem ocupar carga):</p><ul class="usados">{usados}</ul>
           <p class="peq-t">Carga: {p['espacos']} espaços (For +1, Con +2, Braço do Céu +2).</p>
           <ol class="carga">{''.join(linhas_carga)}</ol>
           <p class="kit"><i>Sem mochila: uma mochila (2 po) dá +5 espaços. O kit de exploração (7 po) já vem com uma.</i></p>
           <div class="ouro"><span>Ouro</span><span class="branco largo"></span><span>po</span>
             <small class="cinza">(começa com {p['ouro']})</small></div>""")}
        {secao('Saque e Tesouros', '<div class="linhas encher"></div>', 'cresce')}
      </div>
      <div class="col">
        {secao('Em Jogo', f"""
          <div class="jogo-linha"><b>Inspiração</b><span class="moedas">{pips(5, 'moeda')}</span></div>
          <p class="peq">Começa cada sessão com 1.</p>
          <div class="jogo-linha"><b>Exaustão</b></div><div class="exas">{exaustao}</div>
          <p class="peq">Ganhe 1 ao cair a 0 PV. Cada descanso longo remove 1.</p>
          <div class="jogo-linha"><b>Morrendo</b><span>{caixas(p['morrendo'])}</span></div>
          <p class="peq">Com 0 PV, você morre em {p['morrendo']} rodadas (mod. de Con).</p>
          <div class="jogo-linha"><b>Descanso</b></div>
          <p class="peq">Longo: recupera tudo. Curto (1 vez por dia, 1 hora): metade dos PV, da Mana e da Sanidade
            máximos, e o Sopro volta.</p>
          <div class="condicoes">{''.join(f'<span><span class="caixa"></span>{c}</span>' for c in
              ['Amedrontado', 'Atordoado', 'Caído', 'Cego', 'Enfeitiçado', 'Lento', 'Paralisado', 'Surdo'])}</div>
        """)}
        {secao('O Céu em Você', f"""
          <p class="origem"><span class="dado">{ORIGEM[0]}</span><span><b>Origem.</b> {ORIGEM[1]}</span></p>
          <p class="peq-t">Marcas (para sempre; repetida, fica mais forte ou mais estranha):</p>
          <ol class="marcas">{marcas}</ol>""")}
        {secao('Subir de Nível', f"""<p class="peq">Ao chegar a {p['xp_proximo']} XP:</p>
          <ol class="passos"><li>+1d12 PV (se tirar 1, role de novo).</li>
          <li>+2 em atributos (distribua; máximo 20). +2 de Mana máxima.</li>
          <li>Se o mod. de Con subiu, some a diferença ao PV.</li>
          <li>Para cada degrau novo, role 1d20 nas Marcas.</li></ol>
          <p class="peq-t">Próximo Dom de cada asa:</p>
          <table class="proximos">{proximos}</table>""")}
        {secao(f"Saga de {p['nome']}", '<p class="saga">Sua primeira memória em Aethelgard: um ser ainda desconhecido soprou o nome Aurelion no seu ouvido e deu uma missão, levar esperança até os lugares mais sombrios. Daí o Sol da Meia-Noite. Você quer descobrir quem foi e por quê. Até lá, segue o que o move: <i>proteger os outros.</i></p><div class="linhas encher"></div>', 'cresce')}
      </div>
    </div>
  </div>
</div>'''


CSS = r'''
@import url("https://fonts.googleapis.com/css2?family=Cinzel:wght@500;700&family=Cinzel+Decorative:wght@700&family=EB+Garamond:ital,wght@0,400;0,600;0,700;1,400&display=swap");
@page { size: A4; margin: 0; }
:root { --tinta: #1d1a16; --ouro: #b0862a; --anil: #2b3a6b; --brasa: #c0502a; --linha: #c4c4c4; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font-family: "EB Garamond", Georgia, serif; color: var(--tinta); font-size: 9.4pt; line-height: 1.22; }
.pagina { width: 210mm; height: 297mm; position: relative; overflow: hidden; page-break-after: always; background: #fff; }
.moldura { position: absolute; inset: 0; width: 210mm; height: 297mm; }
.conteudo { position: absolute; left: 16mm; right: 16mm; top: 15.5mm; bottom: 15.5mm; display: flex; flex-direction: column; }
h1, h2, .forja, .v-rot, .asa-nome, th, .dom-nome, dt, .tipo, .jogo-linha b, .ouro span:first-child, .peq-t, .principal, .alcunha {
  font-family: "Cinzel", "EB Garamond", serif; }
p { margin: 0 0 1.2mm; }

/* cabeçalho */
.cabeca { display: flex; gap: 6mm; align-items: stretch; }
.retrato { width: 50mm; height: 60mm; flex: none; position: relative; }
.retrato .arco { position: absolute; inset: 0; width: 100%; height: 100%; }
.retrato.arte { width: 56mm; height: 67.4mm; margin: -2mm 0 0 -2mm; }
.retrato.arte img { width: 100%; height: 100%; object-fit: contain; display: block; }
.ident { flex: 1; display: flex; flex-direction: column; }
.forja { font-size: 7.5pt; letter-spacing: .16em; color: var(--anil); }
h1 { font-family: "Cinzel Decorative", "Cinzel", serif; font-size: 36pt; line-height: 1; margin: 1mm 0 0; letter-spacing: .03em; }
.alcunha { font-size: 13pt; color: var(--ouro); letter-spacing: .12em; margin-top: .5mm; }
.linha-classe { font-style: italic; font-size: 11pt; margin-top: .3mm; }
.saga { font-size: 9pt; line-height: 1.26; }
.fatos { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.3mm 4mm; margin: 2.2mm 0 0; }
.fatos div { border-bottom: .3mm solid var(--tinta); padding-bottom: .4mm; }
dt { font-size: 6.6pt; color: var(--anil); letter-spacing: .06em; }
dd { margin: 0; font-weight: 600; font-size: 10pt; }
.vocacao { margin-top: auto; border-left: .9mm solid var(--ouro); padding: 1mm 0 1mm 2.4mm; font-size: 9pt; }
.branco { display: inline-block; width: 9mm; border-bottom: .3mm dotted var(--tinta); height: 3.5mm; vertical-align: bottom; }
.branco.grande { width: 13mm; height: 8mm; }
.branco.peq { width: 6mm; height: 3mm; }
.branco.largo { width: 26mm; }

/* atributos como asas */
.asas { display: flex; justify-content: space-between; margin: 4mm 0 0; }
.asa { position: relative; width: 26.5mm; height: 33mm; text-align: center; }
.asa-svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.asa > div { position: relative; }
.asa-nome { padding-top: 9.5mm; font-size: 6.6pt; letter-spacing: .02em; color: var(--anil); font-weight: 700; }
.asa-valor { font-family: "Cinzel", serif; font-weight: 700; font-size: 21pt; line-height: 1; margin-top: .4mm; }
.asa-mod { display: inline-block; margin-top: .5mm; font-weight: 700; font-size: 10pt; padding: 0 2.4mm;
  background: var(--tinta); color: #fff; border-radius: 1.4mm; }
.degraus { display: flex; justify-content: center; gap: 1.1mm; margin-top: 1.6mm; }
.degrau { width: 2.3mm; height: 2.3mm; transform: rotate(45deg); border: .3mm solid var(--tinta); background: #fff; }
.degrau.aberto { background: var(--ouro); }
.degrau.apice { border-width: .45mm; }
.principal { position: absolute !important; left: 50%; top: -1.6mm; transform: translateX(-50%); font-size: 5.8pt;
  letter-spacing: .1em; background: var(--ouro); color: #fff; padding: .2mm 1.6mm; border-radius: 1mm; white-space: nowrap; }
.legenda-asas { text-align: center; font-size: 7.6pt; font-style: italic; margin: 1mm 0 2.4mm; }

/* vitais */
.vitais { display: grid; grid-template-columns: 1.7fr 1.15fr 1.45fr 1fr 1fr 1fr; gap: 2mm; }
.vital { border: .45mm solid var(--tinta); background: #fff; text-align: center; padding: 1mm 1mm 1.2mm;
  border-radius: 5mm 5mm 1mm 1mm; display: flex; flex-direction: column; align-items: center; position: relative; }
.vital::before { content: ""; position: absolute; left: 2.5mm; right: 2.5mm; top: .9mm; border-top: .25mm solid var(--ouro); }
.v-rot { font-size: 7.2pt; color: var(--anil); letter-spacing: .04em; margin-top: .8mm; font-weight: 700; }
.v-grande { font-family: "Cinzel", serif; font-weight: 700; font-size: 19pt; line-height: 1.1; }
.vital small { font-size: 7pt; font-style: italic; }
.vital.alerta { border-color: var(--brasa); }
.vital.alerta .v-grande { color: var(--brasa); }
.pv-linha { display: flex; gap: 3mm; align-items: flex-end; justify-content: center; }
.pv-linha > div { display: flex; flex-direction: column; align-items: center; }
.pips { display: flex; gap: 1mm; margin: 1.2mm 0 .8mm; }
.pip { width: 2.6mm; height: 2.6mm; border: .3mm solid var(--tinta); transform: rotate(45deg); background: #fff; }

/* seções */
.sec { margin-top: 3.6mm; }
.sec h2 { font-size: 11.5pt; font-weight: 700; letter-spacing: .06em; margin: 0 0 1.3mm; color: var(--tinta);
  display: flex; align-items: center; gap: 1.6mm; }
.sec h2::after { content: ""; flex: 1; border-top: .3mm solid var(--tinta); margin-left: 1mm;
  box-shadow: 0 .7mm 0 -.05mm var(--ouro); }
.sec h2 .st { width: 3.4mm; height: 3.4mm; display: inline-flex; }
.sec h2 .st svg { width: 100%; height: 100%; }
.intro { font-size: 8.6pt; font-style: italic; }

table.ataques { width: 100%; border-collapse: collapse; }
.ataques th { font-size: 7pt; text-align: left; color: var(--anil); border-bottom: .45mm solid var(--tinta); padding: .4mm 1.5mm; }
.ataques td { padding: 1mm 1.5mm; border-bottom: .2mm solid var(--linha); vertical-align: middle; }
.ataques tbody tr:nth-child(odd) td { background: rgba(176,134,42,.08); }
.ataques .tipo { display: block; font-size: 6.6pt; color: var(--anil); }
.ataques .num { text-align: center; font-family: "Cinzel", serif; font-weight: 700; font-size: 11pt; white-space: nowrap; }
.ataques .nota { font-size: 8.3pt; font-style: italic; }
.ataques th:nth-child(2), .ataques th:nth-child(3) { text-align: center; }

.dons { display: grid; grid-template-columns: repeat(4, 1fr); gap: 2.4mm; }
.dom { border: .4mm solid var(--tinta); border-radius: 4mm 4mm 1mm 1mm; padding: 1.6mm 2mm 1mm; position: relative; }
.dom::before { content: ""; position: absolute; left: 3mm; right: 3mm; top: -.25mm; height: .9mm; background: var(--ouro); }
.dom.fogo::before { background: var(--brasa); }
.dom-topo { display: flex; justify-content: space-between; align-items: flex-start; gap: 1mm; margin-top: .4mm; }
.dom-nome { font-size: 9pt; font-weight: 700; line-height: 1.1; }
.dom-custo { flex: none; width: 8mm; height: 8mm; transform: rotate(45deg); border: .45mm solid var(--tinta); background: var(--anil);
  display: flex; align-items: center; justify-content: center; margin: .8mm .8mm 0 0; }
.dom-custo b { transform: rotate(-45deg); font-family: "Cinzel"; font-weight: 700; font-size: 11pt; color: #fff; }
.usado { font-size: 7.4pt; font-style: italic; display: flex; align-items: center; gap: 1mm; white-space: nowrap; }
.dom-tipo { font-size: 7.3pt; font-style: italic; color: var(--anil); margin: .2mm 0 .8mm; }
.asa-tag { color: var(--ouro); font-style: italic; }
.dom p { font-size: 8.6pt; }
.passivos { display: grid; grid-template-columns: 1fr 1fr; gap: .4mm 5mm; margin-top: 2.2mm; }
.passivos p { font-size: 8.7pt; margin: 0; padding: .6mm 0; border-bottom: .2mm solid var(--linha); }
.passivos .asa-tag { font-size: 7.8pt; }
.rodape-nota { margin-top: auto; border-top: .3mm solid var(--tinta); border-bottom: .3mm solid var(--tinta);
  padding: 1.3mm 2mm; font-size: 8.8pt; text-align: center; }
.caixa { display: inline-block; width: 3mm; height: 3mm; border: .3mm solid var(--tinta); background: #fff; flex: none;
  vertical-align: -.4mm; margin-right: .8mm; }

/* página 2 */
.colunas { display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; flex: 1; min-height: 0; }
.col { display: flex; flex-direction: column; min-height: 0; }
.col > .sec:first-child { margin-top: 0; }
.sec.cresce { flex: 1; display: flex; flex-direction: column; min-height: 0; }
.linhas.encher { flex: 1; min-height: 12mm; }
.linhas { background-image: repeating-linear-gradient(to bottom, transparent 0, transparent 5.6mm, var(--linha) 5.6mm, var(--linha) 5.8mm); }
.linhas.l2 { height: 11.6mm; }
.tracos p { font-size: 9pt; }
.deus { display: flex; gap: 2.4mm; align-items: flex-start; }
.deus .simbolo { flex: none; width: 15mm; height: 15mm; margin-top: .4mm; }
.deus p { font-size: 9pt; }
.deus-sub { font-style: italic; color: var(--anil); }
.peq-t { font-size: 7.6pt; color: var(--anil); margin: 1mm 0 .6mm; font-weight: 700; }
.usados { list-style: none; padding: 0; margin: 0 0 1mm; }
.usados li { padding: .5mm 0; border-bottom: .2mm solid var(--linha); }
.cinza { font-style: italic; font-size: 8.3pt; }
ol.carga { list-style: none; padding: 0; margin: 0; }
.carga li { min-height: 5.6mm; border-bottom: .2mm solid var(--linha); display: flex; align-items: center; gap: 2mm; padding: .5mm 0 .4mm; }
.nº { width: 4mm; flex: none; font-size: 7.5pt; color: var(--anil); text-align: right; }
.kit { font-size: 8.2pt; margin-top: 1mm; }
.ouro { display: flex; align-items: flex-end; gap: 2mm; margin-top: 1.5mm; font-weight: 600; }
.jogo-linha { display: flex; justify-content: space-between; align-items: center; margin-top: 1.4mm; }
.jogo-linha b { font-size: 9pt; }
.moedas { display: flex; }
.moeda { display: inline-block; width: 5mm; height: 5mm; border-radius: 50%; border: .4mm solid var(--tinta); outline: .2mm solid var(--ouro);
  outline-offset: .4mm; background: #fff; margin-left: 1.6mm; }
.exas { display: grid; grid-template-columns: repeat(3, 1fr); gap: .8mm 2mm; margin-top: .8mm; }
.exa { display: flex; align-items: center; }
.exa small { font-size: 8.2pt; }
.peq { font-size: 8.4pt; font-style: italic; margin: .3mm 0 0; }
.condicoes { display: grid; grid-template-columns: 1fr 1fr; gap: 1mm 3mm; margin-top: 2mm; font-size: 9pt; }
.dado { flex: none; display: inline-flex; align-items: center; justify-content: center; width: 5.4mm; height: 5.4mm;
  border: .35mm solid var(--tinta); border-radius: 50%; font-family: "Cinzel"; font-weight: 700; font-size: 7.6pt; margin-right: 1.8mm; }
.origem { display: flex; align-items: center; font-size: 9.2pt; }
.origem .dado { background: var(--ouro); color: #fff; border-color: var(--ouro); }
ol.marcas { list-style: none; padding: 0; margin: 0; }
.marcas li { display: flex; align-items: center; min-height: 6.4mm; border-bottom: .2mm solid var(--linha); font-size: 9pt; }
.marcas li.vazia .dado { border-style: dotted; }
ol.passos { margin: .6mm 0 1mm; padding-left: 4.5mm; font-size: 8.6pt; }
ol.passos li { margin-bottom: .2mm; }
table.proximos { width: 100%; border-collapse: collapse; font-size: 8.4pt; }
.proximos td { padding: .5mm 1mm; border-bottom: .2mm solid var(--linha); vertical-align: top; }
.proximos td:first-child { white-space: nowrap; color: var(--anil); font-weight: 600; }
.proximos .num { font-family: "Cinzel"; font-weight: 700; text-align: center; }
.proximos .cinza { font-size: 8pt; }
.rodape-estrela { margin-top: 2mm; text-align: center; }
.cadente { width: 120mm; height: 27mm; }
'''


def html(retrato):
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Aurelion</title>
<style>{CSS}</style></head><body>{pagina1(retrato)}{pagina2()}</body></html>'''


def achar_retrato():
    for nome in ('retrato.png', 'retrato.webp', 'retrato.jpg'):
        if (AQUI / nome).exists():
            return nome
    return None  # sem retrato: o selo das seis asas


def achar_chrome():
    for c in CHROMES:
        if os.path.isfile(c) or shutil.which(c):
            return c
    sys.exit('Chrome ou Edge não encontrado.')


def imprimir(chrome, arq_html, pdf):
    perfil = BUILD / 'perfil-chrome'
    perfil.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        chrome, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
        f'--user-data-dir={perfil}', '--virtual-time-budget=8000',
        f'--print-to-pdf={pdf}', arq_html.as_uri(),
    ], check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    retrato = achar_retrato()
    chrome = achar_chrome()
    arq = AQUI / 'ficha-aurelion.html'
    arq.write_text(html(retrato), encoding='utf-8')
    pdf = AQUI / 'ficha-aurelion.pdf'
    tmp = BUILD / 'ficha-aurelion.pdf'
    tmp.unlink(missing_ok=True)
    imprimir(chrome, arq, tmp)
    if not tmp.exists():
        sys.exit('O Chrome não gerou o PDF.')
    try:
        shutil.copyfile(tmp, pdf)
    except PermissionError:
        sys.exit(f'Não deu para gravar {pdf.name}: feche o PDF (Adobe, navegador) e rode de novo.')
    print(pdf)
    sys.path.insert(0, str(AQUI.parent))
    from publicar import publicar
    print(publicar(html(retrato), AQUI, 'aurelion', P['nivel'], P['jogador'], chrome, imprimir, retrato))


if __name__ == '__main__':
    main()
