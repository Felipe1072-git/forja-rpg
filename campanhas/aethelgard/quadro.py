"""Quadro de Missões: uma folha A4 para entregar aos jogadores no começo da sessão.

Estilo OSR com cara de videogame: o patrono, a missão principal, as outras missões
(com perigo em caveiras, prêmio e carimbo de PROCURADA), os relógios e os rumores
num d6. O conteúdo fica em `quadro-mestre.md` (ignorado pelo git, para não estragar a
surpresa antes da sessão); o formato está explicado no topo dele.

    python campanhas/aethelgard/quadro.py

Grava `campanhas/aethelgard/pdf/quadro-missoes.pdf` (o da Área do Mestre, em Na Mesa) e diz quantos mm sobram na folha
(negativo = passou da margem).
"""
import base64
import html
import math
import pathlib
import re
import subprocess
import sys
import time

import markdown

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / 'fichas'))
import gerar_fichas as gf  # noqa: E402

FONTE = AQUI / 'quadro-mestre.md'
RETRATOS = RAIZ / 'docs' / 'assets' / 'images' / 'aethelgard' / 'npcs'
BUILD = AQUI / 'build'
SAIDA = AQUI / 'pdf'

CAVEIRA = ('<svg class="qm-caveira{}" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 1C5 1 2 4.5 2 8.6c0 '
           '2.6 1.3 4.4 3 5.4V17a1 1 0 0 0 1 1h1v-2h1.5v2h3v-2H13v2h1a1 1 0 0 0 1-1v-3c1.7-1 3-2.8 3-5.4C18 4.5 '
           '15 1 10 1z"/><circle cx="6.8" cy="9" r="2" class="qm-oco"/><circle cx="13.2" cy="9" r="2" class="qm-oco"/>'
           '<path d="M10 11.2l-1.2 2.2h2.4z" class="qm-oco"/></svg>')


def esc(texto):
    return html.escape(texto, quote=False)


def md_linha(texto):
    """Markdown de uma linha, sem o <p>."""
    return markdown.markdown(texto)[3:-4]


def campos(bloco):
    """Separa as linhas `Campo: valor` do topo do bloco e o resto do texto."""
    dados, resto = {}, []
    linhas = bloco.strip().splitlines()
    i = 0
    while i < len(linhas) and re.match(r'^[A-ZÀ-Ú][\wÀ-ÿ ]*:( |$)', linhas[i]):
        campo, valor = linhas[i].split(':', 1)
        dados[campo.strip()] = valor.strip()
        i += 1
    resto = '\n'.join(linhas[i:]).strip()
    return dados, resto


def ler():
    texto = FONTE.read_text(encoding='utf-8')
    topo, *secoes = re.split(r'^## ', texto, flags=re.M)
    geral = dict(re.findall(r'^(Sessão|Quando|Onde|Clima): *(.*)$', topo, re.M))
    partes = {}
    for s in secoes:
        titulo, corpo = s.split('\n', 1)
        partes[titulo.strip()] = corpo
    return geral, partes


def missoes(corpo):
    """Cada ### vira uma missão: (título, campos, texto, tabela ou None)."""
    lista = []
    for bloco in re.split(r'^### ', corpo, flags=re.M)[1:]:
        titulo, resto = bloco.split('\n', 1)
        dados, texto = campos(resto)
        tabela = None
        if '|' in texto:
            linhas = [l for l in texto.splitlines() if l.startswith('|')]
            texto = '\n'.join(l for l in texto.splitlines() if not l.startswith('|')).strip()
            celulas = [[c.strip() for c in l.strip().strip('|').split('|')] for l in linhas]
            tabela = (celulas[0], [c for c in celulas[1:] if not set(''.join(c)) <= set('-')])
        lista.append((titulo.strip(), dados, texto, tabela))
    return lista


def retrato(nome, cls):
    arquivo = next(iter(sorted(RETRATOS.glob(nome + '.*'))), None)
    if not arquivo:
        print(f'Quadro: não achei o retrato "{nome}"')
        return ''
    dado = base64.b64encode(arquivo.read_bytes()).decode('ascii')
    tipo = 'webp' if arquivo.suffix == '.webp' else 'png'
    return f'<img class="{cls}" src="data:image/{tipo};base64,{dado}" alt="">'


