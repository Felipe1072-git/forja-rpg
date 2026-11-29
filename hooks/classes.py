"""Galeria de classes do Forja RPG.

Na página Classes, monta uma galeria de cartões (arte, nome, base e atributo)
a partir das próprias páginas de classe, na ordem do `nav` (Clássicas e
Exóticas). Clicar num cartão abre um painel com o resumo da classe
(assets/js/classes.js). Sem JavaScript, o cartão é só um link para a página.

Nas páginas de classe: botão "Trocar classe" com a mesma galeria, cabeçalho
tipo ficha (arte, Base, Atributo, Armas, Armaduras e o botão do Gerador) e a
classe anterior e a próxima no fim.

As tabelas de classes continuam no Markdown, só ficam dobradas no site.
Nada para manter à mão: classe nova no `nav`, com epígrafe, arte, Base,
Atributo principal, Armas, Armaduras e Vocação, aparece sozinha.

As miniaturas das artes são geradas no fim do build em
assets/images/classes/mini/ (com Pillow; sem ele, copia a arte inteira).
"""
import html
import json
import os
import re
import shutil
from urllib.parse import quote

import markdown as _markdown
from mkdocs.utils import get_relative_url

_PAGINA = 'classes/index.md'
_MINI = 'assets/images/classes/mini'
_TABELA_CLASSES = re.compile(
    r'(<table>\s*<thead>\s*<tr>\s*<th[^>]*>Classe</th>.*?</table>)', re.S)


def _grupos(nav):
    """Devolve [(grupo, [arquivo.md, ...]), ...] da aba Classes do nav."""
    for item in nav:
        if isinstance(item, dict) and 'Classes' in item:
            grupos = []
            for sub in item['Classes']:
                if isinstance(sub, dict):
                    for nome, lista in sub.items():
                        if isinstance(lista, list):
                            grupos.append((nome, [list(x.values())[0] for x in lista
                                                  if isinstance(x, dict)]))
            return grupos
    return []


def _inline(texto):
    """Markdown de uma linha para HTML, sem o <p> em volta."""
    saida = _markdown.markdown(texto.strip())
    return re.sub(r'^<p>|</p>$', '', saida)


def _limpo(texto):
    return re.sub(r'[*_`]', '', texto).strip()


def _campo(texto, termo):
    m = re.search(r'^\*\*' + re.escape(termo) + r'\.\*\*\s*(.+)$', texto, re.M)
    return m.group(1).strip() if m else ''


def _classe(docs, rel):
    with open(os.path.join(docs, rel), encoding='utf-8') as f:
        texto = f.read()
    slug = os.path.splitext(os.path.basename(rel))[0]
    nome = re.search(r'^# (.+)$', texto, re.M).group(1).strip()
    epigrafe = re.search(r'\n\n(.+)\n\{ \.epigrafe \}', texto)
    arte = re.search(r'!\[([^\]]*)\]\(([^)]+)\)\{[^}]*fj-arte-classe', texto)
    base = re.search(r'\*\*Base\.\*\* (d\d+)', texto)
    vocacao = re.search(r'^\*\*Vocação: (.+?)\.\*\*\s*(.+)$', texto, re.M)

    # nomes das habilidades: a primeira tabela "| dN | Habilidade/Magia |"
    habilidades = []
    m = re.search(r'^\| d\d+ \| (?:Habilidade|Magia) \|.*\n\|[-| ]+\|\n((?:\|.*\n?)+)', texto, re.M)
    if m:
        for linha in m.group(1).strip().split('\n'):
            celulas = [c.strip() for c in linha.strip().strip('|').split(' | ')]
            if len(celulas) > 1:
                habilidades.append(_limpo(re.sub(r'\*\([^)]*\)\*', '', celulas[1])))

    return {
        'slug': slug,
        'rel': rel,
        'nome': nome,
        'epigrafe': _inline(epigrafe.group(1)) if epigrafe else '',
        'arte': os.path.basename(arte.group(2)) if arte else '',
        'alt': arte.group(1) if arte else nome,
        'base': base.group(1) if base else '',
        # só a primeira frase (o Empíreo explica a regra logo depois)
        'atributo': _limpo(_campo(texto, 'Atributo principal')).split('. ')[0].rstrip('.'),
        'armas': _inline(_campo(texto, 'Armas').rstrip('.')),
        'armaduras': _inline(_campo(texto, 'Armaduras').rstrip('.')),
        'vocacao': vocacao.group(1).strip() if vocacao else '',
        'vocacao_texto': _inline(vocacao.group(2)) if vocacao else '',
        'habilidades': habilidades,
    }


