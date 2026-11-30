"""Ficha personalizada do Wizzle Quebra-Ossos (Mago gnomo, nível 1).

Gera ficha-wizzle.html e imprime ficha-wizzle.pdf com o Chrome headless.
Fundo branco: a cor fica só nos detalhes, para gastar pouca tinta.

Retrato: usa retrato.png/.webp/.jpg desta pasta se existir (fundo transparente,
fica solto no canto); senão, um selo arcano com uma chama.
Rode: python fichas/personalizadas/wizzle/gerar.py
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
JOGADOR = _json.loads(_J.read_text(encoding='utf-8')).get('wizzle', '') if _J.exists() else ''

# ------------------------------------------------------------ dados

P = {
    'nome': 'Wizzle', 'sobrenome': 'Quebra-Ossos',
    'titulo': 'Aprendiz', 'jogador': JOGADOR,
    'anc': 'Gnomo', 'classe': 'Mago', 'nivel': 1,
    'antecedente': 'Trombadinha', 'antecedente_txt': 'Vantagem para se orientar e circular pela cidade.',
    'tendencia': 'Neutro · Ordem',
    'principal': 'Inteligência',
    'divindade': 'Nenhuma',
    'atr': [('Força', 14, '+2'), ('Destreza', 7, '−2'), ('Constituição', 14, '+2'),
            ('Inteligência', 16, '+3'), ('Sabedoria', 11, '+0'), ('Carisma', 13, '+1')],
    # PV 10: decisão do Mestre (4 do nível 0 + d4 do nível 1, arredondado para 10).
    'pv': 10, 'ca': 8, 'mana': 8, 'mana_extra': 1, 'sanidade': 14, 'cd': 13,
    'mov': 5, 'morrendo': 2, 'xp_proximo': 10, 'espacos': 9, 'preparadas': 4,
}

ATAQUES = [
    # nome, tipo, bônus, dano, alcance, nota
    ('Bordão', 'corpo a corpo', '+2', '1d4 + 2', 'Adjacente', 'Contusão. Com as duas mãos: 1d6 + 2.'),
    ('Bola de Fogo', '5 de Mana', 'CD 13', '2d6', 'Área média até longe',
     'Fogo. Resistência de Destreza: metade se passar. +1 de Mana: 3d6.'),
]

MAGIAS = [
    # nome, custo, tipo, efeito, marca
    ('Mão Mágica', '2', 'Ação',
     'Uma mão espectral aparece até perto por 10 rodadas. Com um movimento, ela se desloca até perto e move '
     'ou manipula um objeto de até 5 kg (abrir portas, puxar alavancas, pegar itens).', ''),
    ('Enfeitiçar Pessoa', '4', 'Ação · resistência CD 13',
     'Um humanoide até perto faz um teste de resistência (Sabedoria). Se falhar, fica enfeitiçado por 10 rodadas.', ''),
    ('Bola de Fogo', '5', 'Ação · resistência CD 13',
     'Uma área média até longe. Quem estiver nela faz um teste de resistência (Destreza): 2d6 de dano de fogo, metade se passar. '
     'Escalonamento: +1d6 por +1 de Mana.', ''),
    ('Contramágica', '3', 'Reação',
     'Quando uma criatura até perto usar uma magia, faça um teste de Inteligência contra a CD de habilidade dela. '
     'Se vencer, a magia falha e a Mana é gasta.', ''),
    ('Ilusão', '3', 'Ação · CD 13 para perceber',
     'Crie uma imagem ou som falso numa área pequena até perto, por 10 rodadas. Quem examinar de perto faz um '
     'teste de Inteligência contra a sua CD de habilidade para perceber.', 'Gnomo · não conta nas preparadas'),
]

TRACOS = [
    ('Tamanho', 'Pequeno.'),
    ('Movimento', '5 casas.'),
    ('Visão no escuro', 'Enxerga no escuro até perto.'),
    ('Esperteza gnômica', 'Vantagem em testes de resistência de Inteligência, Sabedoria e Carisma contra magia.'),
    ('Ilusionista nato', 'Você conhece a magia Ilusão (lista do Mago) e pode usá-la gastando Mana, com Inteligência.'),
    ('Fala dos pequenos', 'Você conversa com animais pequenos, como ratos, corvos e esquilos.'),
]

REGRAS_MAGO = [
    ('Aptidão mágica', 'Você usa pergaminhos sem teste.'),
    ('Grimório', 'Ao achar um texto mágico, copie a magia no tempo livre: 1 dia e 10 po por ponto de custo. '
                 'Pode ser de qualquer lista de classe.'),
    ('Preparar', 'Só as magias preparadas podem ser usadas (4 no nível 1). Num descanso longo, troque uma '
                 'preparada por outra do grimório.'),
]

CARGA = [('Kit de exploração', 2)]
EQUIP_USADO = [
    ('Bordão', '1d4, contusão, versátil 1d6'),
    ('Grimório', 'as suas magias'),
]
KIT = 'mochila, pederneira, 5 tochas, 3 rações, corda de 15 m, gancho de escalada, 10 cravos de ferro'

# ------------------------------------------------------------ desenhos

ROXO = '#5b2d82'
FOGO = '#d9781f'
AMARELO = '#f2c14e'
TINTA = '#1d1a16'


def estrela4(cx, cy, r, cor):
    return (f'<path d="M{cx},{cy - r} Q{cx},{cy} {cx + r},{cy} Q{cx},{cy} {cx},{cy + r} '
            f'Q{cx},{cy} {cx - r},{cy} Q{cx},{cy} {cx},{cy - r} Z" fill="{cor}"/>')


def lua(cx, cy, r, cor, fundo='#ffffff'):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{cor}"/>'
            f'<circle cx="{cx + r * 0.45:.2f}" cy="{cy - r * 0.2:.2f}" r="{r * 0.85:.2f}" fill="{fundo}"/>')


def estrela8(cx, cy, r_ext, r_int, cor, rot=0):
    pts = []
    for i in range(16):
        r = r_ext if i % 2 == 0 else r_int
        a = rot + math.pi * i / 8 - math.pi / 2
        pts.append(f'{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}')
    return f'<polygon points="{" ".join(pts)}" fill="{cor}"/>'


def selo(cx, cy, r, centro=True):
    """Selo arcano: anel duplo, marcas, estrela de oito pontas e um olho de fogo."""
    s = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#ffffff" stroke="{TINTA}" stroke-width="{r * 0.09:.2f}"/>',
         f'<circle cx="{cx}" cy="{cy}" r="{r * 0.8:.2f}" fill="none" stroke="{TINTA}" stroke-width="{r * 0.035:.2f}"/>']
    for i in range(12):
        a = 2 * math.pi * i / 12
        rr = r * 0.9
        s.append(f'<circle cx="{cx + rr * math.cos(a):.2f}" cy="{cy + rr * math.sin(a):.2f}" r="{r * 0.045:.2f}" fill="{ROXO}"/>')
    s.append(estrela8(cx, cy, r * 0.74, r * 0.34, ROXO))
    s.append(estrela8(cx, cy, r * 0.5, r * 0.25, '#ffffff', rot=math.pi / 8))
    if centro:
        s.append(f'<circle cx="{cx}" cy="{cy}" r="{r * 0.2:.2f}" fill="{FOGO}" stroke="{TINTA}" stroke-width="{r * 0.04:.2f}"/>')
    return ''.join(s)


def faixa(x0, y0, x1, y1, passo=6.2, esc=1.0):
    """Estrelas, pontos e luas ao longo de uma linha."""
    comp = math.hypot(x1 - x0, y1 - y0)
    n = max(1, int(comp // passo))
    out = []
    for k in range(n + 1):
        t = k / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        tipo = k % 6
        if tipo == 0:
            out.append(estrela4(round(x, 2), round(y, 2), 1.55 * esc, ROXO))
        elif tipo == 2:
            out.append(chama(round(x, 2), round(y + 1.6 * esc, 2), 3.5 * esc))
        elif tipo == 4:
            out.append(lua(round(x, 2), round(y, 2), 1.05 * esc, FOGO, 'var(--faixa)'))
        else:
            out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{0.35 * esc:.2f}" fill="{TINTA}"/>')
    return ''.join(out)


def chama(cx, base, h):
    s = h / 20
    return (f'<g transform="translate({cx},{base}) scale({s:.3f})">'
            '<path d="M0,0 C-6.5,0 -8.5,-6 -5.5,-11 C-4.5,-8.5 -2.5,-8.5 -2.5,-10.5 C-2.5,-14.5 0,-17.5 3.5,-20.5 '
            'C2.5,-16.5 6.5,-14.5 7.5,-9.5 C8.5,-4 5.5,0 0,0 Z" fill="' + FOGO + '" stroke="' + TINTA + '" stroke-width="0.7"/>'
            '<path d="M0.3,-1.6 C-3.4,-1.6 -4.4,-5 -2.6,-7.6 C-1.8,-6.2 -0.6,-6.4 -0.6,-7.6 C-0.6,-9.8 0.8,-11.4 2.6,-12.8 '
            'C2.2,-10.4 4.4,-9 4.8,-6.4 C5.2,-3.4 3.4,-1.6 0.3,-1.6 Z" fill="' + AMARELO + '"/>'
            '</g>')


def grimorio(cx, base, esc=1.0):
    """Grimório aberto com uma chama flutuando e faíscas."""
    g = [f'<g transform="translate({cx},{base}) scale({esc})">']
    g.append(f'<path d="M-42,0 C-28,-3.5 -12,-3.5 0,1 C12,-3.5 28,-3.5 42,0 L42,4.5 C28,1.5 12,1.5 0,5.5 '
             f'C-12,1.5 -28,1.5 -42,4.5 Z" fill="{ROXO}" stroke="{TINTA}" stroke-width="0.7"/>')
    for lado in (-1, 1):
        g.append(f'<path d="M0,1 C{-12 * lado},-3 {-28 * lado},-3 {-40 * lado},-1 L{-40 * lado},-25 '
                 f'C{-28 * lado},-28 {-12 * lado},-28 0,-24 Z" fill="#ffffff" stroke="{TINTA}" stroke-width="0.7"/>')
    for i, y in enumerate(range(-21, -3, 3)):
        fim = -6 - (i % 3) * 3
        g.append(f'<path d="M-36,{y + 1} C-27,{y - 1} -16,{y - 1} {fim},{y + 1.2}" fill="none" stroke="{TINTA}" stroke-width="0.35"/>')
    g.append(f'<circle cx="21" cy="-13" r="7" fill="none" stroke="{TINTA}" stroke-width="0.45"/>')
    g.append(f'<circle cx="21" cy="-13" r="5.4" fill="none" stroke="{TINTA}" stroke-width="0.25"/>')
    g.append(estrela8(21, -13, 5, 2.2, ROXO))
    for y in (-22, -19):
        g.append(f'<path d="M30,{y} C33,{y - 0.6} 35,{y - 0.6} 37,{y}" fill="none" stroke="{TINTA}" stroke-width="0.3"/>')
    for y in (-6, -3.5):
        g.append(f'<path d="M6,{y} C12,{y - 1} 26,{y - 1} 36,{y}" fill="none" stroke="{TINTA}" stroke-width="0.3"/>')
    g.append(f'<line x1="0" y1="-24" x2="0" y2="1" stroke="{TINTA}" stroke-width="0.5"/>')
    g.append(f'<path d="M2,4 L2,12 L4,10 L6,12 L6,3.6 Z" fill="{FOGO}" stroke="{TINTA}" stroke-width="0.4"/>')
    g.append(chama(0, -27, 15))
    for x, y, r, c in ((-15, -37, 2.2, FOGO), (14, -40, 1.7, ROXO), (24, -31, 2.4, ROXO), (-25, -30, 1.6, FOGO),
                       (6, -45, 1.2, FOGO), (-8, -44, 1.1, ROXO)):
        g.append(estrela4(x, y, r, c))
    g.append('</g>')
    return ''.join(g)


def moldura(pagina):
    """Moldura da página inteira (A4, em mm): fios duplos, faixa de estrelas e luas, selos nos cantos."""
    W, H = 210, 297
    o, i = 6.5, 12.5
    m = (o + i) / 2
    svg = [f'<svg class="moldura" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">']
    svg.append(f'<rect x="{o}" y="{o}" width="{W - 2 * o}" height="{H - 2 * o}" fill="none" stroke="{TINTA}" stroke-width="1.1"/>')
    svg.append(f'<rect x="{o + 1.1}" y="{o + 1.1}" width="{W - 2 * o - 2.2}" height="{H - 2 * o - 2.2}" fill="none" stroke="{TINTA}" stroke-width="0.25"/>')
    svg.append(f'<rect x="{i}" y="{i}" width="{W - 2 * i}" height="{H - 2 * i}" fill="none" stroke="{TINTA}" stroke-width="0.5"/>')
    svg.append(f'<rect x="{i - 1}" y="{i - 1}" width="{W - 2 * i + 2}" height="{H - 2 * i + 2}" fill="none" stroke="{TINTA}" stroke-width="0.2"/>')
    c = 15.5
    meio = 9
    svg.append(faixa(c, m, W / 2 - meio, m))
    svg.append(faixa(W / 2 + meio, m, W - c, m))
    svg.append(faixa(c, H - m, W / 2 - meio, H - m))
    svg.append(faixa(W / 2 + meio, H - m, W - c, H - m))
    svg.append(faixa(m, c, m, H - c))
    svg.append(faixa(W - m, c, W - m, H - c))
    for cx, cy in ((m, m), (W - m, m), (m, H - m), (W - m, H - m)):
        svg.append(selo(cx, cy, 6.6))
    for cy in (m, H - m):
        cx = W / 2
        svg.append(f'<line x1="{cx - 7.5}" y1="{cy}" x2="{cx - 3.4}" y2="{cy}" stroke="{TINTA}" stroke-width="0.4"/>')
        svg.append(f'<line x1="{cx + 3.4}" y1="{cy}" x2="{cx + 7.5}" y2="{cy}" stroke="{TINTA}" stroke-width="0.4"/>')
        svg.append(f'<circle cx="{cx}" cy="{cy}" r="2.9" fill="#ffffff" stroke="{TINTA}" stroke-width="0.4"/>')
        svg.append(chama(cx, cy + 2.1, 4.4))
    svg.append('</svg>')
    return ''.join(svg)


def friso():
    """Friso sob o nome: fios, estrelas e uma chama no meio."""
    f = [f'<line x1="3" y1="5" x2="34" y2="5" stroke="{TINTA}" stroke-width="0.45"/>',
         f'<line x1="46" y1="5" x2="77" y2="5" stroke="{TINTA}" stroke-width="0.45"/>',
         f'<circle cx="2" cy="5" r="0.8" fill="{ROXO}"/>', f'<circle cx="78" cy="5" r="0.8" fill="{ROXO}"/>',
         estrela4(18, 5, 1.6, ROXO), estrela4(62, 5, 1.6, ROXO),
         estrela4(31, 5, 2.2, FOGO), estrela4(49, 5, 2.2, FOGO),
         chama(40, 7.6, 7.6)]
    return ''.join(f)


def selo_atributo(nome, valor, mod):
    marcas = ''.join(estrela4(round(20 + 17.6 * math.cos(a), 2), round(20 + 17.6 * math.sin(a), 2), 1.3, FOGO)
                     for a in (math.pi * 0.25, math.pi * 0.75, math.pi * 1.25, math.pi * 1.75))
    svg = (f'<svg viewBox="0 0 40 40" class="esc-svg">'
           f'<circle cx="20" cy="20" r="19" fill="#ffffff" stroke="{TINTA}" stroke-width="1.6"/>'
           f'<circle cx="20" cy="20" r="16.2" fill="none" stroke="{ROXO}" stroke-width="0.45" stroke-dasharray="0.8 0.9"/>'
           f'{marcas}</svg>')
    return (f'<div class="atr">{svg}<div class="atr-nome">{nome}</div>'
            f'<div class="atr-valor">{valor}</div><div class="atr-mod">{mod}</div></div>')


# ------------------------------------------------------------ html

def pips(n, classe='pip'):
    return ''.join(f'<span class="{classe}"></span>' for _ in range(n))


def secao(titulo, corpo, classe=''):
    return (f'<section class="sec {classe}"><h2><span class="rn">✦</span>{titulo}<span class="rn">✦</span></h2>'
            f'{corpo}</section>')


def pagina1(retrato):
    p = P
    atrs = ''.join(selo_atributo(*a) for a in p['atr'])
    ataques = ''.join(
        f'<tr><td><b>{n}</b><span class="tipo">{t}</span></td><td class="num">{b}</td>'
        f'<td class="num dano">{d}</td><td>{a}</td><td class="nota">{nt}</td></tr>'
        for n, t, b, d, a, nt in ATAQUES)
    magias = ''.join(
        f'<div class="hab{" extra" if marca else ""}"><div class="hab-topo"><span class="hab-nome">{n}</span>'
        f'<span class="hab-custo"><b>{c}</b></span></div>'
        f'<div class="hab-tipo">{t}{f" · <b>{marca}</b>" if marca else ""}</div><p>{e}</p></div>'
        for n, c, t, e, marca in MAGIAS)
    magias += ('<div class="hab grim"><div class="hab-topo"><span class="hab-nome">Grimório</span></div>'
               '<div class="hab-tipo">Outras magias copiadas</div><div class="linhas l3"></div></div>')
    retrato_html = (f'<div class="retrato arte"><img src="{retrato}" alt=""></div>' if retrato else
                    f'<div class="retrato"><svg viewBox="0 0 100 100" class="retrato-aro">{selo(50, 50, 48, centro=False)}'
                    f'<circle cx="50" cy="50" r="17" fill="#ffffff" stroke="{TINTA}" stroke-width="1.2"/>'
                    f'{chama(50, 62, 24)}</svg></div>')
    return f'''
<div class="pagina">
  {moldura(1)}
  <div class="conteudo">
    <header class="cabeca">
      <div class="ident">
        <div class="forja">Forja RPG · Ficha de Personagem</div>
        <h1>{p['nome']}<span class="sobrenome">{p['sobrenome']}</span></h1>
        <svg class="friso" viewBox="0 0 80 8">{friso()}</svg>
        <div class="alcunha">{p['titulo']}</div>
        <div class="linha-classe">{p['anc']} · {p['classe']} · Nível {p['nivel']}</div>
        <dl class="fatos">
          <div><dt>Antecedente</dt><dd>{p['antecedente']}</dd></div>
          <div><dt>Tendência</dt><dd>{p['tendencia']}</dd></div>
          <div><dt>Atributo principal</dt><dd>{p['principal']}</dd></div>
          <div><dt>Divindade</dt><dd>{p['divindade']}</dd></div>
          <div><dt>Jogador</dt><dd>{p['jogador']}</dd></div>
          <div><dt>XP</dt><dd><span class="branco"></span> / {p['xp_proximo']}</dd></div>
        </dl>
      </div>
      {retrato_html}
    </header>

    <div class="atrs">{atrs}</div>

    <div class="vitais">
      <div class="vital pv"><div class="v-rot">Pontos de Vida</div>
        <div class="pv-linha"><div><span class="v-grande">{p['pv']}</span><small>máximo</small></div>
        <div class="pv-atual"><span class="branco grande"></span><small>atuais</small></div></div></div>
      <div class="vital"><div class="v-rot">CA</div><span class="v-grande">{p['ca']}</span><small>10 + Des</small></div>
      <div class="vital mana"><div class="v-rot">Mana</div><span class="v-grande">{p['mana']}</span>
        <div class="pips">{pips(p['mana'])}</div><small>extra máx. {p['mana_extra']}</small></div>
      <div class="vital"><div class="v-rot">Sanidade</div><span class="v-grande">{p['sanidade']}</span><small>atual <span class="branco peq"></span></small></div>
      <div class="vital"><div class="v-rot">CD</div><span class="v-grande">{p['cd']}</span><small>ataque mágico +3</small></div>
      <div class="vital"><div class="v-rot">Movimento</div><span class="v-grande">{p['mov']}</span><small>casas</small></div>
    </div>

    {secao('Armas e Ataques', f"""<table class="ataques"><thead><tr><th>Ataque</th><th>Bônus</th><th>Dano</th>
      <th>Alcance</th><th>Notas</th></tr></thead><tbody>{ataques}
      <tr class="vazio"><td></td><td></td><td></td><td></td><td></td></tr></tbody></table>""")}

    {secao(f"Magias Preparadas <small class='prep'>{p['preparadas']} de {p['preparadas']}</small>", f'<div class="habs magias">{magias}</div>')}

    <div class="rodape-mar">
      <div class="vocacao"><b>Vocação: Sentir Magia.</b> Você sabe se algo adjacente é mágico e consegue ler escritos mágicos.</div>
    </div>
  </div>
</div>'''


def pagina2():
    p = P
    tracos = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in TRACOS)
    regras = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in REGRAS_MAGO)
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
  {moldura(2)}
  <div class="conteudo">
    <div class="colunas">
      <div class="col">
        {secao('Traços de Gnomo', f'<div class="tracos">{tracos}</div>')}
        {secao('Antecedente', f"<p><b>{p['antecedente']}.</b> {p['antecedente_txt']}</p>")}
        {secao('Idiomas', '<p>Língua do seu povo (gnomo) e mais 3 (Int +3).</p><div class="linhas l3"></div>')}
        {secao('Equipamento', f"""<p class="peq-t">Em uso (sem ocupar carga):</p><ul class="usados">{usados}
           <li><span class="branco largo"></span></li></ul>
           <p class="peq-t">Carga: {p['espacos']} espaços (For +2, Con +2, mochila +5).</p>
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
        {secao('O Mago', f'<div class="tracos">{regras}</div>')}
        {secao('Subir de Nível', f"""<p class="peq">Ao chegar a {p['xp_proximo']} XP: +1d4 PV (se tirar 1, role de novo).
          +5 de Mana máxima. 2 avanços diferentes: nova habilidade, melhoria, +1 dado, atributos, vigor ou treino.
          +1 preparada e 1 magia da lista do Mago no grimório, de graça.</p>""")}
        {secao('Saga de Wizzle', '<p class="peq">De onde vem, quem te ensinou magia e por que te chamam de Quebra-Ossos.</p><div class="linhas encher"></div>', 'cresce')}
      </div>
    </div>
    <div class="rodape-barco">
      <svg viewBox="0 0 160 62" class="barco">{grimorio(80, 47, 0.95)}</svg>
    </div>
  </div>