def perigo(valor):
    if not valor or valor == '?':
        return '<span class="qm-desconhecido">?</span>'
    n = max(0, min(3, int(valor)))
    return ''.join(CAVEIRA.format('' if i < n else ' qm-apagada') for i in range(3))


def meta(dados, premio_linha=True):
    h = '<dl class="qm-meta">'
    for campo in ('Pede', 'Onde'):
        if dados.get(campo):
            h += f'<dt>{campo}</dt><dd>{md_linha(dados[campo])}</dd>'
    h += f'<dt>Perigo</dt><dd class="qm-perigo">{perigo(dados.get("Perigo"))}</dd>'
    if 'Prêmio' in dados:
        premio = md_linha(dados['Prêmio']) if dados['Prêmio'] else '<span class="qm-preencher"></span>'
        h += f'<dt>Prêmio</dt><dd>{premio}</dd>'
    return h + '</dl>'


def cartao(titulo, dados, texto, tabela=None, principal=False):
    cls = 'qm-missao qm-principal' if principal else 'qm-missao'
    h = f'<article class="{cls}">'
    if dados.get('Selo'):
        h += f'<span class="qm-selo">{esc(dados["Selo"])}</span>'
    if dados.get('Retrato'):
        h += retrato(dados['Retrato'], 'qm-missao-retrato')
    h += f'<h3><span class="qm-caixa"></span>{esc(titulo)}</h3>'
    h += meta(dados)
    if texto:
        h += markdown.markdown(texto)
    if tabela:
        cab, linhas = tabela
        h += '<table class="qm-aliados"><thead><tr><th></th>' + ''.join(f'<th>{esc(c)}</th>' for c in cab)
        h += '</tr></thead><tbody>'
        for linha in linhas:
            h += '<tr><td><span class="qm-caixa"></span></td>' + ''.join(f'<td>{md_linha(c)}</td>' for c in linha) + '</tr>'
        h += '</tbody></table>'
    return h + '</article>'


def relogio(nome, partes, marcadas, texto):
    partes, marcadas = int(partes), int(marcadas)
    svg = '<svg class="qm-relogio-svg" viewBox="-50 -50 100 100" aria-hidden="true">'
    for i in range(partes):
        a0 = math.radians(-90 + 360 * i / partes)
        a1 = math.radians(-90 + 360 * (i + 1) / partes)
        x0, y0, x1, y1 = 46 * math.cos(a0), 46 * math.sin(a0), 46 * math.cos(a1), 46 * math.sin(a1)
        cheia = ' qm-cheia' if i < marcadas else ''
        svg += f'<path class="qm-fatia{cheia}" d="M0,0 L{x0:.2f},{y0:.2f} A46,46 0 0 1 {x1:.2f},{y1:.2f} Z"/>'
    svg += '<circle r="46" class="qm-aro"/></svg>'
    return (f'<div class="qm-relogio">{svg}<p class="qm-relogio-nome">{esc(nome)}</p>'
            f'<p class="qm-relogio-texto">{md_linha(texto)}</p></div>')


