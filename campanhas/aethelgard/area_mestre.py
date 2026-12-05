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
PAGINAS = RAIZ / 'docs' / 'area-mestre'
DADOS = RAIZ / 'docs' / 'assets' / 'data' / 'mestre'
MKDOCS = RAIZ / 'mkdocs.yml'
ITERACOES = 250_000

# Seções sem número que ganham página própria, e o que entra no começo delas.
EXTRAS = {
    'A Teia Desenhada': [],
    'O Relógio do Fim': [],
    'A Treva: o Mapa': ['Toque no mapa para ampliar.', '',
                        '![Mapa da Treva: cavernas sob a região, com o Mar Sem Sol no centro, '
                        'a Cidade-Teia dos drows e a Garganta ao sul, e o lago da superfície '
                        'em tracejado azul](mapa-treva.png)', ''],
}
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
    PAGINAS.mkdir(parents=True, exist_ok=True)
    DADOS.mkdir(parents=True, exist_ok=True)
    feitas, mudadas = set(), 0
    for p in partes:
        parte = p['parte']
        md, teia = separar_teia(p['md'])
        html = markdown.markdown(md, extensions=['tables', 'attr_list', 'md_in_html'])
        html = embutir_imagens(html, p['base'])
        if teia:
            dados = escape(json.dumps(teia, ensure_ascii=False), quote=True)
            html = html.replace('<p>FJ-TEIA</p>', f'<div class="fj-teia" data-teia="{dados}"></div>')
        if p.get('relogio'):
            dados = escape(json.dumps(p['relogio'], ensure_ascii=False), quote=True)
            html = html.replace('<p>FJ-RELOGIO</p>', f'<div class="fj-relogio" data-relogio="{dados}"></div>')
        mudadas += gravar_cifrado(DADOS / f'{parte}.json', html.encode('utf-8'), senha)
        feitas.add(parte)
        pdf = None
        if p.get('pdf'):
            pdf = f'{parte}.pdf'
            mudadas += gravar_cifrado(DADOS / f'{pdf}.json', p['pdf'].read_bytes(), senha)
            feitas.add(pdf)
        (PAGINAS / f'{parte}.md').write_text(pagina(parte, p['titulo'], pdf), encoding='utf-8')
    # apaga páginas e dados que saíram do mundo ou da lista MATERIAL
    for velho in list(PAGINAS.glob('*.md')) + list(DADOS.glob('*.json')):
        if velho.stem not in feitas:
            velho.unlink()
    total = sum(f.stat().st_size for f in DADOS.glob('*.json')) // 1024
    print(f'{len(partes)} páginas, {total} KB cifrados, {mudadas} arquivos mudaram')
    nav = MKDOCS.read_text(encoding='utf-8')
    faltam = [f'    - "{p["titulo"]}": area-mestre/{p["parte"]}.md' for p in partes
              if p['parte'] != 'index' and f'area-mestre/{p["parte"]}.md' not in nav]
    if faltam:
        print('Faltam no nav do mkdocs.yml, na seção Área do Mestre:\n' + '\n'.join(faltam))


if __name__ == '__main__':
    main()
