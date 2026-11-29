"""Cartas de habilidade do Forja RPG.

Nas páginas de classe, cada tabela "| dN | Habilidade (ou Magia) | Custo | ... |"
vira uma lista de cartas, uma por habilidade: número, nome, custo, efeito e
melhorias. Colunas que não são Efeito nem Melhoria (Fogo, Desperto, Forte,
Cavaleiro...) viram seções da carta com o nome da coluna.

O Markdown continua uma tabela (o gerador e as fichas leem dela); só o HTML
do site muda. A busca, o filtro de custo e o botão de rolar ficam em
assets/js/habilidades.js.
"""
import html
import re
import unicodedata

_TABELA = re.compile(r'<table>\s*<thead>(.*?)</thead>\s*<tbody>(.*?)</tbody>\s*</table>', re.S)
_TH = re.compile(r'<th[^>]*>(.*?)</th>', re.S)
_TR = re.compile(r'<tr>(.*?)</tr>', re.S)
_TD = re.compile(r'<td[^>]*>(.*?)</td>', re.S)


def _texto(trecho):
    return html.unescape(re.sub(r'<[^>]+>', '', trecho)).strip()


def _sem_acento(s):
    s = unicodedata.normalize('NFD', s)
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()


def _slug(s):
    s = _sem_acento(re.sub(r'\([^)]*\)', '', s))
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


# Classes que não pagam (só) com Mana. O selo de custo mostra esta palavra.
# Mantenha junto com a regra da classe.
_RECURSO = {
    'aberracao': 'Sanidade',        # "Os custos são pagos em Sanidade."
    'sanguimante': 'Mana ou PV',    # Sangria: paga com PV no lugar da Mana
}

_PARADOXO = re.compile(r'\(paradoxo(?: (\d+))?\)')
_PRECO = re.compile(r'^[^.]*\bPreço (\d+)')
_IMPACTO = re.compile(r'Gaste (?:qualquer quantidade de|todo o seu) Impacto')


def _custo(valor, recurso='Mana'):
    v = _texto(valor)
    if re.fullmatch(r'\d+', v):
        return v, (f'<span class="fj-hab-custo" title="Custo: {v} de {recurso}">'
                   f'{v}<small>{recurso}</small></span>')
    # "—" é a passiva do Dobrador Elemental, que diz "(passiva)" no nome
    if v.lower() == 'passiva' or v in ('—', '-'):
        return 'passiva', '<span class="fj-hab-custo fj-hab-passiva">Passiva</span>'
    return 'outro', f'<span class="fj-hab-custo fj-hab-passiva">{html.escape(v)}</span>'


def _alem_do_custo(nome, efeito, tipo_custo, cab, recurso):
    """O que a habilidade cobra além do custo (PV, Paradoxo, Preço, Impacto)."""
    avisos = []
    texto_nome, texto_efeito = _texto(nome), _texto(efeito)
    if '(vida)' in texto_nome and tipo_custo.isdigit():
        avisos.append(f'Também perde {tipo_custo} PV')
    m = _PARADOXO.search(texto_nome)
    if m:
        avisos.append(f'Marca {m.group(1) or 1} de Paradoxo')
    m = _PRECO.search(texto_efeito)
    if m:
        avisos.append(f'Paga Preço {m.group(1)}')
    if _IMPACTO.search(texto_efeito):
        avisos.append('Gasta Impacto')
    if 'Cavaleiro' in cab and 'Feiticeiro' in cab and tipo_custo.isdigit():
        avisos.append(f'No outro caminho: {int(tipo_custo) + 1} de {recurso}')
    if not avisos:
        return ''
    return ('<div class="fj-hab-avisos">'
            + ''.join(f'<span>{html.escape(a)}</span>' for a in avisos) + '</div>')


