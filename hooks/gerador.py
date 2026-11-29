"""Dados do Gerador de Personagens.

No fim do build, lê as páginas do livro (classes, ancestralidades,
antecedentes, títulos, equipamento e divindades) e grava um JSON que a
página Gerador usa no navegador. Assim o gerador acompanha o livro sem
precisar copiar nenhuma regra (nem os nomes, que saem das tabelas de
Ancestralidades).
"""
import json
import os
import re

_TRACO = re.compile(r'^\*\*(.+?)\.\*\*\s*(.+)$')
_FORA = {'Base', 'Atributo principal', 'Armas', 'Armaduras', 'Habilidades iniciais', 'Classe exótica'}
_ATRIBUTOS = ['Força', 'Destreza', 'Constituição', 'Inteligência', 'Sabedoria', 'Carisma']
# Dons do Empíreo: uma seção "### ASA DA <ATRIBUTO>" com a tabela | Valor | Dom |.
_ASA = re.compile(r'^### ASA D[AO] (.+)\n\n((?:\|.*\n?)+)', re.M)


def _ler(docs, rel):
    with open(os.path.join(docs, rel), encoding='utf-8') as f:
        return f.read()


def _celulas(linha):
    return [c.strip() for c in linha.strip().strip('|').split(' | ')]


def _tabelas(texto):
    """Devolve as tabelas do texto como listas de linhas (a primeira é o cabeçalho)."""
    tabelas, atual = [], []
    for linha in texto.split('\n'):
        if linha.startswith('|'):
            if re.match(r'^\|[-|\s]+\|$', linha):
                continue
            atual.append(_celulas(linha))
        elif atual:
            tabelas.append(atual)
            atual = []
    if atual:
        tabelas.append(atual)
    return tabelas


def _paginas_de_classe(nav):
    for item in nav:
        if isinstance(item, dict) and 'Classes' in item:
            def achatar(lista):
                for x in lista:
                    if isinstance(x, dict):
                        for v in x.values():
                            if isinstance(v, list):
                                yield from achatar(v)
                            else:
                                yield v
            return [p for p in achatar(item['Classes']) if not p.endswith('index.md')]
    return []


