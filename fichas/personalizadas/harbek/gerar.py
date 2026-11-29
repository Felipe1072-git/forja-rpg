"""Ficha personalizada do Harbek (Lobo do Mar anão, nível 1).

Gera ficha-harbek.html e imprime ficha-harbek.pdf com o Chrome headless.
Fundo branco: a cor fica só nos detalhes, para gastar pouca tinta.

Retrato: usa retrato.png/.webp/.jpg desta pasta se existir (fundo transparente,
fica solto no canto); senão, um escudo pintado com a runa do nome.
Rode: python fichas/personalizadas/harbek/gerar.py
"""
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
JOGADOR = _json.loads(_J.read_text(encoding='utf-8')).get('harbek', '') if _J.exists() else ''

# ------------------------------------------------------------ dados

P = {
    'nome': 'Harbek',
    'titulo': 'Fera do Norte',
    'anc': 'Anão', 'classe': 'Lobo do Mar', 'nivel': 1,
    'antecedente': 'Guarda', 'antecedente_txt': 'Vantagem para perceber mentiras, conhecer leis locais e vigiar.',
    'tendencia': 'Neutro · Caos',
    'principal': 'Constituição',
    'divindade': 'Nenhuma',
    'atr': [('Força', 14, '+2'), ('Destreza', 11, '+0'), ('Constituição', 18, '+4'),
            ('Inteligência', 12, '+1'), ('Sabedoria', 10, '+0'), ('Carisma', 11, '+0')],
    'pv': 11, 'ca': 14, 'mana': 7, 'mana_extra': 1, 'sanidade': 11, 'cd': 14,
    'mov': 5, 'morrendo': 4, 'xp_proximo': 10, 'espacos': 11,
}

ATAQUES = [
    # nome, tipo, bônus, dano, alcance, nota
    ('Machadinha', 'corpo a corpo', '+2', '1d6 + 2', 'Adjacente', 'Cortante. Força.'),
    ('Machadinha arremessada', 'à distância', '+2', '1d6 + 2', 'Até perto', 'Arremesso, usa Força. Depois, vá buscá-la.'),
    ('Machado Arremessado', '2 de Mana', '+2', '2d6 + 2', 'Até perto', '+1 de Mana: 3d6 + 2 (máx. 1 de Mana extra).'),
]

HABILIDADES = [
    ('Parede de Escudos', '3', 'Movimento',
     'Com um escudo, por 10 rodadas, você e os aliados adjacentes ganham +1 de CA.'),
    ('Machado Arremessado', '2', 'Ação',
     'Ataque à distância com machadinha ou lança arremessada que causa +1d6 de dano. '
     'Escalonamento: +1d6 por +1 de Mana.'),
    ('Grito de Guerra', '3', 'Movimento',
     'Aliados até perto ganham +1 em ataques por 10 rodadas.'),
]

DEUSES = [
    ('ᛏ', 'O Pai da Guerra', 'Quando você reduz um inimigo a 0 PV, cure 1d4 PV.'),
    ('ᛈ', 'A Senhora da Sorte', 'Ganhe 1 ficha de sorte. Gaste para somar 1d6 a um ataque ou teste seu, depois de rolar.'),
    ('ᛜ', 'O Enganador', 'Vantagem em testes para mentir, se esconder e se mover em silêncio.'),
]

TRACOS = [
    ('Tamanho', 'Médio.'),
    ('Movimento', '5 casas.'),
    ('Visão no escuro', 'Enxerga no escuro até perto.'),
    ('Robusto', '+1 PV por nível (inclusive no nível 1). Role seus dados de vida com vantagem.'),
    ('Estômago de ferro', 'Resistência a dano de veneno e vantagem em testes contra venenos.'),
]

CARGA = [('Kit de exploração', 2)]
EQUIP_USADO = [
    ('Machadinha', '1d6, cortante, arremesso'),
    ('Gibão de peles', 'armadura média, CA 12 + Des'),
    ('Escudo', '+2 de CA, ocupa uma mão'),
]
KIT = 'mochila, pederneira, 5 tochas, 3 rações, corda de 15 m, gancho de escalada, 10 cravos de ferro'

# ------------------------------------------------------------ runas

FUTHARK = {
    'a': 'ᚨ', 'b': 'ᛒ', 'c': 'ᚲ', 'd': 'ᛞ', 'e': 'ᛖ', 'f': 'ᚠ', 'g': 'ᚷ', 'h': 'ᚺ',
    'i': 'ᛁ', 'j': 'ᛃ', 'k': 'ᚲ', 'l': 'ᛚ', 'm': 'ᛗ', 'n': 'ᚾ', 'o': 'ᛟ', 'p': 'ᛈ',
    'q': 'ᚲ', 'r': 'ᚱ', 's': 'ᛊ', 't': 'ᛏ', 'u': 'ᚢ', 'v': 'ᚹ', 'w': 'ᚹ', 'x': 'ᚲᛊ',
    'y': 'ᛃ', 'z': 'ᛉ', 'ã': 'ᚨ', 'á': 'ᚨ', 'é': 'ᛖ', 'ê': 'ᛖ', 'í': 'ᛁ', 'ó': 'ᛟ',
    'ô': 'ᛟ', 'ú': 'ᚢ', 'ç': 'ᛊ',
}