def montar():
    geral, partes = ler()
    pat, _ = campos(partes['Patrono'])
    h = '<div class="qm-folha">'
    h += ('<header class="qm-topo"><div><p class="qm-camp">Aethelgard</p><h1>Quadro de Missões</h1></div>'
          f'<div class="qm-lado"><p><b>Sessão {esc(geral.get("Sessão", ""))}</b></p>'
          f'<p>{esc(geral.get("Quando", ""))}</p><p>{esc(geral.get("Onde", ""))}</p></div></header>')
    if geral.get('Clima'):
        h += f'<p class="qm-clima">{md_linha(geral["Clima"])}</p>'
    # patrono e missão principal
    h += '<div class="qm-cima"><section class="qm-patrono"><p class="qm-rot">Patrono</p>'
    if pat.get('Retrato'):
        h += retrato(pat['Retrato'], 'qm-patrono-retrato')
    h += f'<p class="qm-patrono-nome">{esc(pat.get("Nome", ""))}</p><dl class="qm-meta">'
    for campo in ('Quem é', 'Quer', 'Paga'):
        if pat.get(campo):
            h += f'<dt>{campo}</dt><dd>{md_linha(pat[campo])}</dd>'
    h += '</dl>'
    if pat.get('Fala'):
        h += f'<p class="qm-fala">{md_linha(pat["Fala"])}</p>'
    h += '</section><section class="qm-coluna-principal"><p class="qm-rot">&#9733; Missão Principal</p>'
    for m in missoes(partes['Missão Principal']):
        h += cartao(*m, principal=True)
    h += '</section></div>'
    # as outras missões
    h += '<p class="qm-rot">Missões</p><div class="qm-missoes">'
    for m in missoes(partes['Missões']):
        h += cartao(*m)
    h += '</div>'
    # relógios e rumores
    relogios = re.findall(r'^- (.+)$', partes['Relógios'], re.M)
    h += ('<div class="qm-baixo"><section><p class="qm-rot">Relógios</p>'
          f'<div class="qm-relogios" style="grid-template-columns: repeat({max(len(relogios), 2)}, 1fr)">')
    for linha in relogios:
        h += relogio(*[c.strip() for c in linha.split('|')])
    h += ('</div><p class="qm-legenda">Quando um relógio enche, acontece. O Mestre marca; '
          'o que vocês fizerem pode atrasar ou parar.</p></section>')
    h += ('<section><p class="qm-rot">Rumores</p><table class="qm-rumores"><thead><tr><th>d6</th><th>Ouvido por aí</th>'
          '<th>V</th><th>F</th></tr></thead><tbody>')
    for i, rumor in enumerate(re.findall(r'^- (.+)$', partes['Rumores'], re.M)[:6], 1):
        h += (f'<tr><td class="qm-d6">{i}</td><td>{md_linha(rumor)}</td>'
              '<td><span class="qm-caixa"></span></td><td><span class="qm-caixa"></span></td></tr>')
    h += '</tbody></table><p class="qm-legenda">Ninguém garante. Marquem V ou F quando descobrirem.</p></section></div>'
    h += (f'<footer class="qm-pe"><span>Escolham um rumo. O relógio não espera.</span>'
          f'{gf.LOGO}</footer>')
    return h + '</div>', geral.get('Sessão', 'x')


