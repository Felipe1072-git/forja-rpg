"""Área do Mestre do site: cifra o conteúdo secreto com uma senha.

O conteúdo fica em `area-mestre/conteudo-mestre.md` (ignorado pelo git, como
toda nota `*-mestre.md`). Este script converte o Markdown em HTML, embute as
imagens e cifra tudo com AES-GCM, numa chave tirada da senha (PBKDF2). O site
só recebe o arquivo cifrado, `docs/assets/data/area-mestre.json`; a página
`docs/campanhas/area-do-mestre.md` pede a senha e decifra no navegador
(`docs/assets/js/area-mestre.js`).

A senha não fica guardada em lugar nenhum. Maiúsculas e espaços não contam:
"Porta Velha 7" e "portavelha7" são a mesma senha.

Uso:
    python campanhas/aethelgard/area_mestre.py SENHA
"""
import base64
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
CONTEUDO = AQUI / 'area-mestre' / 'conteudo-mestre.md'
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


def main():
    senha = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('FORJA_SENHA_MESTRE')
    if not senha:
        sys.exit('Passe a senha: python campanhas/aethelgard/area_mestre.py SENHA')
    texto = CONTEUDO.read_text(encoding='utf-8')
    html = markdown.markdown(texto, extensions=['tables', 'attr_list', 'md_in_html'])
    html = embutir_imagens(html, CONTEUDO.parent)

    sal, iv = os.urandom(16), os.urandom(12)
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=ITERACOES)
    chave = kdf.derive(normalizar(senha).encode('utf-8'))
    cifrado = AESGCM(chave).encrypt(iv, html.encode('utf-8'), None)

    b64 = lambda b: base64.b64encode(b).decode('ascii')
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps({'v': 1, 'iter': ITERACOES, 'sal': b64(sal), 'iv': b64(iv),
                                 'dados': b64(cifrado)}), encoding='utf-8')
    print(f'{SAIDA.relative_to(AQUI.parents[1])}: {SAIDA.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