def runas(txt):
    out = []
    for palavra in txt.lower().split():
        out.append(''.join(FUTHARK.get(c, '') for c in palavra))
    return ' ᛫ '.join(out)


# ------------------------------------------------------------ desenhos

AZUL = '#2c5577'
OURO = '#b07d22'
TINTA = '#1d1a16'
PAPEL = 'var(--papel)'


def escudo(cx, cy, r, cores=(AZUL, OURO), gomos=8, aro=TINTA, boss=True, tamanho_aro=None):
    """Escudo redondo viking: gomos pintados, aro, rebites e umbo."""
    import math
    partes = []
    for i in range(gomos):
        a1 = 2 * math.pi * i / gomos - math.pi / 2
        a2 = 2 * math.pi * (i + 1) / gomos - math.pi / 2
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        x2, y2 = cx + r * math.cos(a2), cy + r * math.sin(a2)
        cor = cores[i % len(cores)]
        partes.append(f'<path d="M{cx:.2f},{cy:.2f} L{x1:.2f},{y1:.2f} A{r},{r} 0 0 1 {x2:.2f},{y2:.2f} Z" fill="{cor}"/>')
    ta = tamanho_aro or r * 0.16
    partes.append(f'<circle cx="{cx}" cy="{cy}" r="{r - ta / 2:.2f}" fill="none" stroke="{aro}" stroke-width="{ta:.2f}"/>')
    partes.append(f'<circle cx="{cx}" cy="{cy}" r="{r - ta / 2:.2f}" fill="none" stroke="#c9c4b8" stroke-width="{ta * 0.35:.2f}"/>')
    for i in range(10):
        a = 2 * math.pi * i / 10
        partes.append(f'<circle cx="{cx + (r - ta / 2) * math.cos(a):.2f}" cy="{cy + (r - ta / 2) * math.sin(a):.2f}" '
                      f'r="{ta * 0.22:.2f}" fill="{TINTA}"/>')
    if boss:
        partes.append(f'<circle cx="{cx}" cy="{cy}" r="{r * 0.26:.2f}" fill="#8d9196" stroke="{TINTA}" stroke-width="{r * 0.06:.2f}"/>')
        partes.append(f'<circle cx="{cx - r * 0.07:.2f}" cy="{cy - r * 0.07:.2f}" r="{r * 0.08:.2f}" fill="#e8e6e0"/>')
    return ''.join(partes)


def ondas(x0, x1, y, amp=1.6, passo=7, cor=AZUL, linhas=3, gap=2.2, largura=0.45):
    """Faixa de ondas estilizadas (curvas que se enrolam)."""
    out = []
    for k in range(linhas):
        yy = y + k * gap
        desloc = (k % 2) * passo / 2
        d = [f'M{x0},{yy}']
        x = x0 - desloc
        while x < x1:
            d.append(f'q{passo / 4},{-amp} {passo / 2},0 t{passo / 2},0')
            x += passo
        out.append(f'<path d="{" ".join(d)}" fill="none" stroke="{cor}" stroke-width="{largura}" '
                   f'stroke-linecap="round" opacity="{1 - k * 0.22:.2f}"/>')
    return ''.join(out)


