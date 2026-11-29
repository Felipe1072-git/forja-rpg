"""Ficha personalizada do Otto Dedo-Duro (Sacerdote humano de Woltander, nível 1).

Gera ficha-otto.html e imprime ficha-otto.pdf com o Chrome headless.
Tema: templário do sol nascente. Fundo branco; a cor fica nos detalhes (ouro do sol
e carmim do templário).

Retrato: usa retrato.png/.webp/.jpg desta pasta se existir (recortado no escudo);
senão, o símbolo de Woltander.
Rode: python fichas/personalizadas/otto/gerar.py
"""
import json as _json
import math
import os
import re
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

_J = AQUI.parent / 'jogadores.json'  # fora do git: o repositório é público
JOGADOR = _json.loads(_J.read_text(encoding='utf-8')).get('otto', '') if _J.exists() else ''

# ------------------------------------------------------------ dados

# Atributos do Funil (14, 14, 12, 8, 9, 12) + Ambicioso (Humano): avanço Atributos, +2 em Sabedoria.
P = {
    'nome': 'Otto', 'alcunha': 'Dedo-Duro', 'titulo': 'Templário', 'jogador': JOGADOR,
    'anc': 'Humano', 'classe': 'Sacerdote', 'nivel': 1,
    'antecedente': 'Trombadinha',
    'antecedente_txt': 'Vantagem para se orientar e circular pela cidade.',
    'tendencia': 'Bem · Ordem',
    'principal': 'Sabedoria',
    'divindade': 'Woltander',
    'atr': [('Força', 14, '+2'), ('Destreza', 14, '+2'), ('Constituição', 12, '+1'),
            ('Inteligência', 8, '−1'), ('Sabedoria', 11, '+0'), ('Carisma', 12, '+1')],
    # PV 12: 8 do nível 0 (7 no dado + 1 de Con) + 4 no d8 do nível 1 (informado pelo Mestre).
    'pv': 12, 'ca': 18, 'mana': 3, 'mana_extra': 1, 'sanidade': 10, 'cd': 10, 'divino': '+0',
    'mov': 6, 'morrendo': 1, 'xp_proximo': 10, 'espacos': 8, 'ouro': 44,
}

ATAQUES = [
    # nome, tipo, bônus, dano, alcance, nota
    ('Martelo de guerra', 'corpo a corpo · Força', '+2', '1d8 + 2', 'Adjacente',
     'Contusão. Com as duas mãos (sem o escudo): 1d10 + 2.'),
    ('Besta leve', 'à distância · Destreza', '+2', '1d6 + 2', 'Longe',
     'Perfurante. Duas mãos: largue o escudo. Gasta virote. Recarregar: abra mão do movimento.'),
]

# nome, custo, tempo, efeito, melhorias
PRECES = [
    ('Palavra de Cura', '2', 'Ação · aliado até perto',
     'Ele cura <b>1d8 PV</b>.', '+1d8 por +1 de Mana',
     [('Rápida', 'vira movimento.'),
      ('Consolo', 'também recupera 1d4 de Sanidade e remove uma condição leve.'),
      ('Coro', 'mais um aliado até perto também cura (+1 alvo por +1 de Mana).')]),
    ('Escudo da Fé', '2', 'Ação · aliado até perto ou você',
     '<b>+1 de CA</b> por 10 rodadas.', None,
     [('Muralha', '+2 de CA em vez de +1.'),
      ('Rápido', 'vira movimento.'),
      ('Dois escudos', 'mais um aliado até perto (+1 alvo por +1 de Mana).')]),
    ('Orientação', '1', 'Ação · aliado até perto',
     'Ele ganha <b>vantagem</b> no próximo teste.', None,
     [('Reação', 'use como reação antes do teste.'),
      ('Dois aliados', 'mais um aliado até perto (+1 alvo por +1 de Mana).'),
      ('Presságio', 'antes de uma decisão, pergunte ao Mestre se o caminho é bom ou ruim.')]),
]

SEMPRE = [
    ('Mãos de Fé (vocação)', 'Você estabiliza um aliado morrendo sem precisar de teste.'),
    ('Aptidão mágica', 'Você usa pergaminhos sem teste.'),
    ('Domínio da Luz', 'Vantagem em testes para perceber o escondido e para resistir a cegueira.'),
    ('Determinação', 'Comece cada sessão com 1 Inspiração a mais (2 no total).'),
]

# Woltander: deus da campanha Aethelgard (docs/campanhas/aethelgard.md). Não está no gerador.
WOLTANDER = [
    ('Vínculo', 'Devoção.'),
    ('Bênção menor', 'Sua arma brilha como uma tocha quando você quiser.'),
    ('Sagrados', 'A espada, a águia e o nascer do sol.'),
]
RESPONSABILIDADES = ['Nunca minta a uma autoridade justa.', 'Abrigue quem pedir.']
WOLTANDER_DEPOIS = [
    ('5', 'Arma Sagrada', 'Bênção maior. Custo 2, pessoal, 10 rodadas: seus ataques com arma causam +1d6 radiante.'),
    ('9', 'Exílio', 'Milagre. Até três criaturas de outro plano até perto, resistência (Carisma): voltam '
                    'para o plano de origem. Custo 9, ou 1× por descanso longo sem Mana.'),
]
SIMBOLO = AQUI.parents[2] / 'docs' / 'assets' / 'images' / 'aethelgard' / 'woltander.svg'