CSS = """
@import url("https://fonts.googleapis.com/css2?family=IM+Fell+English+SC&family=IM+Fell+English:ital@0;1&family=EB+Garamond:ital,wght@0,400;0,700;1,400&display=swap");
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; background: #fff; }
body { color: #111; font-family: "EB Garamond", Georgia, serif; font-size: 9.4pt; line-height: 1.2;
  -webkit-print-color-adjust: exact; print-color-adjust: exact; }
p { margin: 0 0 .9mm; }
.qm-folha { width: 210mm; height: 297mm; padding: 9mm 10mm 8mm; display: flex; flex-direction: column; gap: 2.4mm;
  overflow: hidden; }
.qm-topo { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 1.2mm solid #111;
  padding-bottom: 1.5mm; }
.qm-camp { font-family: "IM Fell English SC", serif; font-size: 11pt; letter-spacing: .35em; margin: 0; }
h1 { font-family: "IM Fell English SC", serif; font-weight: normal; font-size: 31pt; line-height: .9; margin: 0; }
.qm-lado { text-align: right; font-size: 9.5pt; font-style: italic; }
.qm-lado p { margin: 0; }
.qm-lado b { font-family: "IM Fell English SC", serif; font-style: normal; font-weight: normal; font-size: 13pt; }
.qm-clima { margin: 0; padding: 1.2mm 3mm; border-left: 1.2mm solid #8e1b17; background: #f1efe9;
  font-family: "IM Fell English", serif; font-style: italic; font-size: 10pt; line-height: 1.25; }
.qm-rot { font-family: "IM Fell English SC", serif; font-size: 11.5pt; letter-spacing: .12em; text-transform: uppercase;
  margin: 0 0 1mm; display: flex; align-items: center; gap: 2mm; }
.qm-rot::after { content: ""; flex: 1; border-bottom: .35mm solid #111; }
.qm-cima { display: grid; grid-template-columns: 52mm 1fr; gap: 4mm; }
.qm-patrono { border: .5mm solid #111; padding: 2mm 2.5mm; background: #f1efe9; }
.qm-patrono .qm-rot::after { display: none; }
.qm-patrono-retrato { display: block; width: 90%; margin-left: auto; margin-right: auto; aspect-ratio: 1; object-fit: cover; object-position: 50% 18%;
  border: .4mm solid #111; margin-bottom: 1.4mm; background: #fff; }
.qm-patrono-nome { font-family: "IM Fell English SC", serif; font-size: 13pt; line-height: 1.05; margin-bottom: 1.2mm; }
.qm-fala { font-family: "IM Fell English", serif; font-style: italic; font-size: 9.6pt; margin: 1.4mm 0 0;
  border-top: .3mm solid #111; padding-top: 1.2mm; }
.qm-meta { display: grid; grid-template-columns: auto 1fr; gap: .3mm 2mm; margin: 0 0 1.2mm; font-size: 9pt; }
.qm-meta dt { font-family: "IM Fell English SC", serif; letter-spacing: .03em; }
.qm-meta dd { margin: 0; }
.qm-perigo { display: flex; align-items: center; gap: .6mm; }
.qm-caveira { width: 3.6mm; height: 3.6mm; fill: #111; }
.qm-caveira .qm-oco { fill: #fff; }
.qm-caveira.qm-apagada { fill: #c9c6bf; }
.qm-desconhecido { font-weight: bold; }
.qm-preencher { display: inline-block; width: 26mm; border-bottom: .3mm solid #111; height: 3.4mm; vertical-align: bottom; }
.qm-caixa { display: inline-block; width: 3.4mm; height: 3.4mm; border: .4mm solid #111; vertical-align: -.5mm;
  margin-right: 1.4mm; background: #fff; }
.qm-missao { position: relative; border: .5mm solid #111; padding: 1.8mm 2.4mm 1.4mm; background: #fff; break-inside: avoid; }
.qm-principal { border-width: .8mm; box-shadow: 1.2mm 1.2mm 0 #111; }
.qm-missao h3 { font-family: "IM Fell English SC", serif; font-weight: normal; font-size: 12.5pt; line-height: 1.05;
  margin: 0 0 1.2mm; padding-right: 2mm; }
.qm-principal h3 { font-size: 16pt; }
.qm-missao p { font-size: 9.4pt; }
.qm-missao-retrato { float: right; width: 15mm; height: 15mm; object-fit: cover; object-position: 50% 18%;
  border: .4mm solid #111; margin: 0 0 1mm 1.5mm; }
.qm-selo { position: absolute; top: 15mm; right: 1.5mm; transform: rotate(-10deg); font-family: "IM Fell English SC", serif;
  font-size: 10pt; letter-spacing: .12em; text-transform: uppercase; color: #8e1b17; border: .55mm solid #8e1b17;
  padding: .1mm 1.6mm 0; background: rgba(255,255,255,.85); z-index: 2; }
.qm-missoes { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2.6mm; }
.qm-aliados { width: 100%; border-collapse: collapse; font-size: 8.7pt; line-height: 1.15; margin-top: 1mm; }
.qm-aliados th { font-family: "IM Fell English SC", serif; font-weight: normal; text-align: left; font-size: 9pt;
  border-bottom: .4mm solid #111; padding: 0 1mm .4mm 0; }
.qm-aliados td { border-bottom: .2mm solid #bbb; padding: .55mm 1mm .55mm 0; vertical-align: top; }
.qm-aliados td:first-child { width: 5mm; }
.qm-aliados td:nth-child(2) { font-weight: bold; width: 32%; }
.qm-baixo { display: grid; grid-template-columns: 1fr 1.25fr; gap: 5mm; }
.qm-relogios { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2mm; text-align: center; }
.qm-relogio-svg { width: 19mm; height: 19mm; display: block; margin: 0 auto 1mm; }
.qm-fatia { fill: #fff; stroke: #111; stroke-width: 1.6; }
.qm-fatia.qm-cheia { fill: #8e1b17; }
.qm-aro { fill: none; stroke: #111; stroke-width: 3; }
.qm-relogio-nome { font-family: "IM Fell English SC", serif; font-size: 10.5pt; line-height: 1.05; margin-bottom: .6mm; }
.qm-relogio-texto { font-size: 8.8pt; line-height: 1.15; font-style: italic; }
.qm-legenda { font-size: 8pt; font-style: italic; margin: 1.2mm 0 0; }
.qm-rumores { width: 100%; border-collapse: collapse; font-size: 9.3pt; line-height: 1.15; }
.qm-rumores th { font-family: "IM Fell English SC", serif; font-weight: normal; text-align: left; border-bottom: .4mm solid #111;
  padding: 0 1mm .4mm; }
.qm-rumores td { border-bottom: .2mm solid #bbb; padding: .6mm 1mm; vertical-align: middle; }
.qm-rumores th:nth-child(n+3), .qm-rumores td:nth-child(n+3) { width: 6mm; text-align: center; padding: 0; }
.qm-rumores td:nth-child(n+3) .qm-caixa { margin: 0; }
.qm-d6 { font-family: "IM Fell English SC", serif; font-size: 11pt; text-align: center; width: 6mm; }
.qm-pe { margin-top: auto; display: flex; justify-content: space-between; align-items: center; border-top: .6mm solid #111;
  padding-top: 1.4mm; font-family: "IM Fell English", serif; font-style: italic; font-size: 10pt; }
.fh-logo { display: flex; align-items: center; gap: 1.5mm; font-family: "IM Fell English SC", serif; font-style: normal;
  font-size: 10pt; }
.fh-logo svg { width: 6mm; height: 6mm; }
"""

