"""Área do Mestre do site: o mundo de Aethelgard como uma wiki, sem senha.

O conteúdo é o próprio `mundo-mestre.md` (ignorado pelo git, como toda nota
`*-mestre.md`). A ARVORE, logo abaixo, diz em que página cada seção ## do mundo
entra, do mundo para o continente, a região e o lugar:

- Início: a introdução e cartões para as partes da área;
- Na Mesa: o material de mesa da lista MATERIAL (notas, sessões, viagem, vila,
  bestiário, Cidadela Escarlate), cada um com o PDF para baixar, quando houver;
  os nomes dos jogadores (`fichas/personalizadas/jogadores.json`) viram os nomes
  dos personagens;
- Aethelgard > Aldmere > Drayone > cada lugar numerado (`## N. Nome`), a Treva, o
  Relógio do Fim; cada página com o mapa dela (`mundo/*.webp` de `mundo.py`,
  `regioes/*.webp` de `regioes.py`, `mapa-treva.png`) e cartões para as de baixo;
- Personagens: a galeria (uma página por personagem da Teia, em quem/) e A Teia;
- Oficina do Mestre: como preencher, mistura de ideias e como os mapas são feitos.

Cada parte vira HTML, com as imagens embutidas, e vai para
`docs/assets/data/mestre/<parte>.json` (em base64, sem cifra: a área não tem
mais senha, decisão do autor em 11/12/2026). As páginas em `docs/area-mestre/`
são quase vazias; o navegador lê o JSON e monta o conteúdo
(`docs/assets/js/area-mestre.js`). O menu da Área do Mestre no `mkdocs.yml` é
reescrito a partir da ARVORE: página nova entra só na ARVORE.

Rode de novo sempre que mudar o mundo ou o mapa.

Uso:
    python campanhas/aethelgard/area_mestre.py
"""
import base64
from html import escape
import io
import json
import posixpath
import re
import sys
import unicodedata
from pathlib import Path

import markdown
from PIL import Image

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
MUNDO = AQUI / 'mundo-mestre.md'
RESUMOS = AQUI / 'personagens-mestre.md'   # resumo e retrato de cada personagem da Teia
PAGINAS = RAIZ / 'docs' / 'area-mestre'
DADOS = RAIZ / 'docs' / 'assets' / 'data' / 'mestre'
MKDOCS = RAIZ / 'mkdocs.yml'

DRAYONE_P = 'aethelgard/aldmere/drayone/'


def pag(titulo, pagina, secoes=(), filhos=(), **extra):
    """Uma página da árvore. secoes: títulos ## do mundo-mestre.md, na ordem; a primeira abre a página
    sem título, as outras ganham o ## delas (ou (título, outro título) para trocar o ## na página)."""
    return dict(titulo=titulo, pagina=pagina, secoes=list(secoes), filhos=list(filhos), **extra)


# A árvore da Área do Mestre, como uma wiki: do mundo para a região, da região para o lugar.
# O menu do mkdocs.yml (seção Área do Mestre) é escrito a partir daqui; mude só aqui.
# pagina: caminho a partir de docs/area-mestre/, sem .md (".../index" é a página da seção).
# mapa: imagem (de campanhas/aethelgard/) no alto da página e no cartão dela.
# cartoes: título dos cartões das páginas de baixo; cartoes_no_fim: depois de todo o texto.
# quem: a página ganha "Quem Aparece Aqui" com os retratos de quem ela cita.
# Nos filhos, 'LUGARES' são os lugares numerados (## N. Nome) que não estão em outro canto, e um
# texto solto é o nome de um lugar numerado.
ARVORE = [
    pag('Na Mesa', 'mesa/index', especial='mesa',
        intro='O que se usa na sessão, com o PDF de impressão para baixar quando houver.'),
    pag('Aethelgard', 'aethelgard/index', ['Aethelgard'], mapa='mundo/mundo.webp', cartoes='Os Continentes',
        filhos=[
            pag('O Império de Aldmere', 'aethelgard/aldmere/index', ['O Império de Aldmere'],
                menu='Aldmere, O Império', mapa='mundo/aldmere.webp', quem=True,
                cartoes='Por Dentro do Império', cartoes_no_fim=True, filhos=[
                    pag('Drayone', DRAYONE_P + 'index', ['Drayone', ('Os Lugares', 'Hexágonos e Distâncias')],
                        mapa='mundo/drayone.webp', cartoes='Os Lugares', filhos=[
                            'LUGARES',
                            pag('A Treva', DRAYONE_P + 'a-treva/index', ['A Treva'], mapa='mapa-treva.png',
                                quem=True, cartoes='Na Treva', filhos=['Os Drows da Treva'],
                                frase='O subterrâneo embaixo de Drayone: drows, anões cinzentos, '
                                      'devoradores de mente e um mar sem sol.'),
                            pag('Como a Região Funciona', DRAYONE_P + 'como-a-regiao-funciona',
                                ['Como a Região Funciona'], quem=True),
                            pag('O Relógio do Fim', DRAYONE_P + 'o-relogio-do-fim', ['O Relógio do Fim']),
                        ]),
                ]),
            pag('Sylmareth, As Terras Velhas', 'aethelgard/sylmareth', ['Sylmareth, As Terras Velhas'],
                mapa='mundo/sylmareth.webp'),
            pag('Ophidra, O Império Afogado', 'aethelgard/ophidra', ['Ophidra, O Império Afogado'],
                mapa='mundo/ophidra.webp'),
        ]),
    pag('Personagens', 'quem/index', especial='personagens',
        frase='Todo mundo da Teia, com retrato, resumo e onde aparece.', filhos=[
            pag('A Teia', 'a-teia', ['A Teia Desenhada', ('A Teia', 'Quem Quer o Quê')],
                frase='Quem quer o quê de quem, num desenho que se toca.'),
        ]),
    pag('Oficina do Mestre', 'oficina/index',
        intro='Para escrever o mundo: como preencher um lugar, o que fazer quando travar e como os mapas são feitos.',
        filhos=[
            pag('Como Preencher', 'oficina/como-preencher', ['Como Preencher']),
            pag('Mistura de Ideias', 'oficina/mistura-de-ideias', ['Mistura de Ideias']),
            pag('Os Mapas', 'oficina/os-mapas', ['Os Mapas']),
        ]),
]
LUGARES_PRIMEIRO = ['Java', 'Torre Vermelha']   # a casa do grupo abre a lista; os outros, pelo número
# Cartões da página Início, pelo título da página
ATALHOS = ['Na Mesa', 'Aethelgard', 'Drayone', 'Personagens', 'A Teia', 'O Relógio do Fim', 'Oficina do Mestre']

# Calendário de Aethelgard e o mês da marca 1 do Relógio do Fim (sugestão: November de 248)
MESES = ['Janvar', 'Fevrar', 'Marcion', 'Abrel', 'Maiel', 'Junar', 'Julvar', 'Agoston', 'Setember',
         'Otubrin', 'November', 'Dezember']
INICIO_RELOGIO = {'mes': 10, 'ano': 248}

