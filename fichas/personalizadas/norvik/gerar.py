"""Ficha personalizada do Norvik Meia-Orelha (Ferreiro de Guerra anão de Brannor, nível 1).

Gera ficha-norvik.html e imprime ficha-norvik.pdf com o Chrome headless.
Tema: oficina de forja. Fundo branco; a cor fica nos detalhes (ferro, latão e brasa).

Retrato: usa retrato.png/.webp/.jpg desta pasta se existir (recortado na placa
rebitada); senão, o símbolo de Brannor.
Rode: python fichas/personalizadas/norvik/gerar.py   (--sem-site: só o PDF local)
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
JOGADOR = _json.loads(_J.read_text(encoding='utf-8')).get('norvik', '') if _J.exists() else ''

# ------------------------------------------------------------ dados

P = {
    'nome': 'Norvik', 'alcunha': 'Meia-Orelha', 'titulo': 'Pai dos Golens', 'jogador': JOGADOR,
    'anc': 'Anão', 'classe': 'Ferreiro de Guerra', 'nivel': 1,
    'antecedente': 'Artista',
    'antecedente_txt': 'Vantagem para atuar, cantar e entreter uma plateia.',
    'tendencia': 'Bem · Neutro',
    'principal': 'Inteligência',
    'divindade': 'Brannor',
    'atr': [('Força', 15, '+2'), ('Destreza', 16, '+3'), ('Constituição', 13, '+1'),
            ('Inteligência', 14, '+2'), ('Sabedoria', 12, '+1'), ('Carisma', 12, '+1')],
    # PV 17 (informado pelo Mestre): nível 0, 7 no dado + 1 do Robusto;
    # nível 1, 7 no d8 (com vantagem) + 1 de Con + 1 do Robusto.
    'pv': 17, 'ca': 19, 'mana': 5, 'mana_extra': 1, 'sanidade': 14, 'cd': 12,
    'mov': 5, 'morrendo': 1, 'xp_proximo': 10, 'espacos': 8, 'ouro': 104,
}

ATAQUES = [
    # nome, tipo, bônus, dano, alcance, nota
    # Ajuste da Oficina: ganhou acuidade, o dado caiu de d8 para d6 (e o versátil de d10 para d8).
    ('Martelo de guerra', 'corpo a corpo · ajustado', '+3', '1d6 + 3', 'Adjacente',
     'Contusão. Acuidade (Destreza). Duas mãos, sem o escudo: 1d8 + 3. Martelada: +1d8.'),
    ('Corrente de lâminas', 'corpo a corpo · Destreza', '+3', '1d6 + 3', 'Até 2 casas',
     'Cortante. Acuidade, alcance. Vai com o escudo.'),
    ('Besta pesada', 'à distância · Destreza', '+3', '1d10 + 3', 'Muito longe',
     'Perfurante. Duas mãos (largue o escudo). Recarga: abra mão do movimento.'),
]

# nome, custo, tempo, efeito, escalonamento, melhorias
HABILIDADES = [
    ('Martelada', '2', 'Ação · com martelo ou maça',
     'Ataque com a arma: <b>+1d8</b> de dano de contusão.', '+1d8 por +1 de Mana',
     [('Bigorna', 'o alvo faz um teste de resistência (Força) ou fica caído.'),
      ('Amassar', 'o alvo sofre −1 de CA até consertar a armadura.'),
      ('Ecos do aço', 'o alvo também fica surdo por 1 rodada.')]),
    ('Bomba de Pólvora', '3', 'Ação · área pequena até perto',
     'Resistência (Destreza) CD 12: <b>1d8</b> de dano de fogo, metade se passar.', '+1d8 por +1 de Mana',
     [('Estilhaços', 'o dano também conta como perfurante, e quem falha fica caído.'),
      ('Pavio longo', 'explode no início do seu próximo turno, numa área média.'),
      ('Braço forte', 'arremesse até longe.')]),
    ('Armadura de Batalha', 'P', 'Passiva · forjada por você',
     '<b>CA 16</b>, sem Força mínima e sem desvantagem em natação. Só você a usa.', None,
     [('Propulsores', 'uma vez por turno, salte até perto, sem provocar ataques de oportunidade.'),
      ('Canhão de pulso', 'use Canhão de Mão sem segurar nada, com a ação livre, uma vez por turno, '
                          'pagando o custo normal.'),
      ('Placas reativas', '+1 de CA, e resistência a dano de contusão, cortante e perfurante.')]),
]

SEMPRE = [
    ('Oficina', 'Conserta item mundano em 1 turno de exploração (com ferramentas).'),
    ('Domínio da Forja', 'Vantagem para forjar, consertar e avaliar metais.'),
    ('Visão no escuro', 'Enxerga no escuro até perto.'),
    ('Engenhocas', 'Não são magia: nada as dissipa.'),
    ('Bênção de Brannor', 'Resistência a dano de fogo.'),
    ('Estômago de ferro', 'Resistência a veneno; vantagem contra venenos.'),
]

# Brannor: exemplo do livro (docs/divindades.md), escolhido para a campanha Aethelgard. Não está no gerador.
BRANNOR = [
    ('Vínculo', 'Devoção.'),
    ('Elemento divino', 'Fogo.'),
    ('Bênção menor', 'Resistência a dano de fogo.'),
]
RESPONSABILIDADES = ['Termine toda obra que começar.', 'Nunca quebre um juramento.']
BRANNOR_DEPOIS = [
    ('5', 'Arma Sagrada', 'Bênção maior. Custo 2, pessoal, 10 rodadas: seus ataques com arma causam +1d6 de fogo.'),
    ('9', 'Avatar', 'Milagre. Pessoal, 10 rodadas: você voa, ganha +2 de CA e seus ataques causam +1d6 de fogo. '
                    'Custo 8, ou 1× por descanso longo sem Mana.'),
]
SIMBOLO = AQUI.parents[2] / 'docs' / 'assets' / 'images' / 'aethelgard' / 'brannor.svg'

TRACOS = [
    ('Tamanho', 'Médio.'),
    ('Movimento', '5 casas.'),
    ('Robusto', '+1 PV por nível. Role seus dados de vida com vantagem.'),
]

EQUIP_USADO = [
    ('Armadura de Batalha', 'CA 16; quebrou, monte outra em 1 semana de tempo livre'),
    ('Martelo de guerra', 'ajustado: 1d6, contusão, acuidade, versátil 1d8'),
    ('Escudo de torre', '+3 de CA, Força 13, ocupa uma mão; desvantagem em furtividade'),
    ('Símbolo sagrado de Brannor', 'acessório'),
]
CARGA = [('Kit de exploração', 2), ('Corrente de lâminas', 1), ('Besta pesada', 1), ('Ferramentas de ladrão', 1),
         ('Kit de primeiros socorros', 1), ('Lanterna', 1), ('Óleo (2 frascos)', 1)]
CARGA_NOTA = {
    'Kit de primeiros socorros': '5 usos; vantagem para estabilizar',
    'Lanterna': 'gasta óleo',
    'Óleo (2 frascos)': 'arremessado: área pequena em chamas, 1d4 por rodada',
}
KIT = 'mochila, pederneira, 5 tochas, 3 rações, corda de 15 m, gancho de escalada, 10 cravos de ferro'

# ------------------------------------------------------------ desenhos

LATAO = '#a97c2f'
BRASA = '#c4561c'
FERRO = '#3b4046'
TINTA = '#1d1a16'
BRANCO = '#ffffff'


def engrenagem(cx, cy, r_out, r_in, dentes=12):
    """Contorno de uma engrenagem: dentes de topo reto."""
    h = math.pi / dentes
    pts = []
    for i in range(dentes):
        a = 2 * math.pi * i / dentes - math.pi / 2
        for r, d in ((r_in, -.62), (r_out, -.42), (r_out, .42), (r_in, .62)):
            pts.append(f'{cx + r * math.cos(a + d * h):.2f},{cy + r * math.sin(a + d * h):.2f}')
    return 'M' + ' L'.join(pts) + ' Z'


def chanfro(x0, y0, x1, y1, c):
    """Placa retangular de cantos cortados."""
    return (f'M{x0 + c},{y0} L{x1 - c},{y0} L{x1},{y0 + c} L{x1},{y1 - c} L{x1 - c},{y1} '
            f'L{x0 + c},{y1} L{x0},{y1 - c} L{x0},{y0 + c} Z')


def rebite(cx, cy, r, cor=FERRO):
    return (f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r}" fill="{cor}"/>'
            f'<circle cx="{cx - r * .3:.2f}" cy="{cy - r * .3:.2f}" r="{r * .32:.2f}" fill="{BRANCO}" opacity=".75"/>')


def engrenagem_pequena(cx, cy, r, cor=LATAO, tw=.3):
    return (f'<path d="{engrenagem(cx, cy, r, r * .78, 10)}" fill="{cor}" stroke="{TINTA}" stroke-width="{tw}" '
            f'stroke-linejoin="round"/><circle cx="{cx}" cy="{cy}" r="{r * .36:.2f}" fill="{BRANCO}" '
            f'stroke="{TINTA}" stroke-width="{tw * .8:.2f}"/>')


def faixa(x0, x1, y, passo=7.0):
    """Fio fino com rebites de ferro e pontinhos de brasa entre os dois fios da moldura."""
    out = [f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{TINTA}" stroke-width="0.18"/>']
    n = int((x1 - x0) / passo)
    pad = (x1 - x0 - n * passo) / 2
    for k in range(n + 1):
        x = x0 + pad + k * passo
        out.append(rebite(x, y, 1.05) if k % 2 == 0 else f'<circle cx="{x:.2f}" cy="{y}" r="0.45" fill="{BRASA}"/>')
    return ''.join(out)


def moldura():
    """Moldura A4 (mm): fio duplo com rebites, engrenagens nos cantos e o símbolo de Brannor no alto."""
    W, H = 210, 297
    o, i = 6.5, 12.5
    m = (o + i) / 2
    s = [f'<svg class="moldura" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">']
    s.append(f'<rect x="{o}" y="{o}" width="{W - 2 * o}" height="{H - 2 * o}" fill="none" stroke="{TINTA}" stroke-width="0.9"/>')
    s.append(f'<rect x="{o + 1}" y="{o + 1}" width="{W - 2 * o - 2}" height="{H - 2 * o - 2}" fill="none" stroke="{LATAO}" stroke-width="0.3"/>')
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
        s.append(engrenagem_pequena(cx, cy, 3.9))
    cx = W / 2
    k = 0.075
    s.append(f'<rect x="{cx - 9}" y="{m - 7.5}" width="18" height="12" fill="{BRANCO}"/>')
    s.append(f'<g transform="translate({cx - 100 * k:.2f} {m - 108 * k:.2f}) scale({k})">{simbolo_interno()}</g>')
    s.append(engrenagem_pequena(cx, H - m, 2.8, cor=BRASA))
    for d in (-1, 1):
        s.append(rebite(cx + d * 5.6, H - m, 1.05))
    for x in (m, W - m):
        cy = H / 2
        s.append(engrenagem_pequena(x, cy, 2.4))
    s.append('</svg>')
    return ''.join(s)


def simbolo_svg(classe='simbolo'):
    """O símbolo de Brannor, com as faíscas em brasa."""
    svg = SIMBOLO.read_text(encoding='utf-8')
    svg = re.sub(r'<title>.*?</title>', '', svg)
    svg = svg.replace(' width="400" height="400"', f' class="{classe}"')
    return svg.replace('<g fill="#000">', f'<g fill="{BRASA}">', 1)


def simbolo_interno():
    return re.sub(r'^<svg[^>]*>|</svg>\s*$', '', simbolo_svg().strip())


# ------------------------------------------------------------ html

def pips(n, classe='pip'):
    return ''.join(f'<span class="{classe}"></span>' for _ in range(n))


def caixas(n):
    return ''.join('<span class="caixa"></span>' for _ in range(n))


def icone_h2():
    return f'<svg viewBox="-5 -5 10 10">{engrenagem_pequena(0, 0, 4.4, tw=.45)}</svg>'


def secao(titulo, corpo, classe=''):
    return (f'<section class="sec {classe}"><h2><span class="st">{icone_h2()}</span>{titulo}</h2>'
            f'{corpo}</section>')


def cartao_atributo(nome, valor, mod, principal):
    """Atributo como engrenagem com plaquinha do nome em cima."""
    cor = BRASA if principal else TINTA
    svg = (f'<svg viewBox="0 0 40 46" class="eng-svg">'
           f'<path d="{engrenagem(20, 27.5, 17.6, 15.2, 14)}" fill="{FERRO if not principal else BRASA}" '
           f'stroke="{TINTA}" stroke-width=".6" stroke-linejoin="round"/>'
           f'<circle cx="20" cy="27.5" r="13.4" fill="{BRANCO}" stroke="{TINTA}" stroke-width=".6"/>'
           f'<circle cx="20" cy="27.5" r="12.2" fill="none" stroke="{LATAO}" stroke-width=".45"/>'
           f'<path d="{chanfro(4, .8, 36, 8.4, 1.6)}" fill="{cor}" stroke="{TINTA}" stroke-width=".4"/>'
           f'{rebite(6.6, 4.6, .7, LATAO)}{rebite(33.4, 4.6, .7, LATAO)}</svg>')
    tag = '<div class="principal">principal</div>' if principal else ''
    return (f'<div class="atr{" princ" if principal else ""}">{svg}<div class="atr-nome">{nome}</div>'
            f'<div class="atr-valor">{valor}</div><div class="atr-mod">{mod}</div>{tag}</div>')


def retrato_html(retrato):
    placa = chanfro(1.5, 1.5, 98.5, 118.5, 9)
    borda = (f'<path d="{placa}" fill="none" stroke="{TINTA}" stroke-width="1.6"/>'
             f'<path d="{chanfro(5, 5, 95, 115, 7)}" fill="none" stroke="{LATAO}" stroke-width=".7"/>'
             + ''.join(rebite(x, y, 1.5) for x, y in ((10, 10), (90, 10), (10, 110), (90, 110))))
    if retrato:
        miolo = (f'<defs><clipPath id="corte"><path d="{placa}"/></clipPath></defs>'
                 f'<image href="{retrato}" x="0" y="0" width="100" height="120" preserveAspectRatio="xMidYMin slice" '
                 f'clip-path="url(#corte)"/>')
    else:
        miolo = (f'<path d="{placa}" fill="{BRANCO}"/>'
                 f'<g transform="translate(14 24) scale(0.36)">{simbolo_interno()}</g>'
                 f'<text x="50" y="102" text-anchor="middle" class="sem-retrato">retrato</text>')
    return f'<div class="retrato"><svg viewBox="0 0 100 120">{miolo}{borda}</svg></div>'


def carta(n, c, t, e, esc, mels):
    custo = ('<span class="custo passiva"><b>P</b></span>' if c == 'P' else f'<span class="custo"><b>{c}</b></span>')
    corpo = (f'<div class="hab"><div class="hab-topo"><span class="hab-nome">{n}</span>{custo}</div>'
             f'<div class="hab-tipo">{t}</div><p>{e}</p>')
    if esc:
        corpo += f'<p class="esc">Escalonamento: {esc}.</p>'
    rot = 'Melhorias' if c == 'P' else 'Melhorias · +1 no custo cada'
    corpo += (f'<div class="mels"><div class="mels-rot">{rot}</div>'
              + ''.join(f'<p class="mel"><span class="caixa"></span><span><b>{a}:</b> {b}</span></p>' for a, b in mels)
              + '</div></div>')
    return corpo


def pagina1(retrato):
    p = P
    atrs = ''.join(cartao_atributo(n, v, m, n == p['principal']) for n, v, m in p['atr'])
    ataques = ''.join(
        f'<tr><td><b>{n}</b><span class="tipo">{t}</span></td><td class="num">{b}</td>'
        f'<td class="num dano">{d}</td><td>{a}</td><td class="nota">{nt}</td></tr>'
        for n, t, b, d, a, nt in ATAQUES)
    habs = ''.join(carta(*h) for h in HABILIDADES)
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
        <div class="linha-classe">{p['titulo']} · {p['anc']} · {p['classe']} · Nível {p['nivel']}</div>
        <dl class="fatos">
          <div><dt>Antecedente</dt><dd>{p['antecedente']}</dd></div>
          <div><dt>Tendência</dt><dd>{p['tendencia']}</dd></div>
          <div><dt>Atributo principal</dt><dd>{p['principal']}</dd></div>
          <div><dt>Divindade</dt><dd>{p['divindade']}, o Martelo</dd></div>
          <div><dt>Jogador</dt><dd>{p['jogador']}</dd></div>
          <div><dt>XP</dt><dd><span class="branco"></span> / {p['xp_proximo']}</dd></div>
        </dl>
        <div class="juramento"><span class="j-rot">Juramento de Brannor</span>
          {' '.join(f'<span class="j-item">{r}</span>' for r in RESPONSABILIDADES)}</div>
      </div>
    </header>

    <div class="atrs">{atrs}</div>

    <div class="vitais">
      <div class="vital pv"><div class="v-rot">Pontos de Vida</div>
        <div class="pv-linha"><div><span class="v-grande">{p['pv']}</span><small>máximo</small></div>
        <div class="pv-atual"><span class="branco grande"></span><small>atuais</small></div></div></div>
      <div class="vital"><div class="v-rot">CA</div><span class="v-grande">{p['ca']}</span><small>batalha + torre</small></div>
      <div class="vital mana"><div class="v-rot">Mana</div><span class="v-grande">{p['mana']}</span>
        <div class="pips">{pips(p['mana'])}</div><small>extra máx. {p['mana_extra']}</small></div>
      <div class="vital"><div class="v-rot">Sanidade</div><span class="v-grande">{p['sanidade']}</span><small>atual <span class="branco peq"></span></small></div>
      <div class="vital"><div class="v-rot">CD</div><span class="v-grande">{p['cd']}</span><small>das engenhocas</small></div>
      <div class="vital"><div class="v-rot">Movimento</div><span class="v-grande">{p['mov']}</span><small>casas</small></div>
    </div>

    {secao('Armas e Ataques', f"""<table class="ataques"><thead><tr><th>Ataque</th><th>Bônus</th><th>Dano</th>
      <th>Alcance</th><th>Notas</th></tr></thead><tbody>{ataques}</tbody></table>""")}

    {secao('Engenhocas', f"""<p class="intro">Engenharia, não magia. Gaste a Mana do custo; escalone até
      {p['mana_extra']} de Mana extra. Quem resiste usa a sua CD {p['cd']}.</p>
      <div class="habs">{habs}</div>""")}

    {secao('Sempre com Você', f'<div class="sempre">{sempre}</div>')}

  </div>
</div>'''


def pagina2():
    p = P
    tracos = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in TRACOS)
    brannor = ''.join(f'<p><b>{n}.</b> {t}</p>' for n, t in BRANNOR)
    depois = ''.join(f'<li><span class="nv">{n}</span><span><b>{t}.</b> <span class="cinza">{d}</span></span></li>'
                     for n, t, d in BRANNOR_DEPOIS)
    usados = ''.join(f'<li><b>{a}</b> <span class="cinza">({b})</span></li>' for a, b in EQUIP_USADO)
    linhas, k = [], 1
    for item, esp in CARGA:
        for j in range(esp):
            if j == 0:
                nota = CARGA_NOTA.get(item)
                txt = f'<b>{item}</b>' + (f' <span class="cinza">{nota}</span>' if nota else '')
            else:
                txt = f'<span class="cinza">{item.lower()} ({j + 1}º espaço)</span>'
            linhas.append(f'<li><span class="nº">{k}</span><span>{txt}</span></li>')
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
        {secao('Brannor, o Martelo', f"""<div class="deus">{simbolo_svg()}<div>
           <p class="deus-sub">Deus da forja. Bem e Ordem.</p>{brannor}</div></div>
           <p class="peq-t">Responsabilidades:</p>
           <ul class="resp">{''.join(f'<li>{r}</li>' for r in RESPONSABILIDADES)}</ul>
           <p class="peq">Quebrou uma: perde a bênção, e a Sanidade máxima cai 2. O Mestre dá uma missão ou um
             sacrifício de penitência; ao cumprir, recupera tudo.</p>
           <p class="peq-t">O que vem depois:</p><ul class="depois">{depois}</ul>""")}
        {secao('Equipamento', f"""<p class="peq-t">Em uso (sem ocupar carga):</p><ul class="usados">{usados}</ul>
           <p class="peq-t">Carga: {p['espacos']} espaços (For +2, Con +1, mochila +5).</p>
           <ol class="carga">{''.join(linhas)}</ol>
           <p class="kit"><i>Kit:</i> {KIT}.</p>
           <div class="ouro"><span>Ouro</span><span class="branco largo"></span><span>po</span>
             <small class="cinza">(começa com {p['ouro']}; até 100 po não ocupam espaço)</small></div>""")}
        {secao('Traços de Anão', f'<div class="tracos">{tracos}</div>')}
        {secao('Antecedente e Idiomas', f"""<p><b>{p['antecedente']}.</b> {p['antecedente_txt']}</p>
          <p class="peq-t">Idiomas: a língua do seu povo e mais 2 (Int +2).</p><div class="linhas l2"></div>""")}
        {secao('Saque e Tesouros', '<div class="linhas encher"></div>', 'cresce')}
      </div>
      <div class="col">
        {secao('Em Jogo', f"""
          <div class="jogo-linha"><b>Inspiração</b><span class="moedas">{pips(5, 'moeda')}</span></div>
          <p class="peq">Começa cada sessão com 1. Gaste 1 para rolar de novo um ataque ou teste seu.</p>
          <div class="jogo-linha"><b>Exaustão</b></div><div class="exas">{exaustao}</div>
          <p class="peq">Ganhe 1 ao cair a 0 PV. Cada descanso longo remove 1.</p>
          <div class="jogo-linha"><b>Morrendo</b><span>{caixas(p['morrendo'])}</span></div>
          <p class="peq">Com 0 PV, você morre em {p['morrendo']} rodada (mod. de Con, mínimo 1).</p>
          <div class="jogo-linha"><b>Descanso</b></div>
          <p class="peq">Longo: recupera tudo. Curto (1 vez por dia, 1 hora): metade dos PV, da Mana e da Sanidade máximos.</p>
          <div class="condicoes">{''.join(f'<span><span class="caixa"></span>{c}</span>' for c in
              ['Amedrontado', 'Atordoado', 'Caído', 'Cego', 'Enfeitiçado', 'Lento', 'Paralisado', 'Surdo'])}</div>
        """)}
        {secao('Oficina', f"""
          <p><b>Material de fera.</b> Criatura poderosa caiu perto de você: só você vê a parte que guarda o poder
            dela. Colher leva 1 turno de exploração.</p>
          <p><b>Obra-Prima.</b> 1 semana de forja: item mágico com um traço da criatura, mais fraco que o original.
            Você mantém 1.</p>
          <p><b>Dias de forja.</b> Às pressas: metade do tempo, Int CD 12 ou sai frágil. Com ajuda: −1 dia por
            semana. Sem forja: o dobro. Mundano: 1 dia (até 10 po), 3 (até 100), 1 semana (mais).</p>
          <p><b>Ajuste.</b> Num descanso longo, com ferramentas: uma arma mundana ganha acuidade, alcance, arremesso
            ou versátil, ou perde recarga ou pesada. O dado cai um passo (d8 → d6). Um ajuste por arma.</p>
          <div class="projeto">
            <div class="proj-topo"><span class="proj-nome">Elmo de Faro</span><span class="proj-tag">em projeto</span></div>
            <p class="proj-sub">Obra-prima · elmo com a mandíbula do cão infernal na viseira</p>
            <p><b>Traço passivo.</b> Você sente o cheiro de criaturas até perto, mesmo invisíveis ou escondidas.
              Vantagem para rastrear pelo cheiro.</p>
            <p class="proj-req"><span class="caixa marcada"></span><b>Material:</b> escamas e carcaça do cão infernal da Velistra.
              <b>Onde:</b> forja da Agniezka. <b>Tempo:</b> 6 dias (1 semana, −1 com a ajuda dela).</p>
            <div class="proj-dias"><span>Dias de forja</span>{caixas(6)}<span class="pronto"><span class="caixa"></span><b>Pronto</b></span></div>
          </div>
          <p class="peq-t">Outros materiais:</p><div class="linhas l1"></div>""")}
        {secao('Subir de Nível', f"""<p class="peq">Ao chegar a {p['xp_proximo']} XP:</p>
          <ol class="passos"><li>+1d8 PV com vantagem, +1 do Robusto (se tirar 1, role de novo, uma vez).</li>
          <li>+3 de Mana máxima. Mana extra máx. = seu nível.</li>
          <li>1 avanço (2 nos níveis 3, 6 e 9; escolhas diferentes): nova engenhoca, melhoria (+1 no custo),
            +1 dado, +2 em atributos, Vigor (+1d8 PV) ou Treino.</li>
          <li>Se o mod. de Con subiu, some a diferença ao PV.</li></ol>
          <p class="peq">Melhorias: marque na carta da engenhoca, na frente.</p>""")}
        {secao(f"Saga de {p['nome']}", '<p class="saga">Neto de Dorgrim Mão-de-Brasa, armeiro do batalhão onde Agniezka lutou. Ela tirou o avô ferido de um campo de batalha, e ele morreu devendo o favor. Deixou ao neto o martelo velho e um recado: <i>"Ela resmunga, mas não fecha a porta."</i> A orelha foi a primeira lição: o aço estourou na têmpera. Veio a Torre Vermelha pagar a dívida e aprender com ela.</p><div class="linhas encher"></div>', 'cresce')}
      </div>
    </div>
  </div>
</div>'''


CSS = r'''
@import url("https://fonts.googleapis.com/css2?family=Cinzel:wght@500;700&family=Cinzel+Decorative:wght@700&family=EB+Garamond:ital,wght@0,400;0,600;0,700;1,400&display=swap");
@page { size: A4; margin: 0; }
:root { --tinta: #1d1a16; --latao: #a97c2f; --brasa: #c4561c; --ferro: #3b4046; --linha: #c4c4c4; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font-family: "EB Garamond", Georgia, serif; color: var(--tinta); font-size: 9.6pt; line-height: 1.24; }
.pagina { width: 210mm; height: 297mm; position: relative; overflow: hidden; page-break-after: always; background: #fff; }
.moldura { position: absolute; inset: 0; width: 210mm; height: 297mm; }
.conteudo { position: absolute; left: 16mm; right: 16mm; top: 16mm; bottom: 15.5mm; display: flex; flex-direction: column; }
h1, h2, .forja, .v-rot, .atr-nome, th, .hab-nome, dt, .tipo, .jogo-linha b, .ouro span:first-child, .peq-t, .principal,
.alcunha, .j-rot, .nv, .mels-rot { font-family: "Cinzel", "EB Garamond", serif; }
p { margin: 0 0 1.2mm; }

/* cabeçalho */
.cabeca { display: flex; gap: 6mm; align-items: stretch; }
.retrato { width: 48mm; height: 57.6mm; flex: none; }
.retrato svg { width: 100%; height: 100%; display: block; }
.sem-retrato { font-family: "Cinzel"; font-size: 5px; letter-spacing: .3em; fill: #b9b2a6; }
.ident { flex: 1; display: flex; flex-direction: column; }
.forja { font-size: 7.5pt; letter-spacing: .16em; color: var(--brasa); }
h1 { font-family: "Cinzel Decorative", "Cinzel", serif; font-size: 38pt; line-height: 1; margin: 1mm 0 0; letter-spacing: .03em; }
.alcunha { font-size: 14pt; color: var(--latao); letter-spacing: .14em; margin-top: .3mm; font-weight: 700; }
.linha-classe { font-style: italic; font-size: 10.6pt; margin-top: .3mm; }
.fatos { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.3mm 4mm; margin: 2.2mm 0 0; }
.fatos div { border-bottom: .3mm solid var(--tinta); padding-bottom: .4mm; }
dt { font-size: 6.6pt; color: var(--brasa); letter-spacing: .06em; }
dd { margin: 0; font-weight: 600; font-size: 10pt; }
.juramento { margin-top: auto; border: .4mm solid var(--tinta); border-left: 1.4mm solid var(--ferro);
  padding: 1.1mm 2.4mm; font-size: 9.4pt; display: flex; flex-wrap: wrap; align-items: center; gap: .6mm 3mm; }
.j-rot { font-size: 7pt; letter-spacing: .12em; color: var(--brasa); font-weight: 700; width: 100%; }
.j-item { font-weight: 600; }
.j-item::before { content: "◆ "; color: var(--latao); font-size: 7pt; vertical-align: .3mm; }
.branco { display: inline-block; width: 9mm; border-bottom: .3mm dotted var(--tinta); height: 3.5mm; vertical-align: bottom; }
.branco.grande { width: 13mm; height: 8mm; }
.branco.peq { width: 6mm; height: 3mm; }
.branco.largo { width: 26mm; }

/* atributos como engrenagens (desenho 40 × 46 = 25 × 28,75 mm) */
.atrs { display: flex; justify-content: space-between; margin: 4.4mm 0 3.2mm; }
.atr { position: relative; width: 25mm; height: 28.75mm; text-align: center; }
.eng-svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.atr > div { position: relative; }
.atr .atr-nome { position: absolute; left: 0; right: 0; top: .5mm; height: 4.75mm; display: flex; align-items: center;
  justify-content: center; font-size: 6.1pt; line-height: 1; color: #fff; font-weight: 700; letter-spacing: .02em; }
.atr-valor { font-family: "Cinzel", serif; font-weight: 700; font-size: 19pt; line-height: 1; padding-top: 11mm; }
.atr-mod { display: inline-block; margin-top: .5mm; font-weight: 700; font-size: 10pt; padding: 0 2.2mm; line-height: 1.25;
  border: .35mm solid var(--tinta); border-radius: 1.4mm; background: #fff; }
.princ .atr-mod { background: var(--brasa); border-color: var(--brasa); color: #fff; }
.principal { position: absolute !important; left: 50%; bottom: -2.8mm; transform: translateX(-50%); font-size: 5.8pt;
  letter-spacing: .1em; background: var(--latao); color: #fff; padding: .2mm 1.6mm; border-radius: 1mm; white-space: nowrap; }

/* vitais */
.vitais { display: grid; grid-template-columns: 1.7fr 1fr 1.25fr 1fr 1fr 1fr; gap: 2mm; margin-top: 1mm; }
.vital { border: .45mm solid var(--tinta); background: #fff; text-align: center; padding: 1mm 1mm 1.2mm;
  border-radius: 1mm; display: flex; flex-direction: column; align-items: center; position: relative; }
.vital::before { content: ""; position: absolute; left: -.45mm; right: -.45mm; top: -.45mm; height: 1.2mm; background: var(--ferro); }
.v-rot { font-size: 7.2pt; color: var(--brasa); letter-spacing: .04em; margin-top: 1.2mm; font-weight: 700; }
.v-grande { font-family: "Cinzel", serif; font-weight: 700; font-size: 19pt; line-height: 1.1; }
.vital small { font-size: 7pt; font-style: italic; }
.pv-linha { display: flex; gap: 3mm; align-items: flex-end; justify-content: center; }
.pv-linha > div { display: flex; flex-direction: column; align-items: center; }
.pips { display: flex; gap: 1.3mm; margin: 1.2mm 0 .8mm; }
.pip { width: 3mm; height: 3mm; border: .3mm solid var(--tinta); border-radius: 50%; background: #fff; }

/* seções */
.sec { margin-top: 3.6mm; }
.sec h2 { font-size: 11.5pt; font-weight: 700; letter-spacing: .06em; margin: 0 0 1.3mm; color: var(--tinta);
  display: flex; align-items: center; gap: 1.6mm; }
.sec h2::after { content: ""; flex: 1; border-top: .3mm solid var(--tinta); margin-left: 1mm;
  box-shadow: 0 .7mm 0 -.05mm var(--latao); }
.sec h2 .st { width: 4mm; height: 4mm; display: inline-flex; }
.sec h2 .st svg { width: 100%; height: 100%; }
.intro { font-size: 8.8pt; font-style: italic; }

table.ataques { width: 100%; border-collapse: collapse; }
.ataques th { font-size: 7pt; text-align: left; color: var(--brasa); border-bottom: .45mm solid var(--tinta); padding: .4mm 1.5mm; }
.ataques td:first-child { white-space: nowrap; }
.ataques td { padding: .9mm 1.5mm; border-bottom: .2mm solid var(--linha); vertical-align: middle; }
.ataques tbody tr:nth-child(odd) td { background: rgba(59,64,70,.07); }
.ataques .tipo { display: block; font-size: 6.6pt; color: var(--brasa); }
.ataques .num { text-align: center; font-family: "Cinzel", serif; font-weight: 700; font-size: 11.5pt; white-space: nowrap; }
.ataques .nota { font-size: 8.3pt; font-style: italic; }
.ataques th:nth-child(2), .ataques th:nth-child(3) { text-align: center; }

.habs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3mm; }
.hab { border: .45mm solid var(--tinta); border-radius: 1mm; padding: 2mm 2.4mm 1.4mm; position: relative;
  display: flex; flex-direction: column; }
.hab::before { content: ""; position: absolute; left: -.45mm; right: -.45mm; top: -.45mm; height: 1.2mm; background: var(--brasa); }
.hab-topo { display: flex; justify-content: space-between; align-items: center; gap: 1mm; margin-top: .4mm; }
.hab-nome { font-size: 10.2pt; font-weight: 700; line-height: 1.1; }
.custo { flex: none; width: 8.6mm; height: 8.6mm; border-radius: 50%; border: .45mm solid var(--tinta); background: var(--ferro);
  display: flex; align-items: center; justify-content: center; box-shadow: 0 0 0 .7mm #fff, 0 0 0 .95mm var(--latao); }
.custo b { font-family: "Cinzel"; font-weight: 700; font-size: 12pt; color: #fff; }
.custo.passiva { background: #fff; }
.custo.passiva b { color: var(--tinta); font-size: 10pt; }
.hab-tipo { font-size: 7.6pt; font-style: italic; color: var(--brasa); margin: .4mm 0 1mm; }
.hab p { font-size: 9.6pt; }
.hab .esc { font-size: 8.2pt; font-style: italic; margin: 0; }
.mels { margin-top: auto; padding-top: 1.6mm; }
.mels-rot { font-size: 6.4pt; font-weight: 700; color: var(--brasa); letter-spacing: .04em;
  border-top: .25mm solid var(--latao); padding-top: 1mm; margin-bottom: .6mm; }
.hab p.mel { display: flex; gap: .4mm; font-size: 8.2pt; line-height: 1.17; margin: 0 0 .7mm; }
.mel .caixa { margin-top: .5mm; }

.sempre { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: .2mm 4mm; }
.sempre p { font-size: 8.6pt; line-height: 1.18; margin: 0; padding: .6mm 0; border-bottom: .2mm solid var(--linha); }
.rodape-nota { margin-top: auto; border-top: .3mm solid var(--tinta); border-bottom: .3mm solid var(--tinta);
  padding: 1.3mm 2mm; font-size: 9pt; text-align: center; }
.rodape-nota b { color: var(--brasa); }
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
.linhas.l3 { height: 11.6mm; }
.tracos p { font-size: 9pt; }
.deus { display: flex; gap: 2.4mm; align-items: flex-start; }
.deus .simbolo { flex: none; width: 16mm; height: 16mm; margin-top: .4mm; }
.deus p { font-size: 9pt; }
.deus-sub { font-style: italic; color: var(--brasa); }
.peq-t { font-size: 7.6pt; color: var(--brasa); margin: 1.2mm 0 .6mm; font-weight: 700; }
ul.resp { list-style: none; padding: 0; margin: 0 0 .8mm; font-weight: 600; font-size: 9.6pt; }
ul.resp li::before { content: "◆ "; color: var(--latao); font-size: 7pt; vertical-align: .3mm; }
ul.depois { list-style: none; padding: 0; margin: 0; }
.depois li { display: flex; gap: 1.8mm; align-items: flex-start; font-size: 8.8pt; padding: .5mm 0; border-bottom: .2mm solid var(--linha); }
.nv { flex: none; width: 5.4mm; height: 5.4mm; border-radius: 50%; border: .35mm solid var(--tinta); display: inline-flex;
  align-items: center; justify-content: center; font-weight: 700; font-size: 7.6pt; }
.usados { list-style: none; padding: 0; margin: 0 0 1mm; }
.usados li { padding: .4mm 0; border-bottom: .2mm solid var(--linha); }
.cinza { font-style: italic; font-size: 8.3pt; }
ol.carga { list-style: none; padding: 0; margin: 0; }
.carga li { min-height: 5.6mm; border-bottom: .2mm solid var(--linha); display: flex; align-items: center; gap: 2mm; padding: .4mm 0 .3mm; }
.nº { width: 4mm; flex: none; font-size: 7.5pt; color: var(--brasa); text-align: right; }
.kit { font-size: 8.2pt; margin-top: 1mm; }
.ouro { display: flex; align-items: flex-end; gap: 2mm; margin-top: 1.5mm; font-weight: 600; flex-wrap: wrap; }
.jogo-linha { display: flex; justify-content: space-between; align-items: center; margin-top: 1.4mm; }
.jogo-linha b { font-size: 9pt; }
.moedas { display: flex; }
.moeda { display: inline-block; width: 5mm; height: 5mm; border-radius: 50%; border: .4mm solid var(--tinta); outline: .2mm solid var(--latao);
  outline-offset: .4mm; background: #fff; margin-left: 1.6mm; }
.exas { display: grid; grid-template-columns: repeat(3, 1fr); gap: .8mm 2mm; margin-top: .8mm; }
.exa { display: flex; align-items: center; }
.exa small { font-size: 8.2pt; }
.peq { font-size: 8.4pt; font-style: italic; margin: .3mm 0 0; }
.condicoes { display: grid; grid-template-columns: 1fr 1fr; gap: 1mm 3mm; margin-top: 2mm; font-size: 9pt; }
.saga { font-size: 8.8pt; line-height: 1.25; }
.projeto { border: .45mm solid var(--tinta); border-radius: 1mm; padding: 1.6mm 2.4mm 1.4mm; position: relative; margin-top: 1.4mm; }
.projeto::before { content: ""; position: absolute; left: -.45mm; right: -.45mm; top: -.45mm; height: 1.2mm; background: var(--latao); }
.proj-topo { display: flex; justify-content: space-between; align-items: center; margin-top: .4mm; }
.proj-nome { font-family: "Cinzel"; font-weight: 700; font-size: 10.5pt; }
.proj-tag { font-family: "Cinzel"; font-size: 6.4pt; letter-spacing: .08em; color: #fff; background: var(--brasa);
  padding: .3mm 1.6mm; border-radius: 1mm; }
.projeto p.proj-sub { font-size: 7.8pt; font-style: italic; color: var(--brasa); margin: .2mm 0 .8mm; }
.projeto p { margin-bottom: .8mm; }
.projeto p.proj-req { font-size: 8.2pt; }
.caixa.marcada { background: var(--tinta); }
.proj-dias { display: flex; align-items: center; gap: .9mm; font-size: 8pt; font-style: italic; }
.proj-dias > span:first-child { margin-right: 1mm; }
.proj-dias .caixa { margin-right: 0; }
.pronto { margin-left: auto; display: flex; align-items: center; gap: .8mm; font-style: normal; }
.linhas.l1 { height: 5.8mm; }
.sec p { font-size: 9pt; }
ol.passos { margin: .6mm 0 1mm; padding-left: 4.5mm; font-size: 8.6pt; }
ol.passos li { margin-bottom: .2mm; }
'''


def html(retrato):
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Norvik Meia-Orelha</title>
<style>{CSS}</style></head><body>{pagina1(retrato)}{pagina2()}</body></html>'''


def achar_retrato():
    for nome in ('retrato.png', 'retrato.webp', 'retrato.jpg'):
        if (AQUI / nome).exists():
            return nome
    return None  # sem retrato: o símbolo de Brannor na placa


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
    arq = AQUI / 'ficha-norvik.html'
    arq.write_text(html(retrato), encoding='utf-8')
    pdf = AQUI / 'ficha-norvik.pdf'
    tmp = BUILD / 'ficha-norvik.pdf'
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
    print(publicar(html(retrato), AQUI, 'norvik', P['nivel'], P['jogador'], chrome, imprimir, retrato))


if __name__ == '__main__':
    main()