TRACOS = [
    ('Tamanho', 'Médio.'),
    ('Ambicioso', 'Já usado: no nível 1, o avanço Atributos (+2 em Sabedoria).'),
    ('Determinação', '+1 Inspiração no começo de cada sessão.'),
]

EQUIP_USADO = [
    ('Martelo de guerra', '1d8, contusão, versátil 1d10'),
    ('Cota de talas', 'pesada, CA 15, Força 13; desvantagem em furtividade e natação'),
    ('Escudo de torre', '+3 de CA, Força 13, ocupa uma mão; desvantagem em furtividade'),
]
CARGA = [('Kit de exploração', 2), ('Besta leve', 1), ('Virotes (20)', 1)]
KIT = 'mochila, pederneira, 5 tochas, 3 rações, corda de 15 m, gancho de escalada, 10 cravos de ferro'

# ------------------------------------------------------------ desenhos

OURO = '#b8862b'
CARMIM = '#8f2d2a'
TINTA = '#1d1a16'
BRANCO = '#ffffff'


def escudo(x0, y0, x1, y1):
    """Escudo heráldico: topo reto, lados retos até a metade, ponta embaixo."""
    w = x1 - x0
    cx = (x0 + x1) / 2
    h = y1 - y0
    m = y0 + h * 0.42
    return (f'M{x0:.2f},{y0:.2f} L{x1:.2f},{y0:.2f} L{x1:.2f},{m:.2f} '
            f'C{x1:.2f},{y0 + h * .74:.2f} {cx + w * .2:.2f},{y0 + h * .9:.2f} {cx:.2f},{y1:.2f} '
            f'C{cx - w * .2:.2f},{y0 + h * .9:.2f} {x0:.2f},{y0 + h * .74:.2f} {x0:.2f},{m:.2f} Z')


def sol(cx, cy, r, raios=12, cor=OURO, traco=TINTA, tw=0.3, comp=0.75):
    """Sol pequeno: disco com raios em ponta."""
    g = []
    for i in range(raios):
        a = 2 * math.pi * i / raios
        r2 = r * (1 + comp * (1 if i % 2 == 0 else 0.6))
        a1, a2 = a - math.pi / raios * .55, a + math.pi / raios * .55
        g.append(f'<polygon points="{cx + r * 1.05 * math.cos(a1):.2f},{cy + r * 1.05 * math.sin(a1):.2f} '
                 f'{cx + r2 * math.cos(a):.2f},{cy + r2 * math.sin(a):.2f} '
                 f'{cx + r * 1.05 * math.cos(a2):.2f},{cy + r * 1.05 * math.sin(a2):.2f}" fill="{cor}"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{cor}" stroke="{traco}" stroke-width="{tw}"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r * .45:.2f}" fill="{BRANCO}" stroke="{traco}" stroke-width="{tw * .7:.2f}"/>')
    return ''.join(g)


def losango(cx, cy, r, cor):
    return f'<polygon points="{cx},{cy - r} {cx + r * .6},{cy} {cx},{cy + r} {cx - r * .6},{cy}" fill="{cor}"/>'