CAMPANHAS = AQUI.parent
JOGADORES = RAIZ / 'fichas' / 'personalizadas' / 'jogadores.json'
# Material de mesa: (grupo, título da página, nota em campanhas/, PDF em campanhas/ ou None, lugares).
# A página fica em mesa/<slug do título>, com o PDF para baixar; os lugares (títulos de páginas do
# mundo) ganham um link para ela, e ela um link para eles.
MATERIAL = [
    ('Campanha', 'Notas da Campanha', 'aethelgard-mestre.md', None, ()),
    ('Campanha', 'Sessão 1: O Sino da Capela', 'o-sino-da-capela-mestre.md', 'o-sino-da-capela-v4-mestre.pdf',
     ('Java',)),
    ('Campanha', 'Quadro de Missões', 'aethelgard/quadro-mestre.md', 'aethelgard/pdf/quadro-missoes.pdf', ('Java',)),
    ('Campanha', 'De Java a Torre Vermelha', 'aethelgard/viagem-torre-vermelha-mestre.md',
     'aethelgard/pdf/viagem-torre-vermelha.pdf', ('Java', 'Torre Vermelha')),
    ('Campanha', 'A Mãe dos Morros', 'aethelgard/mae-dos-morros-mestre.md', 'aethelgard/pdf/mae-dos-morros.pdf',
     ('Torre Vermelha',)),
    ('Campanha', 'A Mina da Treva', 'aethelgard/mina-da-treva-mestre.md', 'aethelgard/pdf/mina-da-treva.pdf',
     ('A Treva', 'Os Drows da Treva')),
    ('Campanha', 'Torre Vermelha: a Vila', 'aethelgard/torre-vermelha-mestre.md', 'aethelgard/pdf/torre-vermelha.pdf',
     ('Torre Vermelha',)),
    ('Campanha', 'Quem É Quem em Torre Vermelha', 'aethelgard/torre-vermelha-npcs.md',
     'aethelgard/pdf/torre-vermelha-npcs.pdf', ('Torre Vermelha',)),
    ('Campanha', 'Bestiário', 'bestiario-mestre.md', None, ()),
    ('Cidadela Escarlate', 'A Cidadela Escarlate', 'cidadela-escarlate-mestre.md', None, ('Torre Vermelha',)),
    ('Cidadela Escarlate', 'Miniaturas da Cidadela', 'cidadela-escarlate-miniaturas-mestre.md', None, ()),
]


def slug(texto):
    t = unicodedata.normalize('NFD', texto).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def embutir_imagens(html, base=AQUI):
    """Troca cada <img src="arquivo"> local por uma imagem WebP embutida.

    Retratos (classe fj-retrato-mestre) encolhem para 360 px; o resto fica inteiro.
    """
    def troca(tag):
        m = re.search(r'src="(?!data:|https?:)([^"]+)"', tag.group(0))
        if not m:
            return tag.group(0)
        im = Image.open((base / m.group(1)).resolve()).convert('RGB')
        if 'fj-retrato-mestre' in tag.group(0):
            im.thumbnail((360, 360))
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=82, method=6)
        dado = base64.b64encode(buf.getvalue()).decode('ascii')
        return tag.group(0).replace(m.group(0), f'src="data:image/webp;base64,{dado}"')
    return re.sub(r'<img[^>]*>', troca, html)


def sem_jogadores(md):
    """Troca o nome de cada jogador pelo nome do personagem dele."""
    if not JOGADORES.exists():
        return md
    for personagem, jogador in json.loads(JOGADORES.read_text(encoding='utf-8')).items():
        nomes = {jogador, jogador.replace('Natan', 'Nathan')}
        for nome in nomes:
            md = re.sub(rf' \({re.escape(nome)}\)', '', md)   # "Norvik (Fulano)" vira "Norvik"
            md = re.sub(rf'\b{re.escape(nome)}\b', personagem.title(), md)
    return md.replace('| Jogador | Personagem |', '| Personagem | Quem é |')


def cartoes_npc(md, base):
    """Cartões de Quem É Quem (### Nome, retrato:, papel:) viram título, retrato e papel."""
    def cartao(m):
        nome, corpo = m.group(1).strip(), m.group(2)
        if nome == '—':
            return ''
        ret = re.search(r'^retrato:\s*(\S+)', corpo, re.M)
        papel = re.search(r'^papel:\s*(.+)$', corpo, re.M)
        texto = re.sub(r'^(retrato|papel):.*$\n?', '', corpo, flags=re.M).strip()
        saida = f'### {nome}\n\n'
        if ret:
            achado = next((p for p in (base / 'retratos').glob(ret.group(1) + '.*')), None)
            if achado:
                saida += f'![{nome}](retratos/{achado.name}){{ .fj-retrato-mestre }}\n\n'
        if papel:
            saida += f'*{papel.group(1).strip()}*\n\n'
        return saida + texto + '\n\n'
    md = re.sub(r'^Cada cartão:.*$', '', md, flags=re.M)
    return re.sub(r'^### (.+)\n((?:(?!^### ).*\n?)*)', cartao, md, flags=re.M)


def ler_material(arquivo):
    """Lê uma nota de mesa e limpa o que é só do PDF (título, marcadores <!-- -->)."""
    caminho = CAMPANHAS / arquivo
    md = caminho.read_text(encoding='utf-8')
    md = re.sub(r'^# .*\n', '', md, count=1)
    md = re.sub(r'<!--.*?-->\n?', '', md, flags=re.S)
    if 'retrato:' in md:
        md = cartoes_npc(md, caminho.parent)
    return sem_jogadores(md), caminho.parent


def dividir():
    """Devolve (introdução, [(título, linhas)]) para cada seção ## do mundo."""
    linhas = MUNDO.read_text(encoding='utf-8').split('\n')
    intro, secoes = [], []
    for linha in linhas:
        if linha.startswith('# '):
            continue
        if linha.startswith('## '):
            secoes.append((linha[3:].strip(), []))
        elif secoes:
            secoes[-1][1].append(linha)
        else:
            intro.append(linha)
    return intro, secoes


def caminho_de(pagina):
    """'aethelgard/index' -> 'aethelgard/'; 'mesa/bestiario' -> 'mesa/bestiario/'; 'index' -> ''."""
    if pagina == 'index':
        return ''
    return pagina[:-len('index')] if pagina.endswith('/index') else pagina + '/'


def frase(md):
    """A linha do cartão: o **Numa frase.** da página ou, sem ele, a primeira frase do texto."""
    m = re.search(r'^\*\*Numa frase\.\*\*\s*(.+)$', md, re.M)
    if m:
        texto = m.group(1)
    else:
        texto = next((l for l in md.split('\n') if l.strip() and not re.match(r'\s*[|!#<\-0-9]', l)
                      and 'Toque no mapa' not in l), '')
        texto = re.sub(r'^\*\*[^*]+\*\*\s*', '', texto.strip())
        texto = re.split(r'(?<=[.!?])\s', texto, maxsplit=1)[0]
    texto = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', texto)
    return re.sub(r'[*_`]', '', texto).strip()