def _classe(docs, rel, exoticas):
    texto = _ler(docs, rel)
    nome = re.search(r'^# (.+)$', texto, re.M).group(1).strip()
    epigrafe = re.search(r'\n\n(.+)\n\{ \.epigrafe \}', texto)
    intro = texto.split('\n## ')[0]
    base = int(re.search(r'\*\*Base\.\*\* d(\d+)', texto).group(1))
    attr = re.search(r'\*\*Atributo principal\.\*\* ([^.\n]+)', texto).group(1)
    armas = re.search(r'\*\*Armas\.\*\* (.+?)\n', texto).group(1).rstrip('.')
    armaduras = re.search(r'\*\*Armaduras\.\*\* (.+?)\n', texto).group(1).rstrip('.')
    regras = []
    for linha in intro.split('\n'):
        m = _TRACO.match(linha)
        if m and m.group(1) not in _FORA:
            regras.append([m.group(1), m.group(2)])
    habilidades, colunas, tabelas, titulos = [], [], {}, []
    for tab in _tabelas(texto):
        cab = tab[0]
        if cab == ['d6', 'Ordem', 'Neutro', 'Caos']:
            titulos = [l[1:4] for l in tab[1:]]
        elif re.match(r'^d\d+$', cab[0]) and cab[1] not in ('Habilidade', 'Magia'):
            tabelas[cab[1]] = [l[1:] for l in tab[1:]]
        # Criomante: | d20 | Habilidade | Custo | Cavaleiro | Feiticeiro |, sem melhorias: cada versão é
        # uma coluna (como os elementos do Dobrador), e o avanço Outra versão dá a outra coluna.
        if cab[0] == 'd20' and cab[1] == 'Habilidade' and cab[3:] == ['Cavaleiro', 'Feiticeiro']:
            colunas = ['Cavaleiro', 'Feiticeiro']
            for linha in tab[1:]:
                if len(linha) >= 5:
                    habilidades.append({'nome': linha[1], 'custo': linha[2], 'partes': [linha[3], linha[4], '', '']})
        # Aberração: | d20 | Habilidade | Custo | Efeito | Desperto |, sem melhorias. As duas colunas
        # viram um efeito só, e o avanço Melhoria some (não há melhorias para escolher).
        if cab[0] == 'd20' and cab[1] == 'Habilidade' and cab[3:] == ['Efeito', 'Desperto']:
            colunas = ['Efeito', '', '', '']
            for linha in tab[1:]:
                if len(linha) >= 5:
                    habilidades.append({'nome': linha[1], 'custo': linha[2],
                                        'partes': [linha[3] + ' **Desperto:** ' + linha[4], '', '', '']})
        if cab[0] == 'd20' and len(cab) >= 7 and cab[1] in ('Habilidade', 'Magia'):
            colunas = cab[3:]
            # Arcanista Selvagem: colunas Normal, Forte, Lendário e Desastre, sem melhorias. Viram um
            # efeito só, e o avanço Domínio entra no lugar da primeira melhoria (não muda o custo).
            escada = colunas[:2] == ['Normal', 'Forte']
            if escada:
                colunas = ['Efeito', 'Domínio', '', '']
            for linha in tab[1:]:
                if len(linha) < 7:
                    continue
                partes = linha[3:7]
                if escada:
                    partes = [partes[0] + ' **Forte:** ' + partes[1] + ' **Lendário:** ' + partes[2]
                              + ' **Desastre:** ' + partes[3],
                              '**Domínio:** +2 nos testes de conjuração desta magia.', '', '']
                habilidades.append({'nome': linha[1], 'custo': linha[2], 'partes': partes})
    # Retornado: lista comum e uma lista por tipo de morto-vivo, cada uma numa seção "### NOME"
    # com a tabela | d12 | Habilidade | ...; a tabela | d6 | Tipo | ... diz a faixa de cada tipo.
    # Metamorfo: a mesma estrutura, com | d6 | Forma | ...; formas não são degraus de uma escada.
    tipos, escada = [], True
    for tab in _tabelas(texto):
        if tab[0][:2] in (['d6', 'Tipo'], ['d6', 'Forma']):
            escada = tab[0][1] == 'Tipo'
            for l in tab[1:]:
                faixa = [int(x) for x in re.findall(r'\d+', l[0])]
                tipos.append({'nome': l[1], 'faixa': [faixa[0], faixa[-1]], 'tracos': []})
    secoes = re.split(r'^### (.+)$', texto, flags=re.M)
    for titulo, corpo in zip(secoes[1::2], secoes[2::2]):
        corpo = corpo.split('\n## ')[0]
        tipo = next((t for t in tipos if t['nome'].upper() == titulo.strip()), None)
        if tipo:
            tipo['tracos'] = [[m.group(1), m.group(2)] for m in (_TRACO.match(l) for l in corpo.split('\n')) if m]
        for tab in _tabelas(corpo):
            cab = tab[0]
            if cab[0] == 'd12' and len(cab) >= 7 and cab[1] == 'Habilidade':
                colunas = cab[3:]
                for linha in tab[1:]:
                    if len(linha) >= 7:
                        habilidades.append({'nome': linha[1], 'custo': linha[2], 'partes': linha[3:7],
                                            'grupo': tipo['nome'] if tipo else ''})
    dons = []
    for m in _ASA.finditer(texto):
        atributo = next(a for a in _ATRIBUTOS if a.upper() == m.group(1).strip())
        degraus = [[int(l[0]), l[1]] for l in _tabelas(m.group(2))[0][1:]]
        dons.append({'atributo': atributo, 'degraus': degraus})
    # "O seu maior atributo" (Empíreo): qualquer um dos seis pode ser o principal.
    atributos = _ATRIBUTOS[:] if 'maior atributo' in attr else [a.strip() for a in re.split(r', | ou ', attr)]
    return {
        'nome': nome, 'arquivo': rel, 'exotica': nome in exoticas,
        'epigrafe': epigrafe.group(1).strip() if epigrafe else '',
        'base': base, 'atributos': atributos,
        'armas': armas, 'armaduras': armaduras, 'regras': regras,
        'colunas': colunas, 'habilidades': habilidades, 'tabelas': tabelas, 'titulos': titulos,
        'dons': dons, 'tipos': tipos, 'escada': escada,
    }


def _ancestralidades(docs):
    texto = _ler(docs, 'personagem/ancestralidades.md')
    rolagem = []
    for linha in _tabelas(texto)[0][1:]:
        faixa = [int(x) for x in re.findall(r'\d+', linha[0])]
        rolagem.append([faixa[0], faixa[-1], linha[1]])
    lista = []
    for bloco in texto.split('<div class="fj-card" markdown>')[1:]:
        nome = re.search(r'^## (.+)$', bloco, re.M).group(1).strip()
        epi = re.search(r'\n\n(.+)\n\{ \.epigrafe \}', bloco)
        cartao = bloco.split('</div>')[0]
        tracos = [[m.group(1), m.group(2)] for m in (_TRACO.match(l) for l in cartao.split('\n')) if m]
        # Traço que termina em ":" abre uma tabela de opções (ex.: modelos do Autômato).
        for tab in _tabelas(cartao):
            alvo = next((t for t in tracos if t[1].endswith(':')), None)
            if alvo:
                alvo[1] += ''.join(f' {l[0]}: {tab[0][1]} {l[1]}. {l[2]}.' for l in tab[1:])
        lista.append({'nome': nome, 'epigrafe': epi.group(1).strip() if epi else '', 'tracos': tracos})
    _misturas(lista)
    return rolagem, lista


_LADO = re.compile(r'\bd[oa]s? ([A-ZÀ-Ý][\w\-À-ÿ]*(?: [\w\-À-ÿ]+)*?) \(([^)]+)\)')