def drakkar(cx, base, esc=1.0):
    """Barco longo com proa de dragão, escudos na amurada e vela listrada."""
    s = esc
    g = [f'<g transform="translate({cx},{base}) scale({s})">']
    # vela
    g.append('<path d="M-13,-31 L13,-31 L15,-11 L-15,-11 Z" fill="var(--papel)" stroke="#1d1a16" stroke-width="0.7"/>')
    g.append('<clipPath id="vela"><path d="M-13,-31 L13,-31 L15,-11 L-15,-11 Z"/></clipPath><g clip-path="url(#vela)">')
    for i, x in enumerate([-15, -9, -3, 3, 9]):
        if i % 2 == 0:
            g.append(f'<rect x="{x}" y="-32" width="6" height="22" fill="{AZUL}"/>')
    g.append('</g>')
    g.append('<path d="M-13,-31 L13,-31 L15,-11 L-15,-11 Z" fill="none" stroke="#1d1a16" stroke-width="0.7"/>')
    g.append('<line x1="0" y1="-38" x2="0" y2="-4" stroke="#1d1a16" stroke-width="1"/>')
    g.append('<line x1="-16" y1="-31.5" x2="16" y2="-31.5" stroke="#1d1a16" stroke-width="0.9"/>')
    g.append('<path d="M0,-38 L5,-36.5 L0,-35 Z" fill="#a8322a"/>')
    # casco
    g.append('<path d="M-34,-9 C-30,-1 -22,2 0,2 C22,2 30,-1 34,-9 '
             'L31,-8 C27,-5 20,-4 0,-4 C-20,-4 -27,-5 -31,-8 Z" fill="#5a3b22" stroke="#1d1a16" stroke-width="0.7"/>')
    g.append('<path d="M-31,-6 C-25,-1 -18,0 0,0 C18,0 25,-1 31,-6" fill="none" stroke="#1d1a16" stroke-width="0.35"/>')
    # proa (dragão, à direita) e popa (espiral, à esquerda)
    g.append('<path d="M33,-9 C37,-15 37,-22 33,-25 C31,-27 28,-26 29,-24 L31,-23 C32,-20 31,-14 30,-9 Z" '
             'fill="#5a3b22" stroke="#1d1a16" stroke-width="0.7"/>')
    g.append('<path d="M33,-25 L37,-27 L34,-23.5 Z" fill="#1d1a16"/>')
    g.append('<circle cx="32" cy="-24.2" r="0.6" fill="#e9c46a"/>')
    g.append('<path d="M-33,-9 C-37,-15 -37,-21 -33,-23 C-30,-24.5 -28,-22 -30,-20.5 C-31.5,-19.5 -33,-21 -32,-22" '
             'fill="none" stroke="#1d1a16" stroke-width="1.6" stroke-linecap="round"/>')
    g.append('<path d="M-33,-9 C-37,-15 -37,-21 -33,-23 C-30,-24.5 -28,-22 -30,-20.5 C-31.5,-19.5 -33,-21 -32,-22" '
             'fill="none" stroke="#5a3b22" stroke-width="0.8" stroke-linecap="round"/>')
    # escudos na amurada
    for i, x in enumerate(range(-24, 25, 6)):
        cores = (AZUL, OURO) if i % 2 == 0 else (OURO, '#a8322a')
        g.append(escudo(x, -6.3, 2.5, cores=cores, gomos=4, tamanho_aro=0.6, boss=True))
    # remos
    for x in range(-21, 22, 6):
        g.append(f'<line x1="{x}" y1="-2" x2="{x - 3}" y2="5" stroke="#1d1a16" stroke-width="0.45"/>')
    g.append('</g>')
    return ''.join(g)


def no_celta(cx, cy, r, cor=TINTA):
    """Triquetra simples (três arcos entrelaçados) com um círculo."""
    import math
    pts = []
    for i in range(3):
        a = -math.pi / 2 + i * 2 * math.pi / 3
        pts.append((cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a)))
    arcos = []
    for i in range(3):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % 3]
        arcos.append(f'<path d="M{x1:.2f},{y1:.2f} A{r * 0.62:.2f},{r * 0.62:.2f} 0 0 0 {x2:.2f},{y2:.2f}" '
                     f'fill="none" stroke="{cor}" stroke-width="{r * 0.14:.2f}"/>')
    # versões "por baixo" com papel para parecer entrelaçado
    return (f'<circle cx="{cx}" cy="{cy}" r="{r * 0.62:.2f}" fill="none" stroke="{cor}" stroke-width="{r * 0.07:.2f}"/>'
            + ''.join(arcos))


def moldura(texto_runas, pagina):
    """Moldura da página inteira (A4, em mm): fios duplos, faixa de runas, escudos nos cantos."""
    W, H = 210, 297
    o, i = 6.5, 12.5          # fio externo e interno
    m = (o + i) / 2           # linha da faixa de runas
    svg = [f'<svg class="moldura" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">']
    # faixa preenchida
    svg.append(f'<path d="M{o},{o} H{W - o} V{H - o} H{o} Z M{i},{i} V{H - i} H{W - i} V{i} Z" '
               f'fill="var(--faixa)" fill-rule="evenodd"/>')
    svg.append(f'<rect x="{o}" y="{o}" width="{W - 2 * o}" height="{H - 2 * o}" fill="none" stroke="{TINTA}" stroke-width="1.1"/>')
    svg.append(f'<rect x="{o + 1.1}" y="{o + 1.1}" width="{W - 2 * o - 2.2}" height="{H - 2 * o - 2.2}" fill="none" stroke="{TINTA}" stroke-width="0.25"/>')
    svg.append(f'<rect x="{i}" y="{i}" width="{W - 2 * i}" height="{H - 2 * i}" fill="none" stroke="{TINTA}" stroke-width="0.5"/>')
    svg.append(f'<rect x="{i - 1}" y="{i - 1}" width="{W - 2 * i + 2}" height="{H - 2 * i + 2}" fill="none" stroke="{TINTA}" stroke-width="0.2"/>')
    # runas nos quatro lados
    c = 14.5  # recuo para os escudos dos cantos
    estilo = f'font-family:\'Noto Sans Runic\';font-size:3.4px;fill:{TINTA};letter-spacing:0.4px'
    lados = [
        (c, m + 1.2, W - 2 * c, 0, W / 2, m),
        (c, H - m + 1.2, W - 2 * c, 0, W / 2, H - m),
    ]
    for x, y, comp, rot, _, _ in lados:
        svg.append(f'<text x="{x}" y="{y}" textLength="{comp}" lengthAdjust="spacing" style="{estilo}">{texto_runas}</text>')
    for x, ang in ((m, 90), (W - m, -90)):
        cy = H / 2
        svg.append(f'<text transform="translate({x - (1.2 if ang == 90 else -1.2)},{cy}) rotate({ang})" '
                   f'x="{-(H / 2 - c)}" y="0" textLength="{H - 2 * c}" lengthAdjust="spacing" style="{estilo}">{texto_runas}</text>')
    # escudos nos cantos
    for cx, cy in ((m, m), (W - m, m), (m, H - m), (W - m, H - m)):
        svg.append(escudo(cx, cy, 6.6))
    # meio dos lados: pequenos nós
    for cx, cy in ((W / 2, m), (W / 2, H - m)):
        svg.append(f'<rect x="{cx - 6}" y="{cy - 2.6}" width="12" height="5.2" fill="var(--faixa)"/>')
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="2.6" fill="var(--faixa)" stroke="{TINTA}" stroke-width="0.4"/>')
        svg.append(no_celta(cx, cy, 2.6, cor=AZUL))
        svg.append(f'<line x1="{cx - 6}" y1="{cy}" x2="{cx - 3}" y2="{cy}" stroke="{TINTA}" stroke-width="0.4"/>')
        svg.append(f'<line x1="{cx + 3}" y1="{cy}" x2="{cx + 6}" y2="{cy}" stroke="{TINTA}" stroke-width="0.4"/>')
    svg.append('</svg>')
    return ''.join(svg)