def miniatura_mapa(arquivo, px=520):
    """Mapa encolhido para o cartão, como data URI WebP."""
    im = Image.open(AQUI / arquivo).convert('RGB')
    im.thumbnail((px, px))
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=74, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def cartoes_html(alvos, de):
    """Cartões no visual da galeria de classes: mapa (se houver), nome e a frase da página."""
    h = '<div class="fj-classes fj-wiki-grade">\n'
    for n in alvos:
        arte = (f'<span class="fj-classe-arte fj-wiki-arte" aria-hidden="true">'
                f'<img class="fj-sem-ampliar" src="{miniatura_mapa(n["mapa_cartao"])}" alt="" loading="lazy" '
                f'decoding="async"></span>'
                if n.get('mapa_cartao') else '')
        h += (f'<a class="fj-classe fj-wiki-cartao{"" if arte else " fj-wiki-sem-arte"}" '
              f'href="{relativo(de, n["caminho"])}">{arte}'
              f'<span class="fj-classe-nome">{escape(n.get("menu", n["titulo"]))}</span>'
              f'<span class="fj-classe-info">{escape(n.get("frase", ""))}</span></a>\n')
    return h + '</div>\n'


def montar():
    """Devolve (partes, menu): as páginas [{parte, titulo, pagina, caminho, md, ...}] e a árvore pronta
    para o nav. Cada seção do mundo vai para a página que a ARVORE manda; as que sobram, para o Início."""
    intro, secoes = dividir()
    corpo = {t: '\n'.join(c) for t, c in secoes}
    numerados = {}   # nome do lugar -> (número, título da seção)
    for t, _ in secoes:
        m = re.match(r'(\d+)\.\s+(.*)', t)
        if m:
            numerados[m.group(2)] = (int(m.group(1)), t)
    citados = set()

    def citar(filhos):
        for f in filhos:
            if isinstance(f, str) and f != 'LUGARES':
                citados.add(f)
            elif isinstance(f, dict):
                citar(f['filhos'])
    citar(ARVORE)

    def lugar(nome, pasta):
        n, t = numerados[nome]
        return pag(nome, pasta + slug(nome), [t], quem=True, numero=n, lugar=True,
                   mapa_cartao=f'regioes/{slug(nome)}.webp' if (AQUI / 'regioes' / f'{slug(nome)}.webp').exists()
                   else None)

    def resolver(no):
        pasta = no['pagina'].rsplit('/', 1)[0] + '/' if '/' in no['pagina'] else ''
        filhos = []
        for f in no['filhos']:
            if f == 'LUGARES':
                livres = [nome for nome in numerados if nome not in citados]
                livres.sort(key=lambda nome: (LUGARES_PRIMEIRO.index(nome) if nome in LUGARES_PRIMEIRO
                                              else len(LUGARES_PRIMEIRO), numerados[nome][0]))
                filhos += [lugar(nome, pasta) for nome in livres]
            elif isinstance(f, str):
                filhos.append(lugar(f, pasta))
            else:
                filhos.append(f)
        no['filhos'] = [resolver(f) for f in filhos]
        no['caminho'] = caminho_de(no['pagina'])
        no['parte'] = {'personagens': 'personagens', 'mesa': 'na-mesa'}.get(no.get('especial'), slug(no['titulo']))
        no.setdefault('mapa_cartao', no.get('mapa'))
        primeira = no['secoes'][0] if no['secoes'] else None
        primeira = primeira[0] if isinstance(primeira, tuple) else primeira
        no['frase'] = no.get('frase') or (frase(corpo.get(primeira, '')) if primeira else no.get('intro', ''))
        return no

    arvore = [resolver(dict(n, filhos=list(n['filhos']))) for n in ARVORE]
    todas = []

    def andar(nos):
        for n in nos:
            todas.append(n)
            andar(n['filhos'])
    andar(arvore)
    por_titulo = {n['titulo']: n for n in todas}
    usadas = {(s[0] if isinstance(s, tuple) else s) for n in todas for s in n['secoes']}
    sobras = [(t, c) for t, c in secoes if t not in usadas]
    for t, _ in sobras:
        print(f'Área do Mestre: a seção "{t}" não está na ARVORE; foi para o Início')

    # material de mesa: mesa/<slug>, com os lugares dele
    material = []
    for grupo, titulo, arquivo, pdf, onde in MATERIAL:
        m = pag(titulo, f'mesa/{slug(titulo)}', grupo=grupo, arquivo=arquivo, pdf=pdf, onde=onde, material=True)
        m.update(caminho=caminho_de(m['pagina']), parte=slug(titulo))
        material.append(m)
        for nome in onde:
            if nome not in por_titulo:
                print(f'MATERIAL: "{titulo}" cita o lugar "{nome}", que não tem página')

    def ligar(texto, de):
        # "(veja A Grande Fenda)" vira link para a página
        def troca(m):
            alvo = por_titulo.get(m.group(1))
            return f'(veja [{m.group(1)}]({relativo(de, alvo["caminho"])}))' if alvo else m.group(0)
        return re.sub(r'\(veja ([^)]+)\)', troca, texto)

    por_numero = {str(n): por_titulo[nome] for nome, (n, _) in numerados.items() if nome in por_titulo}

    def linha_lugar(linha, de):
        m = re.match(r'\| (\d+) \| ([^|]+?) \|(.*)', linha)
        if m and m.group(1) in por_numero:
            return f'| {m.group(1)} | [{m.group(2)}]({relativo(de, por_numero[m.group(1)]["caminho"])}) |{m.group(3)}'
        return linha

    partes = []
    agora = []   # os relógios dos lugares
    for n in todas:
        if n.get('especial') == 'personagens':
            continue
        md, teia, cartoes = [], None, None
        if n.get('mapa'):
            md += ['Toque no mapa para ampliar.', '', f'![Mapa de {n.get("menu", n["titulo"])}]({n["mapa"]})', '']
        if n.get('intro'):
            md += [n['intro'], '']
        filhos = [f for f in n['filhos']]
        if n.get('especial') == 'mesa':
            grupo = None
            for m in material:
                if m['grupo'] != grupo:
                    md += ['', f'**{m["grupo"]}.**', '']
                    grupo = m['grupo']
                onde = ', '.join(f'[{o}]({relativo(n["caminho"], por_titulo[o]["caminho"])})'
                                 for o in m['onde'] if o in por_titulo)
                md.append(f'- [{m["titulo"]}]({relativo(n["caminho"], m["caminho"])})'
                          + (' (com PDF)' if m['pdf'] else '') + (f' · em {onde}' if onde else ''))
            md.append('')
        if filhos:
            cartoes = cartoes_html(filhos, n['caminho'])
        for i, s in enumerate(n['secoes']):
            titulo_md, titulo_pag = s if isinstance(s, tuple) else (s, s)
            texto = corpo[titulo_md]
            if titulo_md == 'A Teia Desenhada':
                texto, teia = separar_teia(texto)
            if titulo_md == 'Os Lugares':
                texto = '\n'.join(linha_lugar(l, n['caminho']) for l in texto.split('\n'))
            if i == 1 and cartoes and not n.get('cartoes_no_fim'):
                md += [f'## {n["cartoes"]}' if n.get('cartoes') else '', '', 'FJ-CARTOES', '']
            md += ([f'## {titulo_pag}', ''] if i else []) + [texto, '']
            if n.get('lugar'):
                passos = passos_agora(texto.split('\n'))
                if passos:
                    agora.append({'nome': n['titulo'], 'parte': n['parte'], 'passos': passos,
                                  'caminho': n['caminho']})
        if cartoes and 'FJ-CARTOES' not in md:
            md += [f'## {n["cartoes"]}' if n.get('cartoes') else '', '', 'FJ-CARTOES', '']
        daqui = [m for m in material if n['titulo'] in m['onde']]
        if daqui:
            md += ['## Na Mesa', '']
            md += [f'- [{m["titulo"]}]({relativo(n["caminho"], m["caminho"])})' + (' (com PDF)' if m['pdf'] else '')
                   for m in daqui] + ['']
        partes.append({'parte': n['parte'], 'titulo': n['titulo'], 'pagina': n['pagina'], 'caminho': n['caminho'],
                       'md': ligar('\n'.join(md), n['caminho']), 'base': AQUI, 'teia': teia, 'cartoes': cartoes,
                       'quem': n.get('quem')})
    for p in partes:
        if p['titulo'] == 'O Relógio do Fim':
            for a in agora:
                a['href'] = relativo(p['caminho'], a.pop('caminho'))
            p['md'], p['relogio'] = separar_relogio(p['md'], agora)

    # o Início: a introdução, os atalhos e o que sobrou
    md_inicio = '\n'.join(intro) + '\n\n## Por Onde Ir\n\nFJ-CARTOES\n'
    for t, c in sobras:
        md_inicio += f'\n\n## {t}\n' + '\n'.join(c)
    atalhos = [por_titulo[t] for t in ATALHOS if t in por_titulo]
    partes.insert(0, {'parte': 'index', 'titulo': 'Área do Mestre', 'pagina': 'index', 'caminho': '',
                      'md': ligar(md_inicio, ''), 'base': AQUI, 'cartoes': cartoes_html(atalhos, '')})
    for m in material:
        md, base = ler_material(m['arquivo'])
        onde = ', '.join(f'[{o}]({relativo(m["caminho"], por_titulo[o]["caminho"])})'
                         for o in m['onde'] if o in por_titulo)
        if onde:
            md = f'**Onde.** {onde}.\n\n' + md
        partes.append({'parte': m['parte'], 'titulo': m['titulo'], 'pagina': m['pagina'], 'caminho': m['caminho'],
                       'md': md, 'base': base, 'pdf': CAMPANHAS / m['pdf'] if m['pdf'] else None, 'material': True})
    return partes, arvore, material


