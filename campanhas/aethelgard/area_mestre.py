"""Área do Mestre do site: cifra o mundo de Aethelgard com uma senha.

O conteúdo é o próprio `mundo-mestre.md` (ignorado pelo git, como toda nota
`*-mestre.md`). O script divide o arquivo em páginas:

- Início (`docs/area-mestre/index.md`): a introdução, Os Lugares (com links),
  A Teia, a Mistura de Ideias e Como Preencher;
- uma página para cada lugar numerado (`## N. Nome`);
- uma página para "A Teia Desenhada": as tabelas Personagens e Fios viram um
  desenho interativo (o navegador desenha; veja `separar_teia`);
- uma página para "O Relógio do Fim" (todos os passos de Agora juntos);
- uma página para "A Treva: o Mapa", com o mapa da Treva (`mapa-treva.png`).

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


def normalizar(senha):
    return re.sub(r'\s+', '', senha).lower()


def slug(texto):
    t = unicodedata.normalize('NFD', texto).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def embutir_imagens(html):
    """Troca cada <img src="arquivo"> local por uma imagem WebP embutida."""
    def troca(m):
        im = Image.open((AQUI / m.group(2)).resolve()).convert('RGB')
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=82, method=6)
        dado = base64.b64encode(buf.getvalue()).decode('ascii')
        return f'{m.group(1)}data:image/webp;base64,{dado}{m.group(3)}'
    return re.sub(r'(<img[^>]*?src=")(?!data:|https?:)([^"]+)(")', troca, html)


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
    paginas, inicio = [], []
    for titulo, corpo in secoes:
        m = re.match(r'(\d+)\.\s+(.*)', titulo)
        if m:
            nome = m.group(2)
            lugares[m.group(1)] = (nome, slug(nome))
            paginas.append((slug(nome), nome, '\n'.join(corpo)))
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
    for titulo, corpo in inicio:
        md_inicio += f'\n\n## {titulo}\n' + '\n'.join(linha_lugar(l) for l in corpo)
    partes = [('index', 'Área do Mestre', ligar(md_inicio, ''))]
    partes += [(p, t, ligar(md, '../')) for p, t, md in paginas]
    return partes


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


def cifrar(texto, senha):
    sal, iv = os.urandom(16), os.urandom(12)
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=ITERACOES)
    chave = kdf.derive(normalizar(senha).encode('utf-8'))
    b64 = lambda b: base64.b64encode(b).decode('ascii')
    return {'v': 1, 'iter': ITERACOES, 'sal': b64(sal), 'iv': b64(iv),
            'dados': b64(AESGCM(chave).encrypt(iv, texto.encode('utf-8'), None))}


def pagina(parte, titulo):
    if parte == 'index':
        return ('# Área do Mestre\n\nSó para o Mestre de Aethelgard. Jogador, volte para o '
                '[Guia da Campanha](../campanhas/aethelgard.md).\n\n'
                '<div id="fj-area-mestre" data-parte="index"></div>\n')
    return f'# {titulo}\n\n<div id="fj-area-mestre" data-parte="{parte}"></div>\n'


def main():
    senha = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('FORJA_SENHA_MESTRE')
    if not senha:
        sys.exit('Passe a senha: python campanhas/aethelgard/area_mestre.py SENHA')
    partes = montar()
    PAGINAS.mkdir(parents=True, exist_ok=True)
    DADOS.mkdir(parents=True, exist_ok=True)
    feitas = set()
    for parte, titulo, md in partes:
        md, teia = separar_teia(md)
        html = embutir_imagens(markdown.markdown(md, extensions=['tables', 'attr_list', 'md_in_html']))
        if teia:
            dados = escape(json.dumps(teia, ensure_ascii=False), quote=True)
            html = html.replace('<p>FJ-TEIA</p>', f'<div class="fj-teia" data-teia="{dados}"></div>')
        (DADOS / f'{parte}.json').write_text(json.dumps(cifrar(html, senha)), encoding='utf-8')
        (PAGINAS / f'{parte}.md').write_text(pagina(parte, titulo), encoding='utf-8')
        feitas.add(parte)
    # apaga páginas e dados de lugares que saíram do mundo
    for velho in list(PAGINAS.glob('*.md')) + list(DADOS.glob('*.json')):
        if velho.stem not in feitas:
            velho.unlink()
    total = sum(f.stat().st_size for f in DADOS.glob('*.json')) // 1024
    print(f'{len(partes)} páginas, {total} KB cifrados')
    nav = MKDOCS.read_text(encoding='utf-8')
    faltam = [f'    - "{t}": area-mestre/{p}.md' for p, t, _ in partes
              if p != 'index' and f'area-mestre/{p}.md' not in nav]
    if faltam:
        print('Faltam no nav do mkdocs.yml, na seção Área do Mestre:\n' + '\n'.join(faltam))


if __name__ == '__main__':
    main()
