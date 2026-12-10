"""Área do Mestre do site: cifra o mundo de Aethelgard com uma senha.

O conteúdo é o próprio `mundo-mestre.md` (ignorado pelo git, como toda nota
`*-mestre.md`). O script divide o arquivo em páginas:

- Início (`docs/area-mestre/index.md`): a introdução, Os Lugares (com links),
  A Teia, a Mistura de Ideias e Como Preencher;
- uma página para cada lugar numerado (`## N. Nome`);
- uma página para "A Teia Desenhada": as tabelas Personagens e Fios viram um
  desenho interativo (o navegador desenha; veja `separar_teia`);
- uma página para "O Relógio do Fim" (todos os passos de Agora juntos);
- uma página para "A Treva: o Mapa", com o mapa da Treva (`mapa-treva.png`);
- "O Mundo: o Mapa" (Aethelgard inteira) e "Os Continentes" (um mapa por continente), feitos por `mundo.py` (`mundo/*.webp`);
- uma página para cada material de mesa da lista MATERIAL (notas da campanha,
  viagem, vila, ganchos, bestiário, Cidadela Escarlate), com o PDF de impressão
  para baixar, quando houver. Os nomes dos jogadores
  (`fichas/personalizadas/jogadores.json`) viram os nomes dos personagens.

Cada parte vira HTML, as imagens são embutidas, e tudo é cifrado com AES-GCM
numa chave tirada da senha (PBKDF2). O site só recebe os arquivos cifrados,
em `docs/assets/data/mestre/<parte>.json`, e páginas quase vazias em
`docs/area-mestre/`, que pedem a senha e decifram no navegador
(`docs/assets/js/area-mestre.js`). A senha certa fica guardada no navegador e
abre todas as páginas.

Rode de novo sempre que mudar o mundo ou o mapa. Lugar novo pede também uma
linha no `nav` do `mkdocs.yml`; o script avisa. A senha não fica guardada em
lugar nenhum. Maiúsculas e espaços não contam: "Porta Velha 7" e
"portavelha7" são a mesma senha.

Uso:
    python campanhas/aethelgard/area_mestre.py SENHA
"""
import base64
from html import escape
import io
import json
import os
import posixpath
import re
import sys
import unicodedata
from pathlib import Path

import markdown
from PIL import Image
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
MUNDO = AQUI / 'mundo-mestre.md'
RESUMOS = AQUI / 'personagens-mestre.md'   # resumo e retrato de cada personagem da Teia
PAGINAS = RAIZ / 'docs' / 'area-mestre'
DADOS = RAIZ / 'docs' / 'assets' / 'data' / 'mestre'
MKDOCS = RAIZ / 'mkdocs.yml'
ITERACOES = 250_000

# Seções sem número que ganham página própria, e o que entra no começo delas.
EXTRAS = {
    'A Teia Desenhada': [],
    'O Relógio do Fim': [],
    'Como a Região Funciona': [],
    'A Treva: o Mapa': ['Toque no mapa para ampliar.', '',
                        '![Mapa da Treva: cavernas sob a região, com o Mar Sem Sol no centro, '
                        'a Cidade-Teia dos drows e a Garganta ao sul, e o lago da superfície '
                        'em tracejado azul](mapa-treva.png)', ''],
    'O Mundo: o Mapa': [],   # preenchidas por mapas_do_mundo()
    'Os Continentes': [],
}


def mapas_do_mundo():
    """O começo das páginas do mundo (mundo.py): Aethelgard inteira, e um mapa por continente."""
    from mundo import CONTINENTES, DRAYONE, MUNDO_NOME
    EXTRAS['O Mundo: o Mapa'] = [
        'Toque no mapa para ampliar. Os mapas de cada continente, maiores, ficam em Os Continentes.', '',
        f'![{MUNDO_NOME}: os três continentes na mesma grade, com {DRAYONE[2].title()} marcada de vermelho]'
        '(mundo/mundo.webp){ .fj-mapa-continente }', '']
    linhas = ['Toque num mapa para ampliar.', '']
    for arquivo, ((nome, epiteto), _) in CONTINENTES.items():
        titulo = f'{nome}, {epiteto}' if epiteto else nome
        linhas += [f'## {titulo}', '', f'![Mapa de {nome}](mundo/{arquivo}.webp){{ .fj-mapa-continente }}', '']
    EXTRAS['Os Continentes'] = linhas + ['## Sobre os Mapas', '']