</div>'''


CSS_EXTRA = r'''
h1 { font-size: 34pt; }
h1 .sobrenome { display: block; font-size: 17pt; line-height: 1.05; margin-top: .6mm; color: var(--tinta); }
.alcunha { font-size: 13pt; }
.sec h2 .rn { font-family: "Segoe UI Symbol", "DejaVu Sans", sans-serif; color: var(--ouro); font-size: 8pt; }
.sec h2 small.prep { font-family: "EB Garamond", serif; font-size: 8.5pt; color: var(--azul); font-style: italic; }
.habs.magias { grid-template-columns: repeat(2, 1fr); gap: 2.2mm 3mm; }
.hab.extra::before { background: var(--ouro); }
.hab.grim { border-style: dashed; }
.hab.grim::before { background: transparent; }
.hab.grim .linhas { margin-top: .6mm; }
.linhas.l3 { height: 17.4mm; }
.barco { height: 45mm; }
.friso { display: block; width: 62mm; height: 6.2mm; margin: 1mm 0 .2mm; }
.magias .hab-custo { width: 6.6mm; height: 6.6mm; margin: .6mm .6mm 0 0; }
.magias .hab-custo b { font-size: 10pt; }
.magias .hab-tipo { margin: .2mm 0 .4mm; }
.magias .hab p { font-size: 8.6pt; margin: 0; }
.retrato { width: 52mm; height: 52mm; }
'''


CSS = r'''
@import url("https://fonts.googleapis.com/css2?family=Metamorphous&family=IM+Fell+English+SC&family=EB+Garamond:ital,wght@0,400;0,600;0,700;1,400&family=Noto+Sans+Runic&display=swap");
@page { size: A4; margin: 0; }
:root { --papel: #ffffff; --papel-claro: #ffffff; --faixa: #ffffff; --tinta: #1d1a16; --azul: #5b2d82; --ouro: #d9781f; --linha: #bdbdbd; }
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
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Wizzle Quebra-Ossos</title>
<style>{CSS}{CSS_EXTRA}</style></head><body>{pagina1(retrato)}{pagina2()}</body></html>'''


def achar_retrato():
    for nome in ('retrato.png', 'retrato.webp', 'retrato.jpg'):
        if (AQUI / nome).exists():
            return nome
    return None  # sem retrato: selo arcano com chama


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
    arq = AQUI / 'ficha-wizzle.html'
    arq.write_text(html(retrato), encoding='utf-8')
    pdf = AQUI / 'ficha-wizzle.pdf'
    imprimir(chrome, arq, pdf)
    print(pdf)
    sys.path.insert(0, str(AQUI.parent))
    from publicar import publicar
    print(publicar(html(retrato), AQUI, 'wizzle', P['nivel'], P['jogador'], chrome, imprimir, retrato))


if __name__ == '__main__':
    main()
