"""Publica no site a ficha personalizada de um personagem do grupo, uma por nível.

Usado pelos gerar.py de cada pasta. O site é público: a cópia do site sai sem o
nome do jogador. Cada nível vira um arquivo próprio (<slug>-nivel-<N>.pdf), então
as fichas antigas ficam guardadas para conferir escolhas. Depois de subir de nível,
acrescente a linha nova na tabela do personagem em docs/campanhas/aethelgard-fichas.md.
"""
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SITE_PDF = RAIZ / 'docs' / 'assets' / 'campanhas' / 'aethelgard' / 'fichas'
SITE_RETRATO = RAIZ / 'docs' / 'assets' / 'images' / 'aethelgard' / 'grupo'


def publicar(html_txt, aqui, slug, nivel, jogador, chrome, imprimir, retrato=None):
    publico = html_txt.replace(f'<dd>{jogador}</dd>', '<dd>&nbsp;</dd>') if jogador else html_txt
    if jogador and jogador in publico:
        sys.exit(f'O nome do jogador ({jogador}) ainda aparece na ficha do site.')
    tmp_html = aqui / f'ficha-{slug}-site.html'   # na pasta da ficha, por causa do retrato
    tmp_pdf = aqui / 'build' / f'{slug}-site.pdf'
    tmp_pdf.unlink(missing_ok=True)
    tmp_html.write_text(publico, encoding='utf-8')
    try:
        imprimir(chrome, tmp_html, tmp_pdf)
    finally:
        tmp_html.unlink(missing_ok=True)
    if not tmp_pdf.exists():
        sys.exit('O Chrome não gerou o PDF do site.')
    SITE_PDF.mkdir(parents=True, exist_ok=True)
    destino = SITE_PDF / f'{slug}-nivel-{nivel}.pdf'
    try:
        shutil.copyfile(tmp_pdf, destino)
    except PermissionError:
        sys.exit(f'Não deu para gravar {destino.name}: feche o PDF e rode de novo.')
    if retrato:
        from PIL import Image
        SITE_RETRATO.mkdir(parents=True, exist_ok=True)
        im = Image.open(aqui / retrato).convert('RGBA')
        im.thumbnail((480, 480))
        im.save(SITE_RETRATO / f'{slug}.webp', quality=86)
    return destino