mapas_do_mundo()
# Ordem das seções na página Início (as outras vêm depois, na ordem do arquivo).
ORDEM_INICIO = ['Os Lugares', 'A Teia', 'Mistura de Ideias']

# Calendário de Aethelgard e o mês da marca 1 do Relógio do Fim (sugestão: November de 248)
MESES = ['Janvar', 'Fevrar', 'Marcion', 'Abrel', 'Maiel', 'Junar', 'Julvar', 'Agoston', 'Setember',
         'Otubrin', 'November', 'Dezember']
INICIO_RELOGIO = {'mes': 10, 'ano': 248}

CAMPANHAS = AQUI.parent
JOGADORES = RAIZ / 'fichas' / 'personalizadas' / 'jogadores.json'
# Material de mesa: (grupo, título da página, nota em campanhas/, PDF em campanhas/ ou None).
# A página ganha o slug do título; o PDF vai cifrado junto, para baixar.
MATERIAL = [
    ('Campanha', 'Notas da Campanha', 'aethelgard-mestre.md', None),
    ('Campanha', 'Sessão 1: O Sino da Capela', 'o-sino-da-capela-mestre.md', 'o-sino-da-capela-v4-mestre.pdf'),
    ('Campanha', 'De Java a Torre Vermelha', 'aethelgard/viagem-torre-vermelha-mestre.md',
     'aethelgard/pdf/viagem-torre-vermelha.pdf'),
    ('Campanha', 'A Mãe dos Morros', 'aethelgard/mae-dos-morros-mestre.md', 'aethelgard/pdf/mae-dos-morros.pdf'),
    ('Campanha', 'A Mina da Treva', 'aethelgard/mina-da-treva-mestre.md', 'aethelgard/pdf/mina-da-treva.pdf'),
    ('Campanha', 'Torre Vermelha: a Vila', 'aethelgard/torre-vermelha-mestre.md', 'aethelgard/pdf/torre-vermelha.pdf'),
    ('Campanha', 'Quem É Quem em Torre Vermelha', 'aethelgard/torre-vermelha-npcs.md',
     'aethelgard/pdf/torre-vermelha-npcs.pdf'),
    ('Campanha', 'Bestiário', 'bestiario-mestre.md', None),
    ('Cidadela Escarlate', 'A Cidadela Escarlate', 'cidadela-escarlate-mestre.md', None),
    ('Cidadela Escarlate', 'Miniaturas da Cidadela', 'cidadela-escarlate-miniaturas-mestre.md', None),
]


def normalizar(senha):
    return re.sub(r'\s+', '', senha).lower()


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