def escudo_atributo(nome, valor, mod):
    svg = (f'<svg viewBox="0 0 40 40" class="esc-svg">'
           f'<circle cx="20" cy="20" r="19" fill="var(--papel-claro)" stroke="{TINTA}" stroke-width="1.6"/>'
           f'<circle cx="20" cy="20" r="16.4" fill="none" stroke="{TINTA}" stroke-width="0.4"/>'
           + ''.join(f'<line x1="{x}" y1="{3 + abs(20 - x) * 0.0}" x2="{x}" y2="37" stroke="#cdbf9f" stroke-width="0.35"/>'
                     for x in (9, 14, 26, 31))
           + ''.join(f'<circle cx="{20 + 17.7 * __import__("math").cos(a * 0.6283):.2f}" '
                     f'cy="{20 + 17.7 * __import__("math").sin(a * 0.6283):.2f}" r="0.65" fill="{TINTA}"/>' for a in range(10))
           + '</svg>')
    return (f'<div class="atr">{svg}<div class="atr-nome">{nome}</div>'
            f'<div class="atr-valor">{valor}</div><div class="atr-mod">{mod}</div></div>')


# ------------------------------------------------------------ html

def pips(n, classe='pip'):
    return ''.join(f'<span class="{classe}"></span>' for _ in range(n))


def secao(titulo, corpo, classe=''):
    return (f'<section class="sec {classe}"><h2><span class="rn">ᛟ</span>{titulo}<span class="rn">ᛟ</span></h2>'
            f'{corpo}</section>')