def passos_agora(corpo):
    """Os passos numerados depois do parágrafo **Agora.** de um lugar.

    Cada passo começa com *Marca N.* ou *Marca N, se X tomou o castelo.*; vira
    {'texto', 'marca', 'dono'} para o relógio do lugar andar junto com o grande.
    """
    passos, dentro = [], False
    for linha in corpo:
        if linha.strip().startswith('**Agora.**'):
            dentro = True
        elif dentro:
            m = re.match(r'\d+\.\s+(.*)', linha)
            if m:
                texto = m.group(1)
                q = re.match(r'\*Marca (\d+)(?:, se (.+?) tomou o castelo)?\.\*\s*(.*)', texto)
                marca, dono = (int(q.group(1)), q.group(2)) if q else (None, None)
                if q:
                    texto = q.group(3)
                else:
                    print(f'Relógio: passo sem *Marca N.*: {texto[:50]}')
                passos.append({'texto': re.sub(r'\*+', '', texto).strip(), 'marca': marca, 'dono': dono})
            elif linha.strip() and passos:
                break
    return passos


def separar_relogio(md, agora):
    """Troca a linha **Relógio.** pelo relógio clicável e devolve (markdown, dados).

    As eras vêm dos títulos ### Era N: Nome (marcas A a B); os relógios dos lugares,
    dos passos de Agora de cada cartão.
    """
    eras = [{'nome': m.group(2), 'de': int(m.group(3)), 'ate': int(m.group(4))}
            for m in re.finditer(r'^### Era (\d+): (.+?) \(marcas (\d+) a (\d+)\)', md, re.M)]
    md, n = re.subn(r'^\*\*Relógio\.\*\*.*$', 'FJ-RELOGIO', md, count=1, flags=re.M)
    if not n:
        print('Relógio: não achei a linha **Relógio.**')
    return md, {'eras': eras, 'lugares': agora, 'meses': MESES, 'inicio': INICIO_RELOGIO}


def separar_teia(md):
    """Tira as tabelas Personagens e Fios da Teia Desenhada e devolve (markdown, dados).

    Tudo a partir do parágrafo **Personagens.** é dado: some do texto e vira o desenho.
    """
    if '| Personagem | Lado |' not in md:
        return md, None
    texto, _, dados = md.partition('**Personagens.**')
    pontos, fios = [], []
    for linha in dados.split('\n'):
        cel = [c.strip() for c in linha.strip().strip('|').split('|')]
        if not linha.startswith('|') or set(cel[0]) <= set('-') or cel[0] in ('Personagem', 'De'):
            continue
        if len(cel) == 4 and re.fullmatch(r'\d+\s*,\s*\d+', cel[2]):
            x, y = (int(v) for v in cel[2].split(','))
            pontos.append([cel[0], cel[1], x, y, cel[3]])
        elif len(cel) == 4:
            fios.append(cel)
    nomes = {p[0] for p in pontos}
    for de, para, *_ in fios:
        for nome in (de, para):
            if nome not in nomes:
                print(f'Teia: o fio {de} -> {para} cita "{nome}", que não está em Personagens')
    return texto + '\n\nFJ-TEIA\n', {'pontos': pontos, 'fios': fios}


LADOS_ORDEM = ['Vivos', 'Fenda', 'Drows', 'Fadas', 'Mortos', 'Horda', 'Mente', 'Outros']
ARTIGOS = ('O ', 'A ', 'Os ', 'As ')


def ler_personagens():
    """Os personagens da Teia Desenhada, cada um com página própria em area-mestre/quem/.

    Vêm da tabela Personagens; os laços, da tabela Fios; os outros jeitos de chamar
    cada um ("Broz" para "Prefeito Broz"), da tabela Outros nomes. Nome com artigo
    ("O aboleth") também vale sem ele. O grupo fica de fora: aparece em todo lugar.
    """
    _, secoes = dividir()
    corpo = next((c for t, c in secoes if t == 'A Teia Desenhada'), [])
    pontos, fios, apelidos = [], [], {}
    for linha in corpo:
        cel = [c.strip() for c in linha.strip().strip('|').split('|')]
        if not linha.startswith('|') or set(cel[0]) <= set('-') or cel[0] in ('Personagem', 'De'):
            continue
        if len(cel) == 4 and re.fullmatch(r'\d+\s*,\s*\d+', cel[2]):
            pontos.append({'nome': cel[0], 'lado': cel[1], 'nota': cel[3]})
        elif len(cel) == 4:
            fios.append(cel)
        elif len(cel) == 2:
            apelidos[cel[0]] = [a.strip() for a in cel[1].split(',') if a.strip()]
    pessoas, resumos = [], ler_resumos()
    for p in pontos:
        if p['lado'] == 'Grupo':
            continue
        nomes = [p['nome']] + apelidos.pop(p['nome'], [])
        if p['nome'].startswith(ARTIGOS):
            nomes.append(p['nome'].split(' ', 1)[1])
        # nome próprio (linha nome: em personagens-mestre.md): vira o título do cartão e da página
        proprio = resumos.get(p['nome'], {}).get('nome')
        if proprio and proprio not in nomes:
            nomes.append(proprio)
        p.update(slug=slug(p['nome']), nomes=nomes, caminho=f'quem/{slug(p["nome"])}/',
                 exibir=proprio or p['nome'])
        pessoas.append(p)
    for nome in apelidos:
        print(f'Outros nomes: "{nome}" não está em Personagens')
    return pessoas, fios