def faixa(x0, x1, y, passo=7.0):
    """Fio fino com losangos de ouro alternados com pontos: corre entre os dois fios da moldura."""
    out = [f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{TINTA}" stroke-width="0.18"/>']
    n = int((x1 - x0) / passo)
    pad = (x1 - x0 - n * passo) / 2
    for k in range(n + 1):
        x = x0 + pad + k * passo
        out.append(losango(x, y, 1.3, OURO) if k % 2 == 0 else
                   f'<circle cx="{x:.2f}" cy="{y}" r="0.45" fill="{CARMIM}"/>')
    return ''.join(out)


def moldura():
    """Moldura A4 (mm): fio duplo com faixa de losangos, sóis nos cantos e o símbolo no alto."""
    W, H = 210, 297
    o, i = 6.5, 12.5
    m = (o + i) / 2
    s = [f'<svg class="moldura" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">']
    s.append(f'<rect x="{o}" y="{o}" width="{W - 2 * o}" height="{H - 2 * o}" fill="none" stroke="{TINTA}" stroke-width="0.9"/>')
    s.append(f'<rect x="{o + 1}" y="{o + 1}" width="{W - 2 * o - 2}" height="{H - 2 * o - 2}" fill="none" stroke="{OURO}" stroke-width="0.3"/>')
    s.append(f'<rect x="{i}" y="{i}" width="{W - 2 * i}" height="{H - 2 * i}" fill="none" stroke="{TINTA}" stroke-width="0.45"/>')
    s.append(faixa(16, W / 2 - 13, m))
    s.append(faixa(W / 2 + 13, W - 16, m))
    s.append(faixa(16, W / 2 - 9, H - m))
    s.append(faixa(W / 2 + 9, W - 16, H - m))
    for x in (m, W - m):
        s.append(f'<g transform="rotate(90 {x} 16)">{faixa(x, x + H / 2 - 16 - 9, 16)}</g>')
        s.append(f'<g transform="rotate(90 {x} {H / 2 + 9})">{faixa(x, x + H / 2 - 16 - 9, H / 2 + 9)}</g>')
    for cx, cy in ((m, m), (W - m, m), (m, H - m), (W - m, H - m)):
        s.append(f'<circle cx="{cx}" cy="{cy}" r="5.6" fill="{BRANCO}"/>')
        s.append(sol(cx, cy, 2.2, raios=12, comp=.85))
    # alto: o sol nascendo atrás do horizonte; embaixo e dos lados, um losango carmim
    cx = W / 2
    k = 0.072
    s.append(f'<rect x="{cx - 9}" y="{m - 7}" width="18" height="11" fill="{BRANCO}"/>')
    s.append(f'<g transform="translate({cx - 100 * k:.2f} {m - 128 * k:.2f}) scale({k})">{simbolo_interno()}</g>')
    s.append(f'<rect x="{cx - 8}" y="{H - m - 3}" width="16" height="6" fill="{BRANCO}"/>')
    s.append(f'<path d="{escudo(cx - 2.6, H - m - 2.8, cx + 2.6, H - m + 3.2)}" fill="{CARMIM}" stroke="{TINTA}" stroke-width=".3"/>')
    for k in (-1, 1):
        s.append(losango(cx + k * 5.5, H - m, 1.3, OURO))
    for x in (m, W - m):
        cy = H / 2
        s.append(f'<rect x="{x - 3}" y="{cy - 8}" width="6" height="16" fill="{BRANCO}"/>')
        s.append(sol(x, cy, 1.6, raios=8, comp=1.0))
    s.append('</svg>')
    return ''.join(s)


def simbolo_svg(classe='simbolo'):
    """O símbolo do livro, com o sol em ouro."""
    svg = SIMBOLO.read_text(encoding='utf-8')
    svg = re.sub(r'<title>.*?</title>', '', svg)
    svg = svg.replace(' width="400" height="400"', f' class="{classe}"')
    return svg.replace('<g fill="#000">', f'<g fill="{OURO}">', 1)


def simbolo_interno():
    """O miolo do símbolo (sem a tag <svg>), para encaixar dentro de outro SVG (viewBox 200)."""
    svg = simbolo_svg()
    return re.sub(r'^<svg[^>]*>|</svg>\s*$', '', svg.strip())


# ------------------------------------------------------------ html

def pips(n, classe='pip'):
    return ''.join(f'<span class="{classe}"></span>' for _ in range(n))


def caixas(n):
    return ''.join('<span class="caixa"></span>' for _ in range(n))


def sol_h2():
    return f'<svg viewBox="-5 -5 10 10">{sol(0, 0, 2, raios=8, comp=1.1, tw=.25)}</svg>'


def secao(titulo, corpo, classe=''):
    return (f'<section class="sec {classe}"><h2><span class="st">{sol_h2()}</span>{titulo}</h2>'
            f'{corpo}</section>')


def cartao_atributo(nome, valor, mod, principal):
    cor = CARMIM if principal else TINTA
    svg = (f'<svg viewBox="0 0 40 48" class="esc-svg" preserveAspectRatio="none">'
           f'<path d="{escudo(1, 1, 39, 47)}" fill="{BRANCO}" stroke="{cor}" stroke-width="{1.6 if principal else 1.2}"/>'
           f'<path d="{escudo(3.4, 3.4, 36.6, 43.2)}" fill="none" stroke="{OURO}" stroke-width=".45"/>'
           f'<rect x="3.4" y="3.4" width="33.2" height="8.4" fill="{cor}"/></svg>')
    tag = '<div class="principal">principal</div>' if principal else ''
    return (f'<div class="atr{" princ" if principal else ""}">{svg}<div class="atr-nome">{nome}</div>'
            f'<div class="atr-valor">{valor}</div><div class="atr-mod">{mod}</div>{tag}</div>')


def retrato_html(retrato):
    borda = (f'<path d="{escudo(1.5, 1.5, 98.5, 118.5)}" fill="none" stroke="{TINTA}" stroke-width="1.6"/>'
             f'<path d="{escudo(5, 5, 95, 113.5)}" fill="none" stroke="{OURO}" stroke-width=".7"/>')
    if retrato:
        miolo = (f'<defs><clipPath id="corte"><path d="{escudo(1.5, 1.5, 98.5, 118.5)}"/></clipPath></defs>'
                 f'<image href="{retrato}" x="0" y="0" width="100" height="120" preserveAspectRatio="xMidYMin slice" '
                 f'clip-path="url(#corte)"/>')
    else:
        miolo = (f'<path d="{escudo(1.5, 1.5, 98.5, 118.5)}" fill="{BRANCO}"/>'
                 f'<g transform="translate(14 22) scale(0.36)">{simbolo_interno()}</g>'
                 f'<text x="50" y="100" text-anchor="middle" class="sem-retrato">retrato</text>')
    return f'<div class="retrato"><svg viewBox="0 0 100 120">{miolo}{borda}</svg></div>'


def pagina1(retrato):
    p = P
    atrs = ''.join(cartao_atributo(n, v, m, n == p['principal']) for n, v, m in p['atr'])
    ataques = ''.join(
        f'<tr><td><b>{n}</b><span class="tipo">{t}</span></td><td class="num">{b}</td>'
        f'<td class="num dano">{d}</td><td>{a}</td><td class="nota">{nt}</td></tr>'
        for n, t, b, d, a, nt in ATAQUES)
    preces = ''.join(
        f'<div class="prece"><div class="prece-topo"><span class="prece-nome">{n}</span>'
        f'<span class="custo"><b>{c}</b></span></div>'
        f'<div class="prece-tipo">{t}</div><p>{e}</p>'
        + (f'<p class="esc">Escalonamento: {esc}.</p>' if esc else '')
        + '<div class="mels"><div class="mels-rot">Melhorias · +1 no custo cada</div>'
        + ''.join(f'<p class="mel"><span class="caixa"></span><span><b>{a}:</b> {b}</span></p>' for a, b in mels)
        + '</div></div>'
        for n, c, t, e, esc, mels in PRECES)
    sempre = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in SEMPRE)
    return f'''
<div class="pagina">
  {moldura()}
  <div class="conteudo">
    <header class="cabeca">
      {retrato_html(retrato)}
      <div class="ident">
        <div class="forja">Forja RPG · Ficha de Personagem</div>
        <h1>{p['nome']}</h1>
        <div class="alcunha">{p['alcunha']}</div>
        <div class="linha-classe">{p['titulo']} de Woltander · {p['anc']} · {p['classe']} · Nível {p['nivel']}</div>
        <dl class="fatos">
          <div><dt>Antecedente</dt><dd>{p['antecedente']}</dd></div>
          <div><dt>Tendência</dt><dd>{p['tendencia']}</dd></div>
          <div><dt>Atributo principal</dt><dd>{p['principal']}</dd></div>
          <div><dt>Divindade</dt><dd>{p['divindade']}</dd></div>
          <div><dt>Jogador</dt><dd>{p['jogador']}</dd></div>
          <div><dt>XP</dt><dd><span class="branco"></span> / {p['xp_proximo']}</dd></div>
        </dl>
        <div class="juramento"><span class="j-rot">Juramento</span>
          {' '.join(f'<span class="j-item">{r}</span>' for r in RESPONSABILIDADES)}</div>
      </div>
    </header>

    <div class="atrs">{atrs}</div>

    <div class="vitais">
      <div class="vital pv"><div class="v-rot">Pontos de Vida</div>
        <div class="pv-linha"><div><span class="v-grande">{p['pv']}</span><small>máximo</small></div>
        <div class="pv-atual"><span class="branco grande"></span><small>atuais</small></div></div></div>
      <div class="vital"><div class="v-rot">CA</div><span class="v-grande">{p['ca']}</span><small>talas + torre</small></div>
      <div class="vital mana"><div class="v-rot">Mana</div><span class="v-grande">{p['mana']}</span>
        <div class="pips">{pips(p['mana'])}</div><small>extra máx. {p['mana_extra']}</small></div>
      <div class="vital"><div class="v-rot">Sanidade</div><span class="v-grande">{p['sanidade']}</span><small>atual <span class="branco peq"></span></small></div>
      <div class="vital"><div class="v-rot">CD</div><span class="v-grande">{p['cd']}</span><small>das preces</small></div>
      <div class="vital"><div class="v-rot">Movimento</div><span class="v-grande">{p['mov']}</span><small>casas</small></div>
    </div>

    {secao('Armas e Ataques', f"""<table class="ataques"><thead><tr><th>Ataque</th><th>Bônus</th><th>Dano</th>
      <th>Alcance</th><th>Notas</th></tr></thead><tbody>{ataques}</tbody></table>""")}

    {secao('Preces', f"""<p class="intro">Magia divina: só funciona enquanto você tiver o favor de Woltander.
      Gaste a Mana do custo. Dano das preces: radiante. Ataque divino: d20 {p['divino']}.</p>
      <div class="preces">{preces}</div>""")}

    {secao('Sempre com Você', f'<div class="sempre">{sempre}</div>')}

    <div class="rodape-nota"><b>Quebrou o juramento?</b> Você perde as preces e a bênção, e sua Sanidade máxima cai 2,
      até cumprir a penitência que o Mestre der.</div>
  </div>
</div>'''