def pagina1(retrato):
    p = P
    atrs = ''.join(escudo_atributo(*a) for a in p['atr'])
    ataques = ''.join(
        f'<tr><td><b>{n}</b><span class="tipo">{t}</span></td><td class="num">{b}</td>'
        f'<td class="num dano">{d}</td><td>{a}</td><td class="nota">{nt}</td></tr>'
        for n, t, b, d, a, nt in ATAQUES)
    habs = ''.join(
        f'<div class="hab"><div class="hab-topo"><span class="hab-nome">{n}</span>'
        f'<span class="hab-custo"><b>{c}</b><small>Mana</small></span></div>'
        f'<div class="hab-tipo">{t}</div><p>{e}</p></div>'
        for n, c, t, e in HABILIDADES)
    deuses = ''.join(
        f'<div class="deus"><div class="deus-runa">{r}</div><div><div class="deus-nome">'
        f'<span class="caixa"></span>{n}</div><p>{e}</p></div></div>'
        for r, n, e in DEUSES)
    return f'''
<div class="pagina">
  {moldura(runas('Harbek Fera do Norte Lobo do Mar Harbek Fera do Norte'), 1)}
  <div class="conteudo">
    <header class="cabeca">
      <div class="ident">
        <div class="forja">Forja RPG · Ficha de Personagem</div>
        <h1>{p['nome']}</h1>
        <div class="runas-nome">{runas(p['nome'])}</div>
        <div class="alcunha">“{p['titulo']}”</div>
        <div class="linha-classe">{p['anc']} · {p['classe']} · Nível {p['nivel']}</div>
        <dl class="fatos">
          <div><dt>Antecedente</dt><dd>{p['antecedente']}</dd></div>
          <div><dt>Tendência</dt><dd>{p['tendencia']}</dd></div>
          <div><dt>Atributo principal</dt><dd>{p['principal']}</dd></div>
          <div><dt>Divindade</dt><dd>{p['divindade']}</dd></div>
          <div><dt>Jogador</dt><dd>{JOGADOR}</dd></div>
          <div><dt>XP</dt><dd><span class="branco"></span> / {p['xp_proximo']}</dd></div>
        </dl>
      </div>
      {f'<div class="retrato arte"><img src="{retrato}" alt=""></div>' if retrato else f"""<div class="retrato">
        <svg viewBox="0 0 100 100" class="retrato-aro">
          {escudo(50, 50, 49.5, gomos=8, boss=False, tamanho_aro=9)}
          <circle cx="50" cy="50" r="21" fill="#8d9196" stroke="{TINTA}" stroke-width="1.6"/>
          <circle cx="50" cy="50" r="17.5" fill="var(--papel-claro)" stroke="{TINTA}" stroke-width="0.6"/>
          <text x="50" y="50" text-anchor="middle" dominant-baseline="central"
            style="font-family:'Noto Sans Runic';font-size:24px;fill:{TINTA}">ᚺ</text>
        </svg>
      </div>"""}
    </header>

    <div class="atrs">{atrs}</div>

    <div class="vitais">
      <div class="vital pv"><div class="v-rot">Pontos de Vida</div>
        <div class="pv-linha"><div><span class="v-grande">{p['pv']}</span><small>máximo</small></div>
        <div class="pv-atual"><span class="branco grande"></span><small>atuais</small></div></div></div>
      <div class="vital"><div class="v-rot">CA</div><span class="v-grande">{p['ca']}</span><small>Gibão + escudo</small></div>
      <div class="vital mana"><div class="v-rot">Mana</div><span class="v-grande">{p['mana']}</span>
        <div class="pips">{pips(p['mana'])}</div><small>extra máx. {p['mana_extra']}</small></div>
      <div class="vital"><div class="v-rot">Sanidade</div><span class="v-grande">{p['sanidade']}</span><small>atual <span class="branco peq"></span></small></div>
      <div class="vital"><div class="v-rot">CD</div><span class="v-grande">{p['cd']}</span><small>habilidades</small></div>
      <div class="vital"><div class="v-rot">Movimento</div><span class="v-grande">{p['mov']}</span><small>casas</small></div>
    </div>

    {secao('Armas e Ataques', f"""<table class="ataques"><thead><tr><th>Ataque</th><th>Bônus</th><th>Dano</th>
      <th>Alcance</th><th>Notas</th></tr></thead><tbody>{ataques}
      {'<tr class="vazio"><td></td><td></td><td></td><td></td><td></td></tr>' * 1}</tbody></table>""")}

    {secao('Habilidades', f'<div class="habs">{habs}</div>')}

    {secao('Deuses Antigos', f"""<p class="intro">Ao terminar um descanso, escolha o favor de um deles.
      Vale até o próximo descanso. Não conta como divindade.</p><div class="deuses">{deuses}</div>
      <div class="sorte">Ficha de sorte: <span class="moeda"></span></div>""", 'deuses-sec')}

    <div class="rodape-mar">
      <div class="vocacao"><b>Vocação: Marujo.</b> Vantagem em testes para navegar, pilotar e manobrar barcos, e para nadar.</div>
      <svg viewBox="0 0 178 9" class="mar">{ondas(0, 178, 2.5, amp=1.6, passo=7, linhas=3, gap=2.2)}</svg>
    </div>
  </div>
</div>'''