def _misturas(lista):
    """Traço do tipo "Escolha um traço do Humano (A ou B) e um do Orc (C ou D)" (Dois sangues,
    Dois mundos): guarda, para cada lado, a ancestralidade de origem e as opções que a regra lista.
    O gerador deixa escolher no Montar e sorteia no Aleatório e no Funil."""
    por_nome = {a['nome']: a for a in lista}
    for anc in lista:
        for nome, texto in anc['tracos']:
            if not texto.startswith('Escolha um traço'):
                continue
            lados = []
            for origem, opcoes in _LADO.findall(texto):
                fonte = por_nome.get(origem)
                nomes = [o.strip() for o in re.split(r',| ou ', opcoes) if o.strip()]
                if not fonte or not all(any(t[0] == o for t in fonte['tracos']) for o in nomes):
                    lados = []
                    break
                lados.append({'anc': origem, 'opcoes': nomes})
            if len(lados) >= 2:
                anc['mistura'] = {'traco': nome, 'lados': lados}


def _nomes(docs):
    """Nomes e alcunhas das tabelas do fim de Ancestralidades."""
    nomes, alcunhas = {}, []
    for tab in _tabelas(_ler(docs, 'personagem/ancestralidades.md')):
        cab = tab[0]
        if cab[0] == 'd20' and len(cab) > 1 and ': ' in cab[1]:
            for col, titulo in enumerate(cab[1:], 1):
                povo = titulo.split(':')[0]
                nomes.setdefault(povo, []).extend(l[col] for l in tab[1:] if len(l) > col)
        elif cab[:2] == ['d20', 'Alcunha']:
            for l in tab[1:]:
                alcunhas.extend(l[k] for k in range(1, len(l), 2))
    return nomes, alcunhas


def _detalhes(docs):
    texto = _ler(docs, 'personagem/detalhes.md')
    antecedentes = []
    for tab in _tabelas(texto):
        cab = tab[0]
        if cab[1] == 'Antecedente':
            antecedentes = [[l[1], l[2]] for l in tab[1:]]
    return antecedentes


def _equipamento(docs):
    texto = _ler(docs, 'equipamento.md')
    nivel0, armas, armaduras, basico = [], [], [], []
    for tab in _tabelas(texto):
        cab = tab[0]
        if cab[:2] == ['d12', 'Item']:
            nivel0 = [l[1] for l in tab[1:]]
        elif cab[0] == 'Arma':
            for l in tab[1:]:
                armas.append({'nome': l[0], 'categoria': l[1], 'custo': int(re.sub(r'\D', '', l[2]) or 0),
                              'dano': l[3], 'tipo': l[4], 'alcance': l[5], 'propriedades': l[6]})
        elif cab[0] == 'Armadura':
            for l in tab[1:]:
                armaduras.append({'nome': l[0], 'categoria': l[1], 'custo': int(re.sub(r'\D', '', l[2]) or 0),
                                  'ca': l[3], 'forca': l[4], 'propriedades': l[5]})
        elif cab == ['Item', 'Custo', 'Por espaço', 'Efeito']:
            for l in tab[1:]:
                basico.append({'nome': l[0], 'custo': int(re.sub(r'\D', '', l[1]) or 0), 'efeito': l[3]})
    return nivel0, armas, armaduras, basico


def _divindades(docs):
    texto = _ler(docs, 'divindades.md')
    exemplos = []
    for tab in _tabelas(texto):
        if tab[0][0] == 'Nome':
            for l in tab[1:]:
                exemplos.append({'nome': l[0].strip('*'), 'entidade': l[1], 'tendencia': l[2], 'dominio': l[3],
                                 'vinculo': l[4], 'responsabilidades': l[5], 'bencaos': l[6]})
    return exemplos


def on_post_build(config, **kwargs):
    docs = config['docs_dir']
    indice = _ler(docs, 'classes/index.md')
    exoticas = set()
    if '## CLASSES EXÓTICAS' in indice:
        for tab in _tabelas(indice.split('## CLASSES EXÓTICAS')[1])[:1]:
            exoticas = {l[0] for l in tab[1:]}
    classes = [_classe(docs, rel, exoticas) for rel in _paginas_de_classe(config['nav'])]
    rolagem, ancestralidades = _ancestralidades(docs)
    antecedentes = _detalhes(docs)
    titulos = {c['nome']: c['titulos'] for c in classes}
    nivel0, armas, armaduras, basico = _equipamento(docs)
    nomes, alcunhas = _nomes(docs)
    dados = {
        'classes': classes, 'ancestralidades': ancestralidades, 'rolagemAncestralidade': rolagem,
        'antecedentes': antecedentes, 'titulos': titulos, 'equipamentoNivel0': nivel0, 'equipamentoBasico': basico,
        'armas': armas, 'armaduras': armaduras, 'divindades': _divindades(docs), 'nomes': nomes, 'alcunhas': alcunhas,
    }
    destino = os.path.join(config['site_dir'], 'assets', 'data')
    os.makedirs(destino, exist_ok=True)
    with open(os.path.join(destino, 'gerador.json'), 'w', encoding='utf-8') as f:
        json.dump(dados, f, ensure_ascii=False)