def pagina2():
    p = P
    tracos = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in TRACOS)
    woltander = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in WOLTANDER)
    depois = ''.join(f'<li><span class="nv">{n}</span><span><b>{t}.</b> <span class="cinza">{d}</span></span></li>'
                     for n, t, d in WOLTANDER_DEPOIS)
    usados = ''.join(f'<li><b>{a}</b> <span class="cinza">({b})</span></li>' for a, b in EQUIP_USADO)
    linhas, k = [], 1
    for item, esp in CARGA:
        for j in range(esp):
            linhas.append(f'<li><span class="nº">{k}</span><span>{"<b>" + item + "</b>" if j == 0 else "<span class=cinza>kit (2º espaço)</span>"}</span></li>')
            k += 1
    while k <= p['espacos']:
        linhas.append(f'<li><span class="nº">{k}</span></li>')
        k += 1
    exaustao = ''.join(f'<span class="exa"><span class="caixa"></span><small>{i} {t}</small></span>' for i, t in
                       enumerate(['testes', 'movimento', 'ataques', 'vida', 'imóvel', 'morte'], 1))
    return f'''
<div class="pagina">
  {moldura()}
  <div class="conteudo">
    <div class="colunas">
      <div class="col">
        {secao('Woltander', f"""<div class="deus">{simbolo_svg()}<div>
           <p class="deus-sub">Deus da justiça, da luz e do sol nascente. Bem e Ordem.</p>{woltander}</div></div>
           <p class="peq-t">Responsabilidades:</p>
           <ul class="resp">{''.join(f'<li>{r}</li>' for r in RESPONSABILIDADES)}</ul>
           <p class="peq">Quebrou uma: perde as preces e a bênção, e a Sanidade máxima cai 2. O Mestre dá uma
             missão ou um sacrifício de penitência; ao cumprir, recupera tudo.</p>
           <p class="peq-t">O que vem depois:</p><ul class="depois">{depois}</ul>""")}
        {secao('Equipamento', f"""<p class="peq-t">Em uso (sem ocupar carga):</p><ul class="usados">{usados}</ul>
           <p class="peq-t">Carga: {p['espacos']} espaços (For +2, Con +1, mochila +5).</p>
           <ol class="carga">{''.join(linhas)}</ol>
           <p class="kit"><i>Kit:</i> {KIT}.</p>
           <div class="ouro"><span>Ouro</span><span class="branco largo"></span><span>po</span>
             <small class="cinza">(começa com {p['ouro']})</small></div>""")}
        {secao('Saque e Tesouros', '<div class="linhas encher"></div>', 'cresce')}
      </div>
      <div class="col">
        {secao('Em Jogo', f"""
          <div class="jogo-linha"><b>Inspiração</b><span class="moedas">{pips(5, 'moeda')}</span></div>
          <p class="peq">Começa cada sessão com 2 (Determinação). Gaste 1 para rolar de novo um ataque ou teste seu.</p>
          <div class="jogo-linha"><b>Exaustão</b></div><div class="exas">{exaustao}</div>
          <p class="peq">Ganhe 1 ao cair a 0 PV. Cada descanso longo remove 1.</p>
          <div class="jogo-linha"><b>Morrendo</b><span>{caixas(p['morrendo'])}</span></div>
          <p class="peq">Com 0 PV, você morre em {p['morrendo']} rodada (mod. de Con, mínimo 1).
            Mãos de Fé: você estabiliza os outros sem teste.</p>
          <div class="jogo-linha"><b>Descanso</b></div>
          <p class="peq">Longo: recupera tudo. Curto (1 vez por dia, 1 hora): metade dos PV, da Mana e da Sanidade máximos.</p>
          <div class="condicoes">{''.join(f'<span><span class="caixa"></span>{c}</span>' for c in
              ['Amedrontado', 'Atordoado', 'Caído', 'Cego', 'Enfeitiçado', 'Lento', 'Paralisado', 'Surdo'])}</div>
        """)}
        {secao('Subir de Nível', f"""<p class="peq">Ao chegar a {p['xp_proximo']} XP:</p>
          <ol class="passos"><li>+1d8 PV (se tirar 1, role de novo, uma vez).</li>
          <li>+3 de Mana máxima. Mana extra máx. = seu nível.</li>
          <li>1 avanço (2 nos níveis 3, 6 e 9; escolhas diferentes): nova prece, melhoria (+1 no custo),
            +1 dado, +2 em atributos, Vigor (+1d8 PV) ou Treino.</li>
          <li>Se o mod. de Con subiu, some a diferença ao PV.</li></ol>
          <p class="peq">Melhorias: marque na carta da prece, na frente. Sabedoria 12 dá +1 em Mana, CD e ataque divino.</p>""")}
        {secao('Traços de Humano', f'<div class="tracos">{tracos}</div>')}
        {secao('Antecedente', f"<p><b>{p['antecedente']}.</b> {p['antecedente_txt']}</p>")}
        {secao('Idiomas', '<p>A língua do seu povo.</p><div class="linhas l2"></div>')}
        {secao(f"Saga de {p['nome']}", '<p class="peq">Quem você já dedurou, quem ainda quer você morto por isso, e por que Woltander ficou com você.</p><div class="linhas encher"></div>', 'cresce')}
      </div>
    </div>
  </div>
</div>'''