def _carta(cab, celulas, usados, recurso='Mana'):
    num, nome, custo = celulas[0], celulas[1], celulas[2]
    slug = 'hab-' + _slug(_texto(nome))
    while slug in usados:
        slug += '-2'
    usados.add(slug)
    tipo_custo, custo_html = _custo(custo, recurso)
    texto_efeito = next((v for t, v in zip(cab[3:], celulas[3:]) if t == 'Efeito'),
                        celulas[3] if len(celulas) > 3 else '')
    avisos_html = _alem_do_custo(nome, texto_efeito, tipo_custo, cab, recurso)

    efeito, extras, melhorias = '', [], []
    for titulo, valor in zip(cab[3:], celulas[3:]):
        if not _texto(valor) or _texto(valor) in ('—', '-'):
            continue
        if titulo == 'Efeito':
            efeito = f'<div class="fj-hab-efeito">{valor}</div>'
        elif titulo.startswith('Melhoria'):
            melhorias.append(f'<li>{valor}</li>')
        else:
            extras.append(f'<div class="fj-hab-secao"><div class="fj-hab-rotulo">{titulo}</div>'
                          f'<div>{valor}</div></div>')

    if melhorias:
        nota = 'sem custo extra' if tipo_custo == 'passiva' else f'+1 de {recurso} cada'
        melhorias_html = ('<div class="fj-hab-melhorias">'
                          f'<div class="fj-hab-rotulo">Melhorias <small>({nota})</small></div>'
                          f'<ol>{"".join(melhorias)}</ol></div>')
    else:
        melhorias_html = ''
    extras_html = f'<div class="fj-hab-secoes">{"".join(extras)}</div>' if extras else ''

    busca = _sem_acento(' '.join(_texto(c) for c in celulas[1:]))
    return (
        f'<article class="fj-hab" id="{slug}" data-num="{html.escape(_texto(num))}" '
        f'data-custo="{tipo_custo}" data-busca="{html.escape(busca)}">'
        '<div class="fj-hab-topo">'
        f'<span class="fj-hab-num">{num}</span>'
        f'<a class="fj-hab-nome" href="#{slug}">{nome}</a>'
        f'{custo_html}'
        '</div>'
        f'{avisos_html}{efeito}{extras_html}{melhorias_html}'
        '</article>'
    )


_DOM = re.compile(r'^\s*<strong>(.*?)\.?</strong>\s*(?:(Passiva)\.|Custo (\d+)\.)?\s*(.*)$', re.S)


def _dons(linhas, usados):
    """Dons do Empíreo: tabelas "| Valor | Dom |", uma por Asa. O valor do
    atributo (12 a 20) fica no lugar do número do d20; o 20 é o Ápice."""
    cartas = []
    for valor, dom in linhas:
        m = _DOM.match(dom)
        if not m:
            return None
        nome, passiva, custo, efeito = m.groups()
        slug = 'hab-' + _slug(_texto(nome))
        while slug in usados:
            slug += '-2'
        usados.add(slug)
        if custo:
            custo_html = _custo(custo)[1]
        elif passiva:
            custo_html = _custo('Passiva')[1]
        else:
            custo_html = ''
        v = _texto(valor)
        apice = ' fj-hab-apice' if v == '20' else ''
        cartas.append(
            f'<article class="fj-hab{apice}" id="{slug}">'
            '<div class="fj-hab-topo">'
            f'<span class="fj-hab-num" title="Com o atributo em {v}">{v}</span>'
            f'<a class="fj-hab-nome" href="#{slug}">{nome}</a>'
            f'{custo_html}'
            '</div>'
            f'<div class="fj-hab-efeito">{efeito}</div>'
            '</article>')
    return f'<div class="fj-habs fj-dons"><div class="fj-habs-lista">{"".join(cartas)}</div></div>\n'