def ler_resumos():
    """Resumo e retrato de cada personagem (### Nome, retrato: arquivo, nome: nome próprio, parágrafos)."""
    if not RESUMOS.exists():
        return {}
    resumos = {}
    for m in re.finditer(r'^### (.+)\n((?:(?!^#{1,3} ).*\n?)*)', RESUMOS.read_text(encoding='utf-8'), re.M):
        nome, corpo = m.group(1).strip(), m.group(2)
        ret = re.search(r'^retrato:\s*(\S+)', corpo, re.M)
        proprio = re.search(r'^nome:\s*(.+?)\s*$', corpo, re.M)
        arquivo = next(iter(sorted((AQUI / 'retratos').glob(ret.group(1) + '.*'))), None) if ret else None
        if ret and not arquivo:
            print(f'Personagens: não achei o retrato "{ret.group(1)}" de {nome}')
        corpo = re.sub(r'^(retrato|nome):.*$\n?', '', corpo, flags=re.M)
        # o resumo vai até o primeiro ####; depois vêm o Quadro, a Ficha e as seções da página
        blocos = re.split(r'^#### (.+)\n', corpo, flags=re.M)
        secoes, quadro, cartao = [], None, None
        for titulo, texto in zip(blocos[1::2], blocos[2::2]):
            titulo = titulo.strip()
            if titulo == 'Quadro':
                quadro = ler_quadro(texto)
            elif titulo == 'Ficha':
                cartao = ler_ficha(texto)
            else:
                secoes.append((titulo, texto.strip()))
        resumos[nome] = {'retrato': arquivo.name if arquivo else None,
                         'nome': proprio.group(1) if proprio else None,
                         'texto': blocos[0].strip(), 'quadro': quadro, 'ficha': cartao, 'secoes': secoes}
    return resumos


def ler_quadro(texto):
    """O quadro de informações (#### Quadro): grupos ##### Nome com linhas `Campo: valor`."""
    grupos = []
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha.startswith('##### '):
            grupos.append((linha[6:].strip(), []))
        elif ':' in linha:
            if not grupos:
                grupos.append(('', []))
            campo, valor = linha.split(':', 1)
            grupos[-1][1].append((campo.strip(), valor.strip()))
    return grupos


def ler_ficha(texto):
    """O cartão de ficha (#### Ficha): o que ele é, os números (`CA: 12 (couro)`...), os atributos e
    grupos ##### Nome com parágrafos **Termo.** texto."""
    partes = re.split(r'^##### (.+)\n', texto, flags=re.M)
    tipo, numeros, atributos = '', [], None
    for linha in partes[0].strip().splitlines():
        linha = linha.strip()
        m = re.match(r'([A-Za-zÀ-ÿ]+):\s*(.+)', linha)
        if m and m.group(1) == 'Atributos':
            atributos = [int(v) for v in m.group(2).split()]
        elif m:
            valor, nota = re.match(r'([^(]*?)\s*(?:\((.*)\))?$', m.group(2)).groups()
            numeros.append((m.group(1), valor, nota or ''))
        elif linha and not tipo:
            tipo = linha
    grupos = [(t.strip(), c.strip()) for t, c in zip(partes[1::2], partes[2::2])]
    return {'tipo': tipo, 'numeros': numeros, 'atributos': atributos, 'grupos': grupos}


def modificador(valor):
    """O modificador de um atributo (veja O Básico): 10–11 dá +0, e cada 2 pontos mudam 1."""
    m = (valor - 10) // 2
    return f'+{m}' if m >= 0 else f'−{-m}'


def html_quadro(r, p, retrato):
    """O quadro de informações embaixo do retrato, como nas wikis de D&D."""
    h = f'<aside class="fj-npc-quadro fj-teia-lado-{slug(p["lado"])}">\n{retrato}'
    h += f'<p class="fj-npc-quadro-nome">{escape(p["exibir"])}</p>\n'
    for grupo, linhas in r['quadro']:
        if grupo:
            h += f'<p class="fj-npc-quadro-grupo">{escape(grupo)}</p>\n'
        h += '<dl>\n'
        for campo, valor in linhas:
            valor = markdown.markdown(valor)[3:-4]   # sem o <p>
            h += f'<dt>{escape(campo)}</dt><dd>{valor}</dd>\n'
        h += '</dl>\n'
    return h + '</aside>\n'


def html_ficha(r, p):
    """O cartão de ficha: nome, o que ele é, números, atributos e os grupos de traços e ações."""
    f = r['ficha']
    h = '<div class="fj-npc-ficha">\n<div class="fj-npc-ficha-topo">'
    h += f'<p class="fj-npc-ficha-nome">{escape(p["exibir"])}</p>'
    if f['tipo']:
        h += f'<p class="fj-npc-ficha-tipo">{escape(f["tipo"])}</p>'
    h += '</div>\n<div class="fj-npc-ficha-numeros">\n'
    for campo, valor, nota in f['numeros']:
        h += (f'<div><span class="fj-npc-ficha-campo">{escape(campo)}</span>'
              f'<span class="fj-npc-ficha-valor">{escape(valor)}</span>'
              + (f'<span class="fj-npc-ficha-nota">{escape(nota)}</span>' if nota else '') + '</div>\n')
    h += '</div>\n'
    if f['atributos'] and len(f['atributos']) == 6:
        h += '<div class="fj-npc-ficha-atr">\n'
        for nome, valor in zip(('For', 'Des', 'Con', 'Int', 'Sab', 'Car'), f['atributos']):
            h += (f'<div><span class="fj-npc-ficha-campo">{nome}</span>'
                  f'<span class="fj-npc-ficha-valor">{valor}</span>'
                  f'<span class="fj-npc-ficha-nota">{modificador(valor)}</span></div>\n')
        h += '</div>\n'
    for grupo, texto in f['grupos']:
        h += f'<p class="fj-npc-ficha-grupo">{escape(grupo)}</p>\n{markdown.markdown(texto)}\n'
    h += ('<p class="fj-npc-ficha-baixar"><button type="button" class="md-button fj-npc-imprimir">Imprimir ficha</button> '
          'Sai em meia folha A4 (14,8 × 21 cm), para recortar e guardar atrás do escudo.</p>\n')
    return h + '</div>\n' + html_impressao(r, p)