CSS = r'''
@import url("https://fonts.googleapis.com/css2?family=Cinzel:wght@500;700&family=Cinzel+Decorative:wght@700&family=EB+Garamond:ital,wght@0,400;0,600;0,700;1,400&display=swap");
@page { size: A4; margin: 0; }
:root { --tinta: #1d1a16; --ouro: #b8862b; --carmim: #8f2d2a; --linha: #c4c4c4; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font-family: "EB Garamond", Georgia, serif; color: var(--tinta); font-size: 9.6pt; line-height: 1.24; }
.pagina { width: 210mm; height: 297mm; position: relative; overflow: hidden; page-break-after: always; background: #fff; }
.moldura { position: absolute; inset: 0; width: 210mm; height: 297mm; }
.conteudo { position: absolute; left: 16mm; right: 16mm; top: 16mm; bottom: 15.5mm; display: flex; flex-direction: column; }
h1, h2, .forja, .v-rot, .atr-nome, th, .prece-nome, dt, .tipo, .jogo-linha b, .ouro span:first-child, .peq-t, .principal,
.alcunha, .j-rot, .mp, .nv { font-family: "Cinzel", "EB Garamond", serif; }
p { margin: 0 0 1.2mm; }

/* cabeçalho */
.cabeca { display: flex; gap: 6mm; align-items: stretch; }
.retrato { width: 48mm; height: 57.6mm; flex: none; }
.retrato svg { width: 100%; height: 100%; display: block; }
.sem-retrato { font-family: "Cinzel"; font-size: 5px; letter-spacing: .3em; fill: #b9b2a6; }
.ident { flex: 1; display: flex; flex-direction: column; }
.forja { font-size: 7.5pt; letter-spacing: .16em; color: var(--carmim); }
h1 { font-family: "Cinzel Decorative", "Cinzel", serif; font-size: 38pt; line-height: 1; margin: 1mm 0 0; letter-spacing: .03em; }
.alcunha { font-size: 14pt; color: var(--ouro); letter-spacing: .14em; margin-top: .3mm; font-weight: 700; }
.linha-classe { font-style: italic; font-size: 10.6pt; margin-top: .3mm; }
.fatos { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.3mm 4mm; margin: 2.2mm 0 0; }
.fatos div { border-bottom: .3mm solid var(--tinta); padding-bottom: .4mm; }
dt { font-size: 6.6pt; color: var(--carmim); letter-spacing: .06em; }
dd { margin: 0; font-weight: 600; font-size: 10pt; }
.juramento { margin-top: auto; border: .4mm solid var(--tinta); border-left: 1.4mm solid var(--carmim);
  padding: 1.1mm 2.4mm; font-size: 9.4pt; display: flex; flex-wrap: wrap; align-items: center; gap: .6mm 3mm; }
.j-rot { font-size: 7pt; letter-spacing: .12em; color: var(--carmim); font-weight: 700; width: 100%; }
.j-item { font-weight: 600; }
.j-item::before { content: "✦ "; color: var(--ouro); }
.branco { display: inline-block; width: 9mm; border-bottom: .3mm dotted var(--tinta); height: 3.5mm; vertical-align: bottom; }
.branco.grande { width: 13mm; height: 8mm; }
.branco.peq { width: 6mm; height: 3mm; }
.branco.largo { width: 26mm; }

/* atributos como escudos */
.atrs { display: flex; justify-content: space-between; margin: 4.4mm 0 3mm; }
.atr { position: relative; width: 25mm; height: 30mm; text-align: center; }
.esc-svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.atr > div { position: relative; }
/* o nome fica no meio da faixa escura (y 3.4–11.8 de 48 no desenho = 2.1–7.4 mm) */
.atr .atr-nome { position: absolute; left: 0; right: 0; top: 2.15mm; height: 5.2mm; display: flex; align-items: center;
  justify-content: center; font-size: 6.3pt; line-height: 1; letter-spacing: .02em; color: #fff; font-weight: 700; }
.atr-valor { font-family: "Cinzel", serif; font-weight: 700; font-size: 20pt; line-height: 1; padding-top: 9mm; }
.atr-mod { display: inline-block; margin-top: .6mm; font-weight: 700; font-size: 10.5pt; padding: 0 2.4mm;
  border: .35mm solid var(--tinta); border-radius: 1.4mm; background: #fff; }
.princ .atr-mod { background: var(--carmim); border-color: var(--carmim); color: #fff; }
.principal { position: absolute !important; left: 50%; bottom: -2.6mm; transform: translateX(-50%); font-size: 5.8pt;
  letter-spacing: .1em; background: var(--ouro); color: #fff; padding: .2mm 1.6mm; border-radius: 1mm; white-space: nowrap; }

/* vitais */
.vitais { display: grid; grid-template-columns: 1.7fr 1fr 1.25fr 1fr 1fr 1fr; gap: 2mm; margin-top: 1mm; }
.vital { border: .45mm solid var(--tinta); background: #fff; text-align: center; padding: 1mm 1mm 1.2mm;
  border-radius: 1mm; display: flex; flex-direction: column; align-items: center; position: relative; }
.vital::before { content: ""; position: absolute; left: -.45mm; right: -.45mm; top: -.45mm; height: 1.2mm; background: var(--ouro); }
.v-rot { font-size: 7.2pt; color: var(--carmim); letter-spacing: .04em; margin-top: 1.2mm; font-weight: 700; }
.v-grande { font-family: "Cinzel", serif; font-weight: 700; font-size: 19pt; line-height: 1.1; }
.vital small { font-size: 7pt; font-style: italic; }
.pv-linha { display: flex; gap: 3mm; align-items: flex-end; justify-content: center; }
.pv-linha > div { display: flex; flex-direction: column; align-items: center; }
.pips { display: flex; gap: 1.6mm; margin: 1.2mm 0 .8mm; }
.pip { width: 3mm; height: 3mm; border: .3mm solid var(--tinta); border-radius: 50%; background: #fff; }

/* seções */
.sec { margin-top: 3.8mm; }
.sec h2 { font-size: 11.5pt; font-weight: 700; letter-spacing: .06em; margin: 0 0 1.3mm; color: var(--tinta);
  display: flex; align-items: center; gap: 1.6mm; }
.sec h2::after { content: ""; flex: 1; border-top: .3mm solid var(--tinta); margin-left: 1mm;
  box-shadow: 0 .7mm 0 -.05mm var(--ouro); }
.sec h2 .st { width: 4mm; height: 4mm; display: inline-flex; }
.sec h2 .st svg { width: 100%; height: 100%; }
.intro { font-size: 8.8pt; font-style: italic; }

table.ataques { width: 100%; border-collapse: collapse; }
.ataques th { font-size: 7pt; text-align: left; color: var(--carmim); border-bottom: .45mm solid var(--tinta); padding: .4mm 1.5mm; }
.ataques td { padding: 1.2mm 1.5mm; border-bottom: .2mm solid var(--linha); vertical-align: middle; }
.ataques tbody tr:nth-child(odd) td { background: rgba(184,134,43,.09); }
.ataques .tipo { display: block; font-size: 6.6pt; color: var(--carmim); }
.ataques .num { text-align: center; font-family: "Cinzel", serif; font-weight: 700; font-size: 11.5pt; white-space: nowrap; }
.ataques .nota { font-size: 8.4pt; font-style: italic; }
.ataques th:nth-child(2), .ataques th:nth-child(3) { text-align: center; }

.preces { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; }
.prece { border: .45mm solid var(--tinta); border-radius: 1mm; padding: 2mm 2.4mm 1.4mm; position: relative; }
.prece::before { content: ""; position: absolute; left: -.45mm; right: -.45mm; top: -.45mm; height: 1.2mm; background: var(--carmim); }
.prece-topo { display: flex; justify-content: space-between; align-items: center; gap: 1mm; margin-top: .4mm; }
.prece-nome { font-size: 10.5pt; font-weight: 700; line-height: 1.1; }
.custo { flex: none; width: 8.6mm; height: 8.6mm; border-radius: 50%; border: .45mm solid var(--tinta); background: var(--ouro);
  display: flex; align-items: center; justify-content: center; box-shadow: 0 0 0 .7mm #fff, 0 0 0 .95mm var(--ouro); }
.custo b { font-family: "Cinzel"; font-weight: 700; font-size: 12pt; color: #fff; }
.prece-tipo { font-size: 7.6pt; font-style: italic; color: var(--carmim); margin: .4mm 0 1mm; }
.prece p { font-size: 10pt; }
.prece { display: flex; flex-direction: column; }
.prece .esc { font-size: 8.2pt; font-style: italic; margin: 0; }
.mels { margin-top: auto; padding-top: 1.6mm; }
.mels-rot { font-family: "Cinzel"; font-size: 6.4pt; font-weight: 700; color: var(--carmim); letter-spacing: .04em;
  border-top: .25mm solid var(--ouro); padding-top: 1mm; margin-bottom: .6mm; }
.prece p.mel { display: flex; gap: .4mm; font-size: 8.3pt; line-height: 1.18; margin: 0 0 .7mm; }
.mel .caixa { margin-top: .5mm; }

.sempre { display: grid; grid-template-columns: 1fr 1fr; gap: .4mm 5mm; }
.sempre p { font-size: 9pt; margin: 0; padding: .7mm 0; border-bottom: .2mm solid var(--linha); }
.rodape-nota { margin-top: auto; border-top: .3mm solid var(--tinta); border-bottom: .3mm solid var(--tinta);
  padding: 1.3mm 2mm; font-size: 9pt; text-align: center; }
.rodape-nota b { color: var(--carmim); }
.caixa { display: inline-block; width: 3mm; height: 3mm; border: .3mm solid var(--tinta); background: #fff; flex: none;
  vertical-align: -.4mm; margin-right: .8mm; }

/* página 2 */
.colunas { display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; flex: 1; min-height: 0; }
.col { display: flex; flex-direction: column; min-height: 0; }
.col > .sec:first-child { margin-top: 0; }
.sec.cresce { flex: 1; display: flex; flex-direction: column; min-height: 0; }
.linhas.encher { flex: 1; min-height: 12mm; }
.linhas { background-image: repeating-linear-gradient(to bottom, transparent 0, transparent 5.6mm, var(--linha) 5.6mm, var(--linha) 5.8mm); }
.linhas.l2 { height: 5.8mm; }
.tracos p { font-size: 9pt; }
.deus { display: flex; gap: 2.4mm; align-items: flex-start; }
.deus .simbolo { flex: none; width: 16mm; height: 16mm; margin-top: .4mm; }
.deus p { font-size: 9pt; }
.deus-sub { font-style: italic; color: var(--carmim); }
.peq-t { font-size: 7.6pt; color: var(--carmim); margin: 1.2mm 0 .6mm; font-weight: 700; }
ul.resp { list-style: none; padding: 0; margin: 0 0 .8mm; font-weight: 600; font-size: 9.6pt; }
ul.resp li::before { content: "✦ "; color: var(--ouro); }
ul.depois { list-style: none; padding: 0; margin: 0; }
.depois li { display: flex; gap: 1.8mm; align-items: flex-start; font-size: 8.8pt; padding: .5mm 0; border-bottom: .2mm solid var(--linha); }
.nv { flex: none; width: 5.4mm; height: 5.4mm; border-radius: 50%; border: .35mm solid var(--tinta); display: inline-flex;
  align-items: center; justify-content: center; font-weight: 700; font-size: 7.6pt; }
.usados { list-style: none; padding: 0; margin: 0 0 1mm; }
.usados li { padding: .5mm 0; border-bottom: .2mm solid var(--linha); }
.cinza { font-style: italic; font-size: 8.3pt; }
ol.carga { list-style: none; padding: 0; margin: 0; }
.carga li { min-height: 5.6mm; border-bottom: .2mm solid var(--linha); display: flex; align-items: center; gap: 2mm; padding: .5mm 0 .4mm; }
.nº { width: 4mm; flex: none; font-size: 7.5pt; color: var(--carmim); text-align: right; }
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
ol.passos { margin: .6mm 0 1mm; padding-left: 4.5mm; font-size: 8.6pt; }
ol.passos li { margin-bottom: .2mm; }
table.melhorias { width: 100%; border-collapse: collapse; font-size: 8.2pt; }
.melhorias td { padding: .7mm 1mm; border-bottom: .2mm solid var(--linha); vertical-align: top; }
.melhorias .mp { font-size: 7.4pt; font-weight: 700; color: var(--carmim); width: 17mm; line-height: 1.15; }
.mel { display: block; margin-bottom: .3mm; }
'''