def _cartas(match):
    cab = [_texto(t) for t in _TH.findall(match.group(1))]
    if cab == ['Valor', 'Dom']:
        linhas = [_TD.findall(tr) for tr in _TR.findall(match.group(2))]
        return _dons([l for l in linhas if len(l) == 2], _cartas.usados) or match.group(0)
    if (len(cab) < 4 or not re.fullmatch(r'd\d+', cab[0])
            or cab[1] not in ('Habilidade', 'Magia') or cab[2] != 'Custo'):
        return match.group(0)
    linhas = [_TD.findall(tr) for tr in _TR.findall(match.group(2))]
    linhas = [l for l in linhas if len(l) == len(cab)]
    usados = _cartas.usados
    custos = sorted({_custo(l[2])[0] for l in linhas},
                    key=lambda c: (not c.isdigit(), int(c) if c.isdigit() else 99, c))
    chips = ''.join(
        f'<button type="button" class="fj-chip" data-custo="{c}" aria-pressed="false">'
        f'{"Passiva" if c == "passiva" else ("Outro" if c == "outro" else c)}</button>'
        for c in custos)
    dado = cab[0]
    # listas parciais (ex.: d12 do Retornado, 7–12 de cada tipo) só sorteiam entre si
    rolar = f'Rolar {dado}' if len(linhas) >= int(dado[1:]) else 'Sortear desta lista'
    return (
        f'<div class="fj-habs" data-dado="{dado}">'
        '<div class="fj-habs-barra" data-search-exclude>'
        f'<input type="search" class="fj-busca" placeholder="Procurar {cab[1].lower()}…" '
        f'aria-label="Procurar {cab[1].lower()}">'
        f'<div class="fj-chips" role="group" aria-label="Custo"><span class="fj-chips-rotulo">'
        f'Custo{"" if _cartas.recurso == "Mana" else " (" + _cartas.recurso + ")"}</span>{chips}</div>'
        f'<button type="button" class="fj-rolar" title="Rola {dado} na lista">'
        f'<span class="fj-rolar-dado" aria-hidden="true">{dado[1:]}</span> {rolar}</button>'
        '</div>'
        f'<div class="fj-habs-lista">{"".join(_carta(cab, l, usados, _cartas.recurso) for l in linhas)}</div>'
        '<p class="fj-galeria-vazia" hidden>Nenhuma habilidade com esse filtro.</p>'
        '</div>\n'
    )


_TABELA_INTEIRA = re.compile(r'<table>\s*<thead>(.*?)</thead>\s*<tbody>(.*?)</tbody>\s*</table>', re.S)


def _outras_tabelas(match):
    """Tabelas que sobraram depois das cartas:
    - com dado na primeira coluna (d6, d12, 2d6...): ganham o botão de rolar;
    - a de progressão: marca os níveis com 2 avanços."""
    cab = [_texto(t) for t in _TH.findall(match.group(1))]
    if not cab:
        return match.group(0)
    if 'Nível' in cab and 'Avanços' in cab:
        col = cab.index('Avanços')

        def marcar(tr):
            tds = _TD.findall(tr.group(1))
            duplo = len(tds) > col and _texto(tds[col]) == '2'
            return '<tr class="fj-avanco-duplo">' if duplo else '<tr>'
        corpo = re.sub(r'<tr>((?:(?!</tr>).)*)', lambda m: marcar(m) + m.group(1),
                       match.group(2), flags=re.S)
        return match.group(0).replace(match.group(2), corpo, 1)
    dado = re.fullmatch(r'(\d*)d(\d+)', cab[0])
    if dado:
        rotulo = cab[0]
        return (f'<div class="fj-rolavel" data-dado="{rotulo}">'
                '<button type="button" class="fj-rolar fj-rolar-tabela" data-search-exclude>'
                f'<span class="fj-rolar-dado" aria-hidden="true">{dado.group(2)}</span> '
                f'Rolar {rotulo}</button>'
                f'{match.group(0)}</div>')
    return match.group(0)


def on_page_content(html_, page, **kwargs):
    src = page.file.src_uri
    if not src.startswith('classes/') or src == 'classes/index.md':
        return html_
    _cartas.usados = set()
    _cartas.recurso = _RECURSO.get(src[len('classes/'):-len('.md')], 'Mana')
    html_ = _TABELA.sub(_cartas, html_)
    return _TABELA_INTEIRA.sub(_outras_tabelas, html_)