def pagina2():
    p = P
    tracos = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in TRACOS)
    linhas_carga = []
    n = 0
    for item, esp in CARGA:
        for k in range(esp):
            n += 1
            linhas_carga.append(f'<li><span class="nº">{n}</span>{item if k == 0 else "<i>(cont.)</i>"}</li>')
    while n < p['espacos']:
        n += 1
        linhas_carga.append(f'<li><span class="nº">{n}</span></li>')
    usados = ''.join(f'<li><b>{a}</b> <span class="cinza">({b})</span></li>' for a, b in EQUIP_USADO)
    exaustao = ''.join(f'<span class="exa"><span class="caixa"></span><small>{i} {t}</small></span>' for i, t in
                       enumerate(['testes', 'movimento', 'ataques', 'vida', 'imóvel', 'morte'], 1))
    return f'''
<div class="pagina">
  {moldura(runas('Pelos Deuses Antigos Uma Morte Corajosa Pelos Deuses Antigos'), 2)}
  <div class="conteudo">
    <div class="colunas">
      <div class="col">
        {secao('Traços de Anão', f'<div class="tracos">{tracos}</div>')}
        {secao('Antecedente', f"<p><b>{p['antecedente']}.</b> {p['antecedente_txt']}</p>")}
        {secao('Idiomas', '<p>Língua do seu povo (anão) e mais 1 (Int +1).</p><div class="linhas l2"></div>')}
        {secao('Equipamento', f"""<p class="peq-t">Em uso (sem ocupar carga):</p><ul class="usados">{usados}
           <li><span class="branco largo"></span></li></ul>
           <p class="peq-t">Carga: {p['espacos']} espaços (For +2, Con +4, mochila +5).</p>
           <ol class="carga">{''.join(linhas_carga)}</ol>
           <p class="kit"><i>Kit:</i> {KIT}.</p>
           <div class="ouro"><span>Ouro</span><span class="branco largo"></span><span>po</span></div>""")}
        {secao('Saque e Tesouros', '<div class="linhas encher"></div>', 'cresce')}
      </div>
      <div class="col">
        {secao('Em Jogo', f"""
          <div class="jogo-linha"><b>Inspiração</b><span class="moedas">{pips(5, 'moeda')}</span></div>
          <p class="peq">Começa cada sessão com 1.</p>
          <div class="jogo-linha"><b>Exaustão</b></div><div class="exas">{exaustao}</div>
          <p class="peq">Ganhe 1 ao cair a 0 PV. Cada descanso longo remove 1.</p>
          <div class="jogo-linha"><b>Morrendo</b><span>{''.join('<span class="caixa"></span>' for _ in range(p['morrendo']))}</span></div>
          <p class="peq">Com 0 PV, você morre em {p['morrendo']} rodadas (mod. de Con).</p>
          <div class="jogo-linha"><b>Descanso</b></div>
          <p class="peq">Longo: toda a Mana. Curto (1 vez por dia): metade da Mana máxima.</p>
          <div class="condicoes">{''.join(f'<span><span class="caixa"></span>{c}</span>' for c in
              ['Amedrontado', 'Atordoado', 'Caído', 'Cego', 'Enfeitiçado', 'Lento', 'Paralisado', 'Surdo'])}</div>
        """)}
        {secao('Subir de Nível', f"""<p class="peq">Ao chegar a {p['xp_proximo']} XP: +1d8 PV (com vantagem; se tirar 1, role de novo)
          +1 (Robusto). +3 de Mana máxima. 1 avanço: nova habilidade, melhoria, +1 dado, atributos, vigor ou treino.</p>""")}
        {secao('Saga de Harbek', '<p class="peq">De onde vem, quem deixou para trás, o que jurou aos Deuses Antigos.</p><div class="linhas encher"></div>', 'cresce')}
      </div>
    </div>
    <div class="rodape-barco">
      <svg viewBox="0 -3 160 52" class="barco">{ondas(0, 160, 39, amp=1.8, passo=8, linhas=3, gap=2.4)}{drakkar(80, 38.5, 0.95)}</svg>
    </div>
  </div>
</div>'''