def _cartao(c, href, mini, face, atual=False):
    e = html.escape
    selo = (f'<span class="fj-classe-face" title="Face {face} do d20">{face}</span>'
            if face else '<span class="fj-classe-exotica">Exótica</span>')
    arte = (f'<img src="{mini}" alt="" loading="lazy" decoding="async">'
            if c['arte'] else '')
    marca = ' fj-classe-atual" aria-current="page' if atual else ''
    return (
        f'<a class="fj-classe{marca}" href="{href}" data-slug="{e(c["slug"])}" '
        f'data-grupo="{"classica" if face else "exotica"}" data-base="{e(c["base"])}" '
        f'data-busca="{e((c["nome"] + " " + c["atributo"]).lower())}">'
        f'{selo}'
        f'<span class="fj-classe-arte">{arte}</span>'
        f'<span class="fj-classe-nome">{e(c["nome"])}</span>'
        f'<span class="fj-classe-info"><b>{e(c["base"])}</b> · {e(c["atributo"])}</span>'
        '</a>'
    )


def _galeria(classes, page, files, modo='previa', atual=''):
    """modo 'previa': clicar abre o painel de resumo (página Classes).
    modo 'ir': clicar vai direto para a página (seletor nas páginas de classe)."""
    filtros_base = ''.join(
        f'<button type="button" class="fj-chip" data-base="{d}" aria-pressed="false">{d}</button>'
        for d in ('d4', 'd6', 'd8', 'd10', 'd12'))
    cartoes, dados = [], []
    for c in classes:
        arquivo = files.get_file_from_path(c['rel'])
        href = get_relative_url(arquivo.url, page.url) if arquivo else c['rel']
        mini = get_relative_url(f'{_MINI}/{c["slug"]}.webp', page.url)
        arte = get_relative_url(f'assets/images/classes/{c["arte"]}', page.url) if c['arte'] else ''
        cartoes.append(_cartao(c, href, mini, c['face'], c['slug'] == atual))
        d = {k: v for k, v in c.items() if k not in ('rel', 'arte')}
        d.update(href=href, arte=arte)
        dados.append(d)
    json_dados = ('<script type="application/json" class="fj-classes-dados">'
                  + json.dumps(dados, ensure_ascii=False).replace('</', '<\\/')
                  + '</script>') if modo == 'previa' else ''
    return (
        f'<div class="fj-galeria" data-modo="{modo}">'
        '<div class="fj-galeria-barra">'
        '<div class="fj-abas" role="group" aria-label="Grupo">'
        '<button type="button" class="fj-aba" data-grupo="todas" aria-pressed="true">Todas</button>'
        '<button type="button" class="fj-aba" data-grupo="classica" aria-pressed="false">Clássicas</button>'
        '<button type="button" class="fj-aba" data-grupo="exotica" aria-pressed="false">Exóticas</button>'
        '</div>'
        f'<div class="fj-chips" role="group" aria-label="Base">{filtros_base}</div>'
        '<input type="search" class="fj-busca" placeholder="Procurar classe ou atributo…" aria-label="Procurar classe">'
        '<button type="button" class="fj-rolar" title="Rola 1d20 entre as 20 clássicas (Personagem Aleatório)">'
        '<span class="fj-rolar-dado" aria-hidden="true">20</span> Rolar classe</button>'
        '</div>'
        f'<div class="fj-classes">{"".join(cartoes)}</div>'
        '<p class="fj-galeria-vazia" hidden>Nenhuma classe com esse filtro.</p>'
        + json_dados +
        '</div>\n'
    )