def html(retrato):
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Otto Dedo-Duro</title>
<style>{CSS}</style></head><body>{pagina1(retrato)}{pagina2()}</body></html>'''


def achar_retrato():
    for nome in ('retrato.png', 'retrato.webp', 'retrato.jpg'):
        if (AQUI / nome).exists():
            return nome
    return None  # sem retrato: o símbolo de Woltander no escudo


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
    arq = AQUI / 'ficha-otto.html'
    arq.write_text(html(retrato), encoding='utf-8')
    pdf = AQUI / 'ficha-otto.pdf'
    tmp = BUILD / 'ficha-otto.pdf'
    tmp.unlink(missing_ok=True)
    imprimir(chrome, arq, tmp)
    if not tmp.exists():
        sys.exit('O Chrome não gerou o PDF.')
    try:
        shutil.copyfile(tmp, pdf)
    except PermissionError:
        sys.exit(f'Não deu para gravar {pdf.name}: feche o PDF (Adobe, navegador) e rode de novo.')
    print(pdf)
    if '--sem-site' in sys.argv:
        return
    sys.path.insert(0, str(AQUI.parent))
    from publicar import publicar
    print(publicar(html(retrato), AQUI, 'otto', P['nivel'], P['jogador'], chrome, imprimir, retrato))


if __name__ == '__main__':
    main()