MEDIDA = """<pre id="medida"></pre><script>
const f = document.querySelector('.qm-folha'), pe = document.querySelector('.qm-pe');
const mm = (px) => (px * 25.4 / 96).toFixed(1);
document.fonts.ready.then(() => {
  // o rodapé fica colado no fim da folha: sobra = vão livre acima dele, ou quanto ele passou do fim
  const fundo = f.getBoundingClientRect().bottom - parseFloat(getComputedStyle(f).paddingBottom);
  const resto = [...f.children].filter((c) => c !== pe).pop();
  const vao = parseFloat(getComputedStyle(f).rowGap);
  const p = pe.getBoundingClientRect();
  document.getElementById('medida').textContent = mm(fundo - p.bottom + p.top - resto.getBoundingClientRect().bottom - vao);
});
</script>"""


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    SAIDA.mkdir(parents=True, exist_ok=True)
    corpo, sessao = montar()
    pagina = ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Quadro de Missões</title>'
              f'<style>{CSS}</style></head><body>{corpo}</body></html>')
    html_path = BUILD / f'quadro-sessao-{sessao}.html'
    html_path.write_text(pagina, encoding='utf-8')
    chrome = gf.achar_chrome()
    pdf = SAIDA / 'quadro-missoes.pdf'
    # o Chrome leva uns segundos para soltar o perfil depois de uma rodada; sem isso, ele sai sem gravar
    antes = pdf.stat().st_mtime if pdf.exists() else 0
    for tentativa in range(5):
        gf.imprimir(chrome, html_path, pdf)
        if pdf.exists() and pdf.stat().st_mtime > antes:
            break
        time.sleep(3)
    else:
        sys.exit('O Chrome não regravou o PDF. Feche outros Chromes headless e rode de novo.')
    print(pdf.relative_to(RAIZ))
    medida = BUILD / 'quadro-medida.html'
    medida.write_text(pagina.replace('</body>', MEDIDA + '</body>'), encoding='utf-8')
    saida = subprocess.run([chrome, '--headless=new', '--disable-gpu', f'--user-data-dir={gf.BUILD / "perfil-medida"}',
                            '--virtual-time-budget=5000', '--dump-dom', medida.as_uri()],
                           capture_output=True, text=True, encoding='utf-8', timeout=120).stdout
    achado = re.search(r'<pre[^>]*id="medida"[^>]*>(.*?)</pre>', saida)
    print('sobra (mm):', achado.group(1) if achado else 'não medida')


if __name__ == '__main__':
    main()