def _seletor(classes, page, files, atual):
    """Botão "Trocar classe" e a janela com a galeria, para as páginas de classe."""
    return (
        '<button type="button" class="fj-trocar" aria-haspopup="dialog" data-search-exclude>'
        '<span class="fj-trocar-icone" aria-hidden="true"></span> Trocar classe</button>'
        '<dialog class="fj-seletor" aria-label="Escolha uma classe" data-search-exclude>'
        '<div class="fj-seletor-folha md-typeset">'
        '<div class="fj-seletor-topo">'
        '<span class="fj-seletor-titulo">Escolha uma classe</span>'
        '<button type="button" class="fj-painel-btn fj-seletor-fechar" aria-label="Fechar">&#215;</button>'
        '</div>'
        + _galeria(classes, page, files, 'ir', atual) +
        '</div></dialog>\n'
    )


def _dobrar_tabela(match):
    return ('<details class="fj-tabela-classes"><summary>Ver como tabela</summary>'
            + match.group(1) + '</details>')


_CACHE = {}


def on_pre_build(config, **kwargs):
    _CACHE.clear()


def _todas(config):
    if 'classes' not in _CACHE:
        classes = []
        for grupo, lista in _grupos(config['nav']):
            for i, rel in enumerate(lista, 1):
                c = _classe(config['docs_dir'], rel)
                c['face'] = i if grupo == 'Clássicas' else 0
                c['grupo'] = grupo
                classes.append(c)
        _CACHE['classes'] = classes
    return _CACHE['classes']


# --------------------------------------------- cabeçalho da página de classe

_ITEM = r'<div class="fj-item"><div class="fj-termo">{}</div><div class="fj-texto">(.*?)</div></div>'
_ARTE_CLASSE = re.compile(r'<p><img [^>]*class="fj-arte fj-arte-classe"[^>]*/?>\s*</p>')


def _numeros_da_base(texto):
    """Lê a linha Base ("d8: 3 habilidades iniciais, 3 de Mana por nível, ...")
    e devolve [(valor, rótulo), ...] para os quadros do cabeçalho."""
    numeros = []
    m = re.match(r'\s*(d\d+)', texto)
    if not m:
        return []
    numeros.append((m.group(1), 'Dado de vida'))
    m = re.search(r'(\d+) habilidades iniciais', texto)
    if m:
        numeros.append((m.group(1), 'Habilidades iniciais'))
    m = re.search(r'(\d+) de (\w+) por nível', texto)
    if m:
        numeros.append((m.group(1), f'{m.group(2)} por nível'))
    m = re.search(r'nos níveis ([\d, e]+?)\s*\(', texto)
    if m:
        numeros.append((m.group(1).strip(), 'Níveis com 2 avanços'))
    elif 'em todo nível' in texto:
        numeros.append(('Todos', 'Níveis com 2 avanços'))
    elif '1 avanço por nível' in texto:
        numeros.append(('Nenhum', 'Níveis com 2 avanços'))
    return numeros