def html_impressao(r, p):
    """A ficha de papel, como um bloco de estatísticas do Shadowdark: os números numa linha, os
    modificadores na outra, as habilidades uma por parágrafo, sem as sugestões, em meia folha A4 escondida
    na página. O botão Imprimir ficha (area-mestre.js) copia o cartão, põe o retrato e ajusta a letra."""
    f = r['ficha']
    sem_sugestao = lambda md: re.sub(r'\s*\*\([Ss]ugestão\.?\)\*', '', md)
    h = '<div class="fj-npc-impressao" hidden><div class="fj-imp-cartao">\n<div class="fj-imp-topo">'
    if r.get('retrato'):
        h += '<img class="fj-imp-retrato fj-sem-ampliar" alt="">'
    h += f'<div><p class="fj-imp-nome">{escape(p["exibir"])}</p>'
    if f['tipo']:
        h += f'<p class="fj-imp-tipo">{escape(f["tipo"])}</p>'
    h += '</div></div>\n<p class="fj-imp-linha">'
    h += ', '.join(f'<b>{escape(c)}</b> {escape(v)}' + (f' ({escape(n)})' if n else '') for c, v, n in f['numeros'])
    h += '</p>\n'
    if f['atributos'] and len(f['atributos']) == 6:
        h += '<p class="fj-imp-linha fj-imp-atr">' + ' '.join(
            f'<b>{n}</b> {modificador(v)}' for n, v in zip(('For', 'Des', 'Con', 'Int', 'Sab', 'Car'), f['atributos']))
        h += '</p>\n'
    for grupo, texto in f['grupos']:
        h += f'<p class="fj-imp-grupo">{escape(grupo)}</p>\n{markdown.markdown(sem_sugestao(texto))}\n'
    marcar = ['PV'] + (['Mana'] if any(c == 'Mana' for c, _, _ in f['numeros']) else []) + ['Condições']
    h += '<div class="fj-imp-marcar">' + ''.join(f'<span>{m}</span>' for m in marcar) + '</div>\n'
    return h + '</div></div>\n'


def relativo(de, para):
    """Link da página `de` para a página `para`; os caminhos contam a partir de area-mestre/."""
    alvo, _, ancora = para.partition('#')
    return absoluto_para(posixpath.normpath('/area-mestre/' + alvo), de, alvo == '' or alvo.endswith('/'), ancora)


def absoluto_para(absoluto, de, pasta=True, ancora=''):
    rel = posixpath.relpath(absoluto, '/area-mestre/' + de)
    if pasta:
        rel = '' if rel == '.' else rel + '/'
    return rel + (f'#{ancora}' if ancora else '')


def ligar_nomes(html, caminho, pessoas, proprio=None):
    """Cada nome de personagem no texto vira link para a página dele (fora de títulos e links)."""
    por_nome = {n: p for p in pessoas for n in p['nomes'] if p['slug'] != proprio}
    if not por_nome:
        return html
    padrao = re.compile(r'(?<!\w)(' + '|'.join(re.escape(n) for n in sorted(por_nome, key=len, reverse=True))
                        + r')(?!\w)')
    saida, fora = [], 0   # fora > 0: dentro de <a>, <h1>…<h6>, <script>, <style>, <svg>
    for pedaco in re.split(r'(<[^>]+>)', html):
        m = re.match(r'<(/?)(a|h[1-6]|script|style|svg)\b', pedaco, re.I)
        if m:
            fora += -1 if m.group(1) else 1
        elif not pedaco.startswith('<') and fora <= 0:
            pedaco = padrao.sub(lambda t: f'<a class="fj-npc" data-npc="{por_nome[t.group(1)]["slug"]}" '
                                          f'href="{relativo(caminho, por_nome[t.group(1)]["caminho"])}">'
                                          f'{t.group(1)}</a>', pedaco)
        saida.append(pedaco)
    return ''.join(saida)


def id_titulo(texto, usados):
    """O mesmo id que o area-mestre.js dá aos ## e ### (para o link cair na seção certa)."""
    base = unicodedata.normalize('NFD', texto)
    base = re.sub(r'[^a-z0-9]+', '-', re.sub(r'[̀-ͯ]', '', base).lower()).strip('-') or 'secao'
    novo, k = base, 2
    while novo in usados:
        novo, k = f'{base}-{k}', k + 1
    usados.add(novo)
    return novo


def trechos(html):
    """Parágrafos, itens de lista e linhas de tabela, cada um com a seção ##/### em que está."""
    sem_tags = lambda s: re.sub(r'<[^>]+>', '', s)
    titulos, usados = [], set()
    for m in re.finditer(r'<h([23])[^>]*>(.*?)</h\1>', html, re.S):
        titulos.append((m.start(), sem_tags(m.group(2)), id_titulo(sem_tags(m.group(2)), usados)))
    blocos = []
    for m in re.finditer(r'<p\b[^>]*>(.*?)</p>', html, re.S):
        blocos.append((m.start(), m.group(1)))
    for m in re.finditer(r'<li\b[^>]*>', html):
        resto = html[m.end():]
        fim = re.search(r'<li\b|</li>|<ul\b|<ol\b|<p\b', resto)
        texto = resto[:fim.start()] if fim else resto
        if texto.strip():
            blocos.append((m.start(), texto))
    for m in re.finditer(r'<tr>(.*?)</tr>', html, re.S):
        celulas = re.findall(r'<td[^>]*>(.*?)</td>', m.group(1), re.S)
        if celulas:
            blocos.append((m.start(), ' · '.join(c for c in celulas if c.strip())))
    saida = []
    for pos, texto in sorted(blocos):
        antes = [t for t in titulos if t[0] < pos]
        saida.append((texto.strip(), antes[-1][1:] if antes else (None, None)))
    return saida


def rebasear(html, de, para):
    """Ajusta os links relativos de um trecho que sai da página `de` para a página `para`."""
    def troca(m):
        href = m.group(1)
        if not href or re.match(r'(https?:|#|/|data:|mailto:)', href):
            return m.group(0)
        caminho, _, ancora = href.partition('#')
        absoluto = posixpath.normpath(posixpath.join('/area-mestre/' + de, caminho))
        return f'href="{absoluto_para(absoluto, para, caminho.endswith("/"), ancora)}"'
    return re.sub(r'href="([^"]*)"', troca, html)


def iniciais(nome):
    """Até duas letras para o placeholder: primeira e última palavra com maiúscula, sem o artigo."""
    for a in ARTIGOS:
        if nome.startswith(a):
            nome = nome[len(a):]
            break
    caps = [w for w in re.findall(r"[^\W\d_][\w'’]*", nome) if w[0].isupper()]
    if not caps:
        return nome[:1].upper()
    return (caps[0][0] + caps[-1][0]) if len(caps) > 1 else caps[0][0]


def silhueta(nome, lado):
    """Placeholder de quem ainda não tem retrato: silhueta na cor do lado, com as iniciais."""
    return (f'<svg class="fj-npc-vazio fj-teia-lado-{slug(lado)}" viewBox="0 0 120 120" role="img" '
            f'aria-label="{escape(nome)}, ainda sem retrato">'
            '<rect class="fj-npc-vazio-fundo" width="120" height="120"/>'
            '<circle class="fj-npc-vazio-sombra" cx="60" cy="46" r="22"/>'
            '<path class="fj-npc-vazio-sombra" d="M16 120c2-34 19-50 44-50s42 16 44 50Z"/>'
            f'<text x="60" y="108" text-anchor="middle">{escape(iniciais(nome))}</text></svg>')


def miniatura(arquivo, px=360):
    """Retrato encolhido, como data URI WebP (para a galeria de personagens)."""
    im = Image.open(AQUI / 'retratos' / arquivo).convert('RGB')
    im.thumbnail((px, px))
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=78, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def ordem_galeria(pessoas):
    """Por lado (na ordem da Teia) e, dentro do lado, pelo nome sem o artigo."""
    lados = LADOS_ORDEM + sorted({p['lado'] for p in pessoas} - set(LADOS_ORDEM))

    def sem_artigo(p):
        n = p.get('exibir', p['nome'])
        return slug(n.split(' ', 1)[1] if n.startswith(ARTIGOS) else n)
    return sorted(pessoas, key=lambda p: (lados.index(p['lado']), sem_artigo(p)))