def montar():
    """Devolve as partes: [(parte, título da página, markdown)], com o Início primeiro."""
    intro, secoes = dividir()
    lugares = {}   # número da tabela -> (título, parte)
    paginas, inicio, agora = [], [], []
    for titulo, corpo in secoes:
        m = re.match(r'(\d+)\.\s+(.*)', titulo)
        if m:
            nome = m.group(2)
            lugares[m.group(1)] = (nome, slug(nome))
            paginas.append((slug(nome), nome, '\n'.join(corpo)))
            passos = passos_agora(corpo)
            if passos:
                agora.append({'nome': nome, 'parte': slug(nome), 'passos': passos})
        elif titulo in EXTRAS:
            paginas.append((slug(titulo), titulo, '\n'.join(EXTRAS[titulo] + corpo)))
        else:
            inicio.append((titulo, corpo))
    titulos = {nome: parte for nome, parte in lugares.values()}

    def ligar(texto, base):
        # "(veja A Grande Fenda)" vira link para a página do lugar
        def troca(m):
            alvo = titulos.get(m.group(1))
            return f'(veja [{m.group(1)}]({base}{alvo}/))' if alvo else m.group(0)
        return re.sub(r'\(veja ([^)]+)\)', troca, texto)

    def linha_lugar(linha):
        m = re.match(r'\| (\d+) \| ([^|]+?) \|(.*)', linha)
        if m and m.group(1) in lugares:
            return f'| {m.group(1)} | [{m.group(2)}]({lugares[m.group(1)][1]}/) |{m.group(3)}'
        return linha

    inicio.sort(key=lambda s: ORDEM_INICIO.index(s[0]) if s[0] in ORDEM_INICIO else len(ORDEM_INICIO))
    md_inicio = '\n'.join(intro)
    # Material de Mesa logo depois da introdução: o que se usa na sessão
    md_inicio += '\n\n## Material de Mesa\n'
    grupo = None
    for g, titulo, _, pdf in MATERIAL:
        if g != grupo:
            md_inicio += f'\n**{g}.**\n\n'
            grupo = g
        md_inicio += f'- [{titulo}]({slug(titulo)}/)' + (' (com PDF)' if pdf else '') + '\n'
    for titulo, corpo in inicio:
        md_inicio += f'\n\n## {titulo}\n' + '\n'.join(linha_lugar(l) for l in corpo)
    partes = [{'parte': 'index', 'titulo': 'Área do Mestre', 'md': ligar(md_inicio, ''), 'base': AQUI}]
    partes += [{'parte': p, 'titulo': t, 'md': ligar(md, '../'), 'base': AQUI} for p, t, md in paginas]
    for p in partes:
        if p['titulo'] == 'O Relógio do Fim':
            p['md'], p['relogio'] = separar_relogio(p['md'], agora)
    for _, titulo, arquivo, pdf in MATERIAL:
        md, base = ler_material(arquivo)
        partes.append({'parte': slug(titulo), 'titulo': titulo, 'md': md, 'base': base,
                       'pdf': CAMPANHAS / pdf if pdf else None})
    return partes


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
        resumos[nome] = {'retrato': arquivo.name if arquivo else None,
                         'nome': proprio.group(1) if proprio else None,
                         'texto': re.sub(r'^(retrato|nome):.*$\n?', '', corpo, flags=re.M).strip()}
    return resumos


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
        h = ''
        if r.get('retrato'):
            h += (f'<img class="fj-retrato-mestre fj-npc-retrato" src="retratos/{r["retrato"]}" '
                  f'alt="Retrato de {escape(p["exibir"])}">\n')
        else:
            h += f'<div class="fj-npc-retrato fj-npc-retrato-vazio">{silhueta(p["exibir"], p["lado"])}</div>\n'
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


def chave(senha, sal, iteracoes=ITERACOES):
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=iteracoes)
    return kdf.derive(normalizar(senha).encode('utf-8'))


def cifrar(dados, senha):
    sal, iv = os.urandom(16), os.urandom(12)
    b64 = lambda b: base64.b64encode(b).decode('ascii')
    return {'v': 1, 'iter': ITERACOES, 'sal': b64(sal), 'iv': b64(iv),
            'dados': b64(AESGCM(chave(senha, sal)).encrypt(iv, dados, None))}


def gravar_cifrado(destino, dados, senha):
    """Cifra e grava, mas só se o conteúdo mudou: assim o git não guarda cópias iguais."""
    if destino.exists():
        try:
            p = json.loads(destino.read_text(encoding='utf-8'))
            b = base64.b64decode
            velho = AESGCM(chave(senha, b(p['sal']), p['iter'])).decrypt(b(p['iv']), b(p['dados']), None)
            if velho == dados:
                return False
        except Exception:
            pass
    destino.write_text(json.dumps(cifrar(dados, senha)), encoding='utf-8')
    return True


def pagina(parte, titulo, pdf=None):
    if parte == 'index':
        return ('# Área do Mestre\n\nSó para o Mestre de Aethelgard. Jogador, volte para o '
                '[Guia da Campanha](../campanhas/aethelgard.md).\n\n'
                '<div id="fj-area-mestre" data-parte="index"></div>\n')
    extra = f' data-pdf="{pdf}"' if pdf else ''
    return f'# {titulo}\n\n<div id="fj-area-mestre" data-parte="{parte}"{extra}></div>\n'