def _cabecalho(html_, c, page, files):
    """Junta a arte, a Base, o Atributo, as Armas e as Armaduras num bloco
    tipo ficha logo depois da epígrafe. Se algo não bater, não mexe."""
    arte = _ARTE_CLASSE.search(html_)
    lista = re.search(r'<div class="fj-lista">.*?</div></div></div>', html_, re.S)
    if not arte or not lista:
        return html_
    campos, resto = {}, lista.group(0)
    for termo in ('Classe exótica', 'Base', 'Atributo principal', 'Armas', 'Armaduras'):
        m = re.search(_ITEM.format(re.escape(termo)), resto, re.S)
        if m:
            campos[termo] = m.group(1)
            resto = resto.replace(m.group(0), '', 1)
    numeros = _numeros_da_base(campos.get('Base', ''))
    if not numeros:
        return html_

    e = html.escape
    if c['face']:
        selo = f'<span class="fj-ficha-selo">Clássica · face {c["face"]} do d20</span>'
    else:
        selo = ('<span class="fj-ficha-selo fj-ficha-selo-exotica" title="'
                + e(re.sub(r'<[^>]+>', '', campos.get('Classe exótica', ''))) +
                '">Exótica · combine com o Mestre</span>')
    quadros = ''.join(f'<div class="fj-ficha-num"><b>{e(v)}</b><span>{e(r)}</span></div>'
                      for v, r in numeros)
    linhas = ''.join(
        f'<div class="fj-item"><div class="fj-termo">{t}</div><div class="fj-texto">{campos[t]}</div></div>'
        for t in ('Atributo principal', 'Armas', 'Armaduras') if t in campos)
    gerador = get_relative_url('gerador/', page.url) + '?classe=' + quote(c['nome'])
    bloco = (
        '<div class="fj-ficha-classe">'
        f'<div class="fj-ficha-arte">{arte.group(0)}</div>'
        '<div class="fj-ficha-dados">'
        f'{selo}'
        f'<div class="fj-ficha-numeros">{quadros}</div>'
        f'<div class="fj-lista">{linhas}</div>'
        f'<a class="md-button md-button--primary fj-ficha-criar" href="{gerador}">'
        'Criar personagem com esta classe &#8594;</a>'
        '</div></div>\n'
    )
    # a lista de regras perde os itens que subiram para o cabeçalho
    if resto == '<div class="fj-lista"></div>':
        resto = ''
    html_ = html_.replace(lista.group(0), resto, 1)
    return html_.replace(arte.group(0), bloco, 1)


def _vizinhas(classes, c, page, files):
    """Classe anterior e próxima (na ordem do nav), com a arte, no fim da página."""
    i = classes.index(c)
    ant, prox = classes[i - 1], classes[(i + 1) % len(classes)]

    def cartao(v, rotulo, lado):
        arquivo = files.get_file_from_path(v['rel'])
        href = get_relative_url(arquivo.url, page.url) if arquivo else v['rel']
        mini = get_relative_url(f'{_MINI}/{v["slug"]}.webp', page.url)
        return (f'<a class="fj-vizinha fj-vizinha-{lado}" href="{href}">'
                f'<img src="{mini}" alt="" loading="lazy">'
                f'<span><small>{rotulo}</small>{html.escape(v["nome"])}</span></a>')

    return ('<nav class="fj-vizinhas" aria-label="Outras classes" data-search-exclude>'
            + cartao(ant, '&#8592; Anterior', 'ant') + cartao(prox, 'Próxima &#8594;', 'prox')
            + '</nav>\n')


def on_page_content(html_, page, config, files, **kwargs):
    src = page.file.src_uri
    if src == _PAGINA:
        classes = _todas(config)
        html_ = _TABELA_CLASSES.sub(_dobrar_tabela, html_)
        # a galeria entra logo depois do primeiro parágrafo (a introdução)
        return html_.replace('</p>', '</p>\n' + _galeria(classes, page, files), 1)
    if src.startswith('classes/'):
        classes = _todas(config)
        atual = next((c for c in classes if c['rel'] == src), None)
        if atual:
            html_ = _cabecalho(html_, atual, page, files)
            html_ += _vizinhas(classes, atual, page, files)
            # o botão entra antes do título, flutuando à direita dele
            return html_.replace('<h1', _seletor(classes, page, files, atual['slug']) + '<h1', 1)
    return html_


def on_post_build(config, **kwargs):
    origem = os.path.join(config['docs_dir'], 'assets', 'images', 'classes')
    destino = os.path.join(config['site_dir'], *_MINI.split('/'))
    os.makedirs(destino, exist_ok=True)
    try:
        from PIL import Image
    except ImportError:
        Image = None
    for nome in os.listdir(origem):
        if not nome.endswith('.webp'):
            continue
        de, para = os.path.join(origem, nome), os.path.join(destino, nome)
        if os.path.exists(para) and os.path.getmtime(para) >= os.path.getmtime(de):
            continue
        if Image is None:
            shutil.copyfile(de, para)
            continue
        with Image.open(de) as im:
            im.thumbnail((300, 400))
            im.save(para, 'WEBP', quality=70)
