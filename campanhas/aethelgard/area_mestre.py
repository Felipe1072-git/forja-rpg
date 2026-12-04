"""Área do Mestre do site: cifra o mundo de Aethelgard com uma senha.

O conteúdo é o próprio `mundo-mestre.md` (ignorado pelo git, como toda nota
`*-mestre.md`), com o mapa da Treva (`mapa-treva.png`) embutido na seção
"A Treva: o Mapa" e um sumário no topo. Este script converte o Markdown em
HTML, embute as imagens e cifra tudo com AES-GCM, numa chave tirada da senha
(PBKDF2). O site só recebe o arquivo cifrado, `docs/assets/data/area-mestre.json`;
a página `docs/campanhas/mestre.md` pede a senha e decifra no navegador
(`docs/assets/js/area-mestre.js`).

Rode de novo sempre que mudar o mundo ou o mapa. A senha não fica guardada em
lugar nenhum. Maiúsculas e espaços não contam: "Porta Velha 7" e
"portavelha7" são a mesma senha.

Uso:
    python campanhas/aethelgard/area_mestre.py SENHA
"""
import base64
import html as htmllib
import io
import json
import os
import re
import sys
from pathlib import Path

import markdown
from PIL import Image
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

AQUI = Path(__file__).resolve().parent
MUNDO = AQUI / 'mundo-mestre.md'
TITULO_MAPA = '## A Treva: o Mapa'
MAPA = ('![Mapa da Treva: cavernas sob a região, com o Mar Sem Sol no centro, a Cidade-Teia '
        'dos drows e a Garganta ao sul, e o lago da superfície em tracejado azul](mapa-treva.png)')
SAIDA = AQUI.parents[1] / 'docs' / 'assets' / 'data' / 'area-mestre.json'
ITERACOES = 250_000


def normalizar(senha):
    return re.sub(r'\s+', '', senha).lower()


def embutir_imagens(html, pasta):
    """Troca cada <img src="arquivo"> local por uma imagem WebP embutida."""
    def troca(m):
        caminho = (pasta / m.group(2)).resolve()
        im = Image.open(caminho).convert('RGB')
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=82, method=6)
        dado = base64.b64encode(buf.getvalue()).decode('ascii')
        return f'{m.group(1)}data:image/webp;base64,{dado}{m.group(3)}'
    return re.sub(r'(<img[^>]*?src=")(?!data:|https?:)([^"]+)(")', troca, html)


def montar_markdown():
    linhas = MUNDO.read_text(encoding='utf-8').split('\n')
    if linhas and linhas[0].startswith('# '):
        linhas = linhas[1:]  # a página do site já tem o título
    if TITULO_MAPA in linhas:
        i = linhas.index(TITULO_MAPA)
        linhas[i + 1:i + 1] = ['', 'Toque no mapa para ampliar.', '', MAPA]
    return '\n'.join(linhas)


def sumario(tokens):
    itens = ''.join(f'<li><a href="#{t["id"]}">{htmllib.escape(htmllib.unescape(t["name"]))}</a></li>'
                    for t in tokens)
    return f'<nav class="fj-sumario"><p class="fj-sumario-titulo">Sumário</p><ul>{itens}</ul></nav>'


def main():
    senha = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('FORJA_SENHA_MESTRE')
    if not senha:
        sys.exit('Passe a senha: python campanhas/aethelgard/area_mestre.py SENHA')
    md = markdown.Markdown(extensions=['tables', 'attr_list', 'md_in_html', 'toc'])
    corpo = md.convert(montar_markdown())
    html = sumario(md.toc_tokens) + embutir_imagens(corpo, AQUI)

    sal, iv = os.urandom(16), os.urandom(12)
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=ITERACOES)
    chave = kdf.derive(normalizar(senha).encode('utf-8'))
    cifrado = AESGCM(chave).encrypt(iv, html.encode('utf-8'), None)

    b64 = lambda b: base64.b64encode(b).decode('ascii')
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps({'v': 1, 'iter': ITERACOES, 'sal': b64(sal), 'iv': b64(iv),
                                 'dados': b64(cifrado)}), encoding='utf-8')
    print(f'{SAIDA.relative_to(AQUI.parents[1])}: {SAIDA.stat().st_size // 1024} KB, '
          f'{len(md.toc_tokens)} seções')


if __name__ == '__main__':
    main()