def main():
    senha = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('FORJA_SENHA_MESTRE')
    if not senha:
        sys.exit('Passe a senha: python campanhas/aethelgard/area_mestre.py SENHA')
    partes = montar()
    pessoas, fios = ler_personagens()
    por_nome = {p['nome']: p for p in pessoas}
    (PAGINAS / 'quem').mkdir(parents=True, exist_ok=True)
    DADOS.mkdir(parents=True, exist_ok=True)
    for p in partes:
        md, teia = separar_teia(p['md'])
        html = markdown.markdown(md, extensions=['tables', 'attr_list', 'md_in_html'])
        if teia:
            for ponto in teia['pontos']:   # a Teia leva o caminho da página de cada um
                ponto.append(por_nome[ponto[0]]['caminho'] if ponto[0] in por_nome else '')
            dados = escape(json.dumps(teia, ensure_ascii=False), quote=True)
            html = html.replace('<p>FJ-TEIA</p>', f'<div class="fj-teia" data-teia="{dados}"></div>')
        if p.get('relogio'):
            dados = escape(json.dumps(p['relogio'], ensure_ascii=False), quote=True)
            html = html.replace('<p>FJ-RELOGIO</p>', f'<div class="fj-relogio" data-relogio="{dados}"></div>')
        p['caminho'] = '' if p['parte'] == 'index' else f'{p["parte"]}/'
        p['html'] = ligar_nomes(html, p['caminho'], pessoas)
        p['pagina'] = p['parte']
    # páginas dos personagens: os trechos vêm do mundo, depois do Início, depois do material de mesa
    material = {slug(t) for _, t, _, _ in MATERIAL}
    ordem = ([p for p in partes if p['parte'] != 'index' and p['parte'] not in material]
             + [p for p in partes if p['parte'] == 'index'] + [p for p in partes if p['parte'] in material])
    npcs = paginas_de_personagens([(p['parte'], p['titulo'], p['caminho'], p['html']) for p in ordem],
                                  pessoas, fios, ler_resumos())
    feitas, paginas_feitas, mudadas = set(), set(), 0
    for p in partes + npcs:
        parte = p['parte']
        html = embutir_imagens(p['html'], p['base']) if p.get('base') else p['html']
        mudadas += gravar_cifrado(DADOS / f'{parte}.json', html.encode('utf-8'), senha)
        feitas.add(parte)
        pdf = None
        if p.get('pdf'):
            pdf = f'{parte}.pdf'
            mudadas += gravar_cifrado(DADOS / f'{pdf}.json', p['pdf'].read_bytes(), senha)
            feitas.add(pdf)
        destino = PAGINAS / f'{p["pagina"]}.md'
        destino.write_text(pagina(parte, p['titulo'], pdf), encoding='utf-8')
        paginas_feitas.add(destino)
    # apaga páginas e dados que saíram do mundo, da Teia ou da lista MATERIAL
    for velho in list(PAGINAS.glob('*.md')) + list(PAGINAS.glob('quem/*.md')):
        if velho not in paginas_feitas:
            velho.unlink()
    for velho in DADOS.glob('*.json'):
        if velho.stem not in feitas:
            velho.unlink()
    total = sum(f.stat().st_size for f in DADOS.glob('*.json')) // 1024
    print(f'{len(partes)} páginas, {len(npcs) - 1} personagens, {total} KB cifrados, {mudadas} arquivos mudaram')
    nav = MKDOCS.read_text(encoding='utf-8')
    faltam = [f'    - "{p["titulo"]}": area-mestre/{p["pagina"]}.md' for p in partes + npcs[-1:]
              if p['parte'] != 'index' and f'area-mestre/{p["pagina"]}.md' not in nav]
    if faltam:
        print('Faltam no nav do mkdocs.yml, na seção Área do Mestre:\n' + '\n'.join(faltam))


if __name__ == '__main__':
    main()