CSS = r'''
@import url("https://fonts.googleapis.com/css2?family=Metamorphous&family=IM+Fell+English+SC&family=EB+Garamond:ital,wght@0,400;0,600;0,700;1,400&family=Noto+Sans+Runic&display=swap");
@page { size: A4; margin: 0; }
:root { --papel: #ffffff; --papel-claro: #ffffff; --faixa: #ffffff; --tinta: #1d1a16; --azul: #2c5577; --ouro: #b07d22; --linha: #bdbdbd; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; padding: 0; }
body { font-family: "EB Garamond", Georgia, serif; color: var(--tinta); font-size: 9.4pt; line-height: 1.22; }
.pagina { width: 210mm; height: 297mm; position: relative; overflow: hidden; page-break-after: always;
  background: var(--papel); }
.moldura { position: absolute; inset: 0; width: 210mm; height: 297mm; }
.conteudo { position: absolute; left: 16mm; right: 16mm; top: 15.5mm; bottom: 15.5mm; display: flex; flex-direction: column; }
h1, h2, .forja, .v-rot, .atr-nome, th, .hab-nome, .deus-nome, dt, .tipo, .jogo-linha b, .ouro span:first-child, .peq-t {
  font-family: "IM Fell English SC", "EB Garamond", serif; }
p { margin: 0 0 1.2mm; }

/* cabeçalho */
.cabeca { display: flex; gap: 5mm; align-items: center; }
.cabeca .ident { align-self: center; }
.ident { flex: 1; }
.forja { font-size: 8pt; letter-spacing: .14em; color: var(--azul); }
h1 { font-family: "Metamorphous", serif; font-size: 40pt; line-height: .95; margin: .5mm 0 0; letter-spacing: .02em; }
.runas-nome { font-family: "Noto Sans Runic"; font-size: 12pt; color: var(--ouro); letter-spacing: .35em; margin-top: .5mm; }
.alcunha { font-family: "Metamorphous", serif; font-size: 14pt; color: var(--azul); margin-top: .8mm; }
.linha-classe { font-style: italic; font-size: 11pt; margin-top: .5mm; }
.fatos { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.4mm 4mm; margin: 2.6mm 0 0; }
.fatos div { border-bottom: .3mm solid var(--tinta); padding-bottom: .4mm; }
dt { font-size: 7pt; color: var(--azul); letter-spacing: .05em; }
dd { margin: 0; font-weight: 600; font-size: 10pt; }
.branco { display: inline-block; width: 9mm; border-bottom: .3mm dotted var(--tinta); height: 3.5mm; vertical-align: bottom; }
.branco.grande { width: 13mm; height: 8mm; }
.branco.peq { width: 6mm; height: 3mm; }
.branco.largo { width: 28mm; }
.retrato { width: 60mm; height: 60mm; flex: none; }
.retrato-aro { width: 100%; height: 100%; }
.retrato.arte { width: 52mm; height: 69.6mm; margin: -1mm -1mm 0 0; }
.retrato.arte img { width: 100%; height: 100%; object-fit: contain; display: block; }

/* atributos */
.atrs { display: flex; justify-content: space-between; margin: 3.5mm 0 2.5mm; }
.atr { position: relative; width: 27mm; height: 27mm; text-align: center; }
.esc-svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.atr-nome { position: relative; padding-top: 4.4mm; font-size: 7pt; letter-spacing: .02em; color: var(--azul); }
.atr-valor { position: relative; font-family: "Metamorphous", serif; font-size: 22pt; line-height: 1; margin-top: .3mm; }
.atr-mod { position: relative; display: inline-block; margin-top: .4mm; font-weight: 700; font-size: 10pt; padding: 0 2.6mm;
  background: var(--tinta); color: #fbf6ea; border-radius: 1.4mm; }

/* vitais */
.vitais { display: grid; grid-template-columns: 1.7fr 1fr 1.45fr 1fr 1fr 1fr; gap: 2mm; margin-bottom: 1mm; }
.vital { border: .5mm solid var(--tinta); outline: .25mm solid var(--tinta); outline-offset: .6mm; background: var(--papel-claro);
  text-align: center; padding: 1mm 1mm 1.2mm; border-radius: 1mm; display: flex; flex-direction: column; align-items: center; justify-content: flex-start; }
.v-rot { font-size: 8pt; color: var(--azul); letter-spacing: .04em; }
.v-grande { font-family: "Metamorphous", serif; font-size: 20pt; line-height: 1.05; }
.vital small { font-size: 7pt; font-style: italic; }
.pv-linha { display: flex; gap: 3mm; align-items: flex-end; justify-content: center; }
.pv-linha > div { display: flex; flex-direction: column; align-items: center; }
.pips { display: flex; gap: .9mm; margin: 1.6mm 0 .8mm; }
.pip { width: 2.6mm; height: 2.6mm; border: .3mm solid var(--tinta); transform: rotate(45deg); background: var(--papel-claro); }

/* seções */
.sec { margin-top: 2.6mm; }
.sec h2 { font-family: "Metamorphous", serif; font-size: 12.5pt; font-weight: 400; margin: 0 0 1.4mm; color: var(--tinta);
  display: flex; align-items: center; gap: 2mm; }
.sec h2::after { content: ""; flex: 1; height: .9mm; border-top: .45mm solid var(--tinta); border-bottom: .2mm solid var(--tinta); order: 1; }
.sec h2 .rn { font-family: "Noto Sans Runic"; color: var(--ouro); font-size: 9pt; }
.sec h2 .rn:last-child { order: 2; }

table.ataques { width: 100%; border-collapse: collapse; }
.ataques th { font-size: 7.5pt; text-align: left; color: var(--azul); border-bottom: .45mm solid var(--tinta); padding: .4mm 1.5mm; }
.ataques td { padding: 1mm 1.5mm; border-bottom: .2mm solid var(--linha); vertical-align: middle; }
.ataques tbody tr:nth-child(odd) td { background: rgba(44,85,119,.06); }
.ataques .tipo { display: block; font-size: 7pt; color: var(--azul); }
.ataques .num { text-align: center; font-family: "Metamorphous", serif; font-size: 12pt; white-space: nowrap; }
.ataques .dano { font-size: 11pt; }
.ataques .nota { font-size: 8.3pt; font-style: italic; }
.ataques tr.vazio td { height: 6mm; }
.ataques th:nth-child(2), .ataques th:nth-child(3) { text-align: center; }

.habs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2.5mm; }
.hab { border: .4mm solid var(--tinta); background: var(--papel-claro); border-radius: 1mm; padding: 1.4mm 2mm 1mm; position: relative; }
.hab::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 1mm; background: var(--azul); }
.hab-topo { display: flex; justify-content: space-between; align-items: flex-start; gap: 1mm; margin-top: .6mm; }
.hab-nome { font-size: 10.5pt; font-weight: 700; line-height: 1.05; }
.hab-custo { flex: none; width: 9mm; height: 9mm; transform: rotate(45deg); border: .45mm solid var(--tinta); background: var(--ouro);
  display: flex; align-items: center; justify-content: center; margin: .8mm .8mm 0 0; }
.hab-custo b, .hab-custo small { transform: rotate(-45deg); }
.hab-custo b { font-family: "Metamorphous"; font-size: 12pt; color: #fff; }
.hab-custo small { display: none; }
.hab-tipo { font-size: 7.5pt; font-style: italic; color: var(--azul); margin: -.6mm 0 .6mm; }
.hab p { font-size: 8.8pt; }

.deuses-sec .intro { font-size: 8.6pt; font-style: italic; }
.deuses { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2.5mm; }
.deus { display: flex; gap: 1.8mm; align-items: flex-start; }
.deus-runa { flex: none; width: 8.5mm; height: 8.5mm; border-radius: 50%; border: .45mm solid var(--tinta); background: var(--azul); color: #fbf6ea;
  font-family: "Noto Sans Runic"; font-size: 13pt; display: flex; align-items: center; justify-content: center; }
.deus-nome { font-size: 9.5pt; font-weight: 700; display: flex; align-items: center; gap: 1.2mm; }
.deus p { font-size: 8.6pt; }
.caixa { display: inline-block; width: 3mm; height: 3mm; border: .3mm solid var(--tinta); background: var(--papel-claro); flex: none; vertical-align: -.4mm; margin-right: .8mm; }
.sorte { margin-top: .6mm; font-size: 9pt; font-weight: 600; display: flex; align-items: center; gap: 1.5mm; }
.moeda { display: inline-block; width: 5mm; height: 5mm; border-radius: 50%; border: .4mm solid var(--tinta); outline: .2mm solid var(--ouro);
  outline-offset: .4mm; background: var(--papel-claro); margin-right: 1.4mm; }
.rodape-mar { margin-top: auto; }
.mar { width: 100%; height: 9mm; display: block; margin-top: 1.5mm; }
.vocacao { border-top: .3mm solid var(--tinta); border-bottom: .3mm solid var(--tinta); padding: 1.4mm 2mm;
  font-size: 9.2pt; text-align: center; }

/* página 2 */
.colunas { display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; flex: 1; min-height: 0; }
.col { display: flex; flex-direction: column; min-height: 0; }
.sec.cresce { flex: 1; display: flex; flex-direction: column; min-height: 0; }
.linhas.encher { flex: 1; min-height: 12mm; }
.exas { display: grid; grid-template-columns: repeat(3, 1fr); gap: .8mm 2mm; margin-top: .8mm; }
.exa { margin-left: 0 !important; display: flex; align-items: center; }
.exa small { font-size: 8.2pt; }
.col > .sec:first-child { margin-top: 0; }
.tracos p { font-size: 9pt; }
.peq-t { font-size: 8pt; color: var(--azul); margin: 1mm 0 .6mm; }
.usados { list-style: none; padding: 0; margin: 0 0 1mm; }
.usados li { padding: .5mm 0; border-bottom: .2mm solid var(--linha); }
.cinza { font-style: italic; font-size: 8.4pt; }
ol.carga { list-style: none; padding: 0; margin: 0; columns: 1; }
.carga li { height: 5.6mm; border-bottom: .2mm solid var(--linha); display: flex; align-items: flex-end; gap: 2mm; padding-bottom: .4mm; }
.nº { width: 4mm; font-size: 7.5pt; color: var(--azul); text-align: right; }
.kit { font-size: 8.2pt; margin-top: 1mm; }
.ouro { display: flex; align-items: flex-end; gap: 2mm; margin-top: 1.5mm; font-weight: 600; }
.linhas { background-image: repeating-linear-gradient(to bottom, transparent 0, transparent 5.6mm, var(--linha) 5.6mm, var(--linha) 5.8mm); }
.linhas.l2 { height: 11.6mm; }
.linhas.l10 { height: 64mm; }
.jogo-linha { display: flex; justify-content: space-between; align-items: center; margin-top: 1.4mm; }
.jogo-linha b { font-size: 10pt; }
.moedas { display: flex; }
.exa { font-size: 8pt; margin-left: 1.4mm; }
.peq { font-size: 8.4pt; font-style: italic; margin: .3mm 0 0; }
.condicoes { display: grid; grid-template-columns: 1fr 1fr; gap: 1mm 3mm; margin-top: 2mm; font-size: 9pt; }
.rodape-barco { margin-top: auto; text-align: center; }
.barco { width: 140mm; height: 40mm; }
'''


def html(retrato):
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Harbek</title>
<style>{CSS}</style></head><body>{pagina1(retrato)}{pagina2()}</body></html>'''


def achar_retrato():
    for nome in ('retrato.png', 'retrato.webp', 'retrato.jpg'):
        if (AQUI / nome).exists():
            return nome
    return None  # sem retrato: escudo pintado com a runa do nome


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
    arq = AQUI / 'ficha-harbek.html'
    arq.write_text(html(retrato), encoding='utf-8')
    pdf = AQUI / 'ficha-harbek.pdf'
    imprimir(chrome, arq, pdf)
    print(pdf)
    sys.path.insert(0, str(AQUI.parent))
    from publicar import publicar
    print(publicar(html(retrato), AQUI, 'harbek', P['nivel'], JOGADOR, chrome, imprimir, retrato))


if __name__ == '__main__':
    main()