def paginas_de_personagens(paginas_html, pessoas, fios, resumos):
    """Uma página por personagem (nota, laços e todos os trechos que citam o nome) e o índice
    com a galeria (os dados vão junto, e as páginas de cada um os leem para trocar e passar)."""
    achados = {p['slug']: [] for p in pessoas}
    for parte, titulo, caminho, html in paginas_html:
        for texto, (secao, ancora) in trechos(html):
            for s in set(re.findall(r'data-npc="([^"]+)"', texto)):
                achados[s].append((parte, titulo, caminho, texto, secao, ancora))
    partes, galeria = [], {}
    for p in pessoas:
        eu = p['caminho']
        r = resumos.pop(p['nome'], {})
        if r.get('retrato'):
            retrato = (f'<img class="fj-retrato-mestre fj-npc-retrato" src="retratos/{r["retrato"]}" '
                       f'alt="Retrato de {escape(p["exibir"])}">\n')
        else:
            retrato = f'<div class="fj-npc-retrato fj-npc-retrato-vazio">{silhueta(p["exibir"], p["lado"])}</div>\n'
        h = html_quadro(r, p, retrato) if r.get('quadro') else retrato
        fig = (f'<img src="{miniatura(r["retrato"])}" alt="Retrato de {escape(p["exibir"])}" decoding="async">'
               if r.get('retrato') else silhueta(p['exibir'], p['lado']))
        resumo = ligar_nomes(markdown.markdown(r['texto']), 'quem/', pessoas, proprio=p['slug']) if r.get('texto') else ''
        galeria[p['slug']] = {'slug': p['slug'], 'nome': p['exibir'], 'chave': p['nome'], 'lado': p['lado'], 'ls': slug(p['lado']),
                              'nota': p['nota'], 'fig': fig, 'foto': bool(r.get('retrato')), 'resumo': resumo,
                              'trechos': len(achados[p['slug']]),
                              'lacos': sum(1 for f in fios if p['nome'] in f[:2])}
        h += f'<p class="fj-npc-lado"><span class="fj-npc-chip fj-teia-lado-{slug(p["lado"])}">{escape(p["lado"])}</span></p>\n'
        h += f'<p class="fj-npc-nota"><em>{escape(p["nota"])}</em></p>\n'
        if r.get('texto'):
            h += markdown.markdown(r['texto']) + '\n'
        for titulo, texto in r.get('secoes', []):
            h += f'<h2>{escape(titulo)}</h2>\n{markdown.markdown(texto)}\n'
        if r.get('ficha'):
            h += '<h2>Ficha</h2>\n' + html_ficha(r, p)
        meus = [f for f in fios if p['nome'] in f[:2]]
        if meus:
            h += '<h2>Laços</h2>\n<ul>\n'
            for de, para, tipo, texto in meus:
                outro = para if de == p['nome'] else de
                h += f'<li><strong>{escape(outro)}</strong> <em>({escape(tipo)})</em>: {escape(texto)}</li>\n'
            h += '</ul>\n'
        h = ligar_nomes(h, eu, pessoas, proprio=p['slug'])
        if achados[p['slug']]:
            h += '<h2>Onde aparece</h2>\n'
            atual = None
            for parte, titulo, caminho, texto, secao, ancora in achados[p['slug']]:
                if parte != atual:
                    h += f'<h3>{escape(titulo)}</h3>\n'
                    atual = parte
                texto = re.sub(rf'<a class="fj-npc" data-npc="{p["slug"]}" href="[^"]*">(.*?)</a>',
                               r'<strong>\1</strong>', texto)
                destino = relativo(eu, caminho + (f'#{ancora}' if ancora else ''))
                onde = escape(secao) if secao else escape(titulo)
                h += (f'<div class="fj-npc-trecho"><p>{rebasear(texto, caminho, eu)}</p>'
                      f'<p class="fj-npc-onde"><a href="{destino}">{onde} →</a></p></div>\n')
        partes.append({'parte': f'quem-{p["slug"]}', 'titulo': p['exibir'], 'html': h, 'pagina': f'quem/{p["slug"]}',
                       'base': AQUI})
    for nome in resumos:
        print(f'Personagens: "{nome}" (personagens-mestre.md) não está na Teia')
    # o índice: a galeria (montada no navegador a partir dos dados) e a lista, dobrada
    dados = [galeria[p['slug']] for p in ordem_galeria(pessoas)]
    sem = sum(1 for d in dados if not d['foto'])
    h = ('<p>Todo personagem da Teia tem uma página com o que o mundo e as notas dizem dele. '
         'Em qualquer página da Área do Mestre, o nome dele vira link para ela. '
         f'Toque num cartão para ver o resumo. {sem} ainda estão sem retrato.</p>\n'
         '<div class="fj-npc-galeria"></div>\n'
         '<script type="application/json" class="fj-npc-dados">'
         + json.dumps(dados, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'
         '<details class="fj-tabela-classes"><summary>Ver como lista</summary>\n')
    for lado in LADOS_ORDEM + sorted({p['lado'] for p in pessoas} - set(LADOS_ORDEM)):
        do_lado = [p for p in ordem_galeria(pessoas) if p['lado'] == lado]
        if not do_lado:
            continue
        h += f'<p><strong>{escape(lado)}</strong></p>\n<ul class="fj-npc-lista">\n'
        for p in do_lado:
            n = len(achados[p['slug']])
            h += (f'<li><a href="{relativo("quem/", p["caminho"])}">{escape(p["exibir"])}</a>: {escape(p["nota"])} '
                  f'<span class="fj-npc-conta">({n} {"trecho" if n == 1 else "trechos"})</span></li>\n')
        h += '</ul>\n'
    h += '</details>\n'
    partes.append({'parte': 'personagens', 'titulo': 'Personagens', 'html': h, 'pagina': 'quem/index'})
    return partes


def gravar(destino, dados):
    """Grava em base64, mas só se o conteúdo mudou: assim o git não guarda cópias iguais."""
    if destino.exists():
        try:
            if base64.b64decode(json.loads(destino.read_text(encoding='utf-8'))['dados']) == dados:
                return False
        except Exception:
            pass
    destino.write_text(json.dumps({'v': 0, 'dados': base64.b64encode(dados).decode('ascii')}), encoding='utf-8')
    return True


def pagina(parte, titulo, pdf=None):
    if parte == 'index':
        return ('# Área do Mestre\n\nSó para o Mestre de Aethelgard. Jogador, volte para a '
                '[wiki de Aethelgard](../campanhas/aethelgard/index.md), em Campanhas.\n\n'
                '<div id="fj-area-mestre" data-parte="index"></div>\n')
    extra = f' data-pdf="{pdf}"' if pdf else ''
    return f'# {titulo}\n\n<div id="fj-area-mestre" data-parte="{parte}"{extra}></div>\n'


def quem_aparece(html, caminho, galeria, minis):
    """Os cartões (os mesmos da galeria de Personagens) de quem a página cita, numa fileira que corre
    para o lado, no meio da página: logo depois do **Numa frase.** ou, sem ele, antes do primeiro título."""
    vistos = list(dict.fromkeys(re.findall(r'data-npc="([^"]+)"', html)))
    if not vistos:
        return html
    h = ('<div class="fj-wiki-quem"><p class="fj-wiki-quem-titulo">Quem aparece aqui '
         f'<span>({len(vistos)})</span></p>\n<div class="fj-wiki-quem-fila">\n')
    for s in vistos:
        d = galeria[s]
        h += (f'<a class="fj-classe fj-npc-cartao fj-teia-lado-{d["ls"]}" href="{relativo(caminho, f"quem/{s}/")}">'
              f'<span class="fj-npc-cartao-lado">{escape(d["lado"])}</span>'
              f'<span class="fj-classe-arte" aria-hidden="true">{minis[s]}</span>'
              f'<span class="fj-classe-nome">{escape(d["nome"])}</span>'
              f'<span class="fj-classe-info">{escape(d["nota"])}</span></a>\n')
    h += '</div></div>\n'
    frase = re.search(r'<p><strong>Numa frase\.</strong>.*?</p>\n?', html, re.S)
    if frase:   # logo depois do que o lugar é
        return html[:frase.end()] + h + html[frase.end():]
    m = re.search(r'<h[23][ >]', html)
    return html[:m.start()] + h + html[m.start():] if m else html + h


def escrever_menu(arvore, material):
    """Reescreve a seção Área do Mestre do nav do mkdocs.yml (a última do nav) a partir da árvore."""
    def q(t):
        return '"' + t.replace('"', '\\"') + '"'
    linhas = ['  - Área do Mestre:', '    - area-mestre/index.md']

    def no(n, nivel):
        ind = '  ' * nivel + '- '
        menu = n.get('menu', n['titulo'])
        if n.get('especial') == 'mesa':
            linhas.append(ind + q(menu) + ':')
            linhas.append('  ' * (nivel + 1) + f'- area-mestre/{n["pagina"]}.md')
            grupos = list(dict.fromkeys(m['grupo'] for m in material))
            for g in grupos:
                itens = [m for m in material if m['grupo'] == g]
                base = nivel + 1
                if g != grupos[0]:
                    linhas.append('  ' * base + '- ' + q(g) + ':')
                    base += 1
                for m in itens:
                    linhas.append('  ' * base + f'- {q(m["titulo"])}: area-mestre/{m["pagina"]}.md')
            return
        if not n['filhos']:
            linhas.append(ind + f'{q(menu)}: area-mestre/{n["pagina"]}.md')
            return
        linhas.append(ind + q(menu) + ':')
        linhas.append('  ' * (nivel + 1) + f'- area-mestre/{n["pagina"]}.md')
        for f in n['filhos']:
            no(f, nivel + 1)
    for n in arvore:
        no(n, 2)
    texto = MKDOCS.read_text(encoding='utf-8')
    i = texto.index('\n  - Área do Mestre:\n')
    novo = texto[:i + 1] + '\n'.join(linhas) + '\n'
    if novo != texto:
        MKDOCS.write_text(novo, encoding='utf-8')
        print('Menu da Área do Mestre reescrito no mkdocs.yml')


def main():
    partes, arvore, material = montar()
    pessoas, fios = ler_personagens()
    por_nome = {p['nome']: p for p in pessoas}
    DADOS.mkdir(parents=True, exist_ok=True)
    for p in partes:
        html = markdown.markdown(p['md'], extensions=['tables', 'attr_list', 'md_in_html'])
        teia = p.get('teia')
        if teia:
            for ponto in teia['pontos']:   # a Teia leva o link da página de cada um
                ponto.append(relativo(p['caminho'], por_nome[ponto[0]]['caminho']) if ponto[0] in por_nome else '')
            dados = escape(json.dumps(teia, ensure_ascii=False), quote=True)
            html = html.replace('<p>FJ-TEIA</p>', f'<div class="fj-teia" data-teia="{dados}"></div>')
        if p.get('relogio'):
            dados = escape(json.dumps(p['relogio'], ensure_ascii=False), quote=True)
            html = html.replace('<p>FJ-RELOGIO</p>', f'<div class="fj-relogio" data-relogio="{dados}"></div>')
        if p.get('cartoes'):
            html = html.replace('<p>FJ-CARTOES</p>', p['cartoes'])
        html = html.replace('<h2></h2>\n', '')
        p['html'] = ligar_nomes(html, p['caminho'], pessoas)
    # páginas dos personagens: os trechos vêm do mundo, depois do Início, depois do material de mesa
    ordem = ([p for p in partes if p['parte'] != 'index' and not p.get('material')]
             + [p for p in partes if p['parte'] == 'index'] + [p for p in partes if p.get('material')])
    npcs = paginas_de_personagens([(p['parte'], p['titulo'], p['caminho'], p['html']) for p in ordem],
                                  pessoas, fios, ler_resumos())
    # "Quem Aparece Aqui" nas páginas do mundo que pedem
    indice = next(n for n in npcs if n['parte'] == 'personagens')
    galeria = {d['slug']: d for d in json.loads(re.search(
        r'<script type="application/json" class="fj-npc-dados">(.*?)</script>', indice['html'], re.S)
        .group(1).replace('<\\/', '</'))}
    resumos = ler_resumos()
    minis = {}
    for p_ in pessoas:
        r = resumos.get(p_['nome'], {})
        minis[p_['slug']] = (f'<img class="fj-sem-ampliar" src="{miniatura(r["retrato"], 240)}" alt="" decoding="async">'
                             if r.get('retrato')
                             else silhueta(p_['exibir'], p_['lado']))
    for p in partes:
        if p.get('quem'):
            p['html'] = quem_aparece(p['html'], p['caminho'], galeria, minis)
    feitas, paginas_feitas, mudadas = set(), set(), 0
    for p in partes + npcs:
        parte = p['parte']
        html = embutir_imagens(p['html'], p['base']) if p.get('base') else p['html']
        mudadas += gravar(DADOS / f'{parte}.json', html.encode('utf-8'))
        feitas.add(parte)
        pdf = None
        if p.get('pdf'):
            pdf = f'{parte}.pdf'
            mudadas += gravar(DADOS / f'{pdf}.json', p['pdf'].read_bytes())
            feitas.add(pdf)
        destino = PAGINAS / f'{p["pagina"]}.md'
        destino.parent.mkdir(parents=True, exist_ok=True)
        conteudo = pagina(parte, p['titulo'], pdf)
        if not destino.exists() or destino.read_text(encoding='utf-8') != conteudo:
            destino.write_text(conteudo, encoding='utf-8')
        paginas_feitas.add(destino)
    # apaga páginas e dados que saíram do mundo, da Teia, da árvore ou da lista MATERIAL
    for velho in PAGINAS.rglob('*.md'):
        if velho not in paginas_feitas:
            velho.unlink()
    for pasta in sorted((d for d in PAGINAS.rglob('*') if d.is_dir()), key=lambda d: -len(d.parts)):
        if not any(pasta.iterdir()):
            pasta.rmdir()
    for velho in DADOS.glob('*.json'):
        if velho.stem not in feitas:
            velho.unlink()
    total = sum(f.stat().st_size for f in DADOS.glob('*.json')) // 1024
    print(f'{len(partes)} páginas, {len(npcs) - 1} personagens, {total} KB, {mudadas} arquivos mudaram')
    escrever_menu(arvore, material)


if __name__ == '__main__':
    main()
