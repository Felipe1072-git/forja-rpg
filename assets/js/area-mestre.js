/* Área do Mestre: lê assets/data/mestre/<parte>.json (base64) e monta a página no navegador.
   O arquivo é gerado por campanhas/aethelgard/area_mestre.py. Sem senha desde 11/12/2026. */
(function () {
  const PASTA = new URL('../data/mestre/', document.currentScript.src).href;
  // a senha antiga, guardada nos navegadores de antes, não serve mais
  try { localStorage.removeItem('fj-area-mestre'); } catch (e) { /* nada */ }

  const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));

  // "senha" ficou nas assinaturas, sem uso, para não mexer em quem chama
  async function decifrarBytes(senha, arquivo) {
    const resp = await fetch(PASTA + arquivo + '.json', { cache: 'no-cache' });
    if (!resp.ok) throw new Error('sem-arquivo');
    const p = await resp.json();
    return b64(p.dados).buffer;
  }

  async function decifrar(senha, parte) {
    return new TextDecoder().decode(await decifrarBytes(senha, parte));
  }

  /* A Teia Desenhada: pontos e fios lidos do data-teia, gravado pelo area_mestre.py.
     Toque num ponto para ver só os fios dele; toque fora para ver todos. */
  const SVG = 'http://www.w3.org/2000/svg';
  const TIPOS = { aliado: 'Aliados', inimigo: 'Inimigos', 'família': 'Família' };
  const lado = s => s.normalize('NFD').replace(/[^a-zA-Z]/g, '').toLowerCase();

  function desenharTeia(caixa) {
    const { pontos, fios } = JSON.parse(caixa.dataset.teia);
    const no = (tag, attrs) => {
      const e = document.createElementNS(SVG, tag);
      for (const k in attrs) e.setAttribute(k, attrs[k]);
      return e;
    };
    const altura = Math.max(...pontos.map(p => p[3])) + 40;
    caixa.innerHTML = `
      <div class="fj-teia-legenda">${Object.entries(TIPOS).map(([t, nome]) =>
        `<span><i class="fj-teia-fio-${lado(t)}"></i>${nome}</span>`).join('')}</div>
      <div class="fj-teia-quadro"></div>
      <div class="fj-teia-nota" aria-live="polite"></div>`;
    const svg = no('svg', { viewBox: `0 0 680 ${altura}`, role: 'img', 'aria-label': 'Teia dos personagens' });
    caixa.querySelector('.fj-teia-quadro').appendChild(svg);
    const nota = caixa.querySelector('.fj-teia-nota');
    const gFios = svg.appendChild(no('g', {}));
    const gPontos = svg.appendChild(no('g', {}));
    const P = {};
    pontos.forEach(([nome, l, x, y, texto, pagina]) => { P[nome] = { nome, lado: l, x, y, texto, pagina }; });

    const linhas = fios.filter(([de, para]) => P[de] && P[para]).map(([de, para, tipo, texto]) => ({
      de, para, tipo, texto,
      el: gFios.appendChild(no('line', {
        x1: P[de].x, y1: P[de].y, x2: P[para].x, y2: P[para].y, class: `fj-teia-fio fj-teia-fio-${lado(tipo)}`
      }))
    }));

    Object.values(P).forEach(p => {
      const g = gPontos.appendChild(no('g', {
        class: `fj-teia-ponto fj-teia-lado-${lado(p.lado)}`, tabindex: 0, role: 'button', 'aria-label': p.nome
      }));
      const r = g.appendChild(no('rect', { y: p.y - 15, height: 30, rx: 15 }));
      const t = g.appendChild(no('text', { x: p.x, y: p.y, 'text-anchor': 'middle', 'dominant-baseline': 'central' }));
      t.textContent = p.nome;
      const w = (t.getComputedTextLength() || p.nome.length * 7.5) + 24;
      r.setAttribute('x', p.x - w / 2);
      r.setAttribute('width', w);
      p.el = g;
      const escolher = ev => { ev.stopPropagation(); focar(p); };
      g.addEventListener('click', escolher);
      g.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); escolher(ev); } });
    });

    function mostrarNota(p, meus) {
      nota.innerHTML = '';
      if (!p) { nota.textContent = 'Toque num personagem para ver os fios dele.'; return; }
      const titulo = nota.appendChild(document.createElement('strong'));
      titulo.textContent = p.nome;
      nota.appendChild(document.createElement('span')).textContent = ` · ${p.lado}`;
      nota.appendChild(document.createElement('p')).textContent = p.texto;
      if (p.pagina) {
        const ir = nota.appendChild(document.createElement('p')).appendChild(document.createElement('a'));
        ir.href = p.pagina;   // o link já vem pronto, relativo à página da Teia
        ir.className = 'fj-teia-ir';
        ir.textContent = `Abrir a página de ${p.nome} →`;
      }
      const lista = nota.appendChild(document.createElement('ul'));
      meus.forEach(f => {
        const li = lista.appendChild(document.createElement('li'));
        li.className = `fj-teia-item-${lado(f.tipo)}`;
        const outro = f.de === p.nome ? f.para : f.de;
        li.appendChild(document.createElement('strong')).textContent = outro;
        li.appendChild(document.createTextNode(`: ${f.texto}`));
      });
    }

    function focar(p) {
      const perto = new Set(p ? [p.nome] : Object.keys(P));
      const meus = [];
      linhas.forEach(f => {
        const ligado = !p || f.de === p.nome || f.para === p.nome;
        f.el.classList.toggle('fj-teia-apagado', !ligado);
        if (p && ligado) { meus.push(f); perto.add(f.de); perto.add(f.para); }
      });
      Object.values(P).forEach(q => {
        q.el.classList.toggle('fj-teia-apagado', !perto.has(q.nome));
        q.el.classList.toggle('fj-teia-escolhido', q === p);
      });
      mostrarNota(p, meus);
    }

    svg.addEventListener('click', () => focar(null));
    mostrarNota(null);
  }

  /* O Relógio do Fim: um relógio de 12 marcas, um relógio de 4 passos por lugar,
     eventos que o grupo parou e quem tomou o castelo. O estado fica neste navegador;
     o código de "Levar para outro aparelho" copia tudo. */
  const ESTADO_RELOGIO = 'fj-relogio-aethelgard';

  function arco(cx, cy, R, r, a0, a1) {
    const p = (raio, a) => [cx + raio * Math.cos(a), cy + raio * Math.sin(a)].map(v => v.toFixed(2)).join(' ');
    const grande = a1 - a0 > Math.PI ? 1 : 0;
    if (r <= 0) return `M ${cx} ${cy} L ${p(R, a0)} A ${R} ${R} 0 ${grande} 1 ${p(R, a1)} Z`;
    return `M ${p(R, a0)} A ${R} ${R} 0 ${grande} 1 ${p(R, a1)} L ${p(r, a1)} A ${r} ${r} 0 ${grande} 0 ${p(r, a0)} Z`;
  }

  function desenharRelogio(caixa, conteudo) {
    const dados = JSON.parse(caixa.dataset.relogio);
    const no = (tag, attrs) => {
      const e = document.createElementNS(SVG, tag);
      for (const k in attrs) e.setAttribute(k, attrs[k]);
      return e;
    };
    const VAZIO = () => ({ marca: 0, parados: {}, tomou: null, lugares: {} });
    let estado = VAZIO();
    try { Object.assign(estado, JSON.parse(localStorage.getItem(ESTADO_RELOGIO)) || {}); } catch (e) { /* nada */ }
    estado.lugares = estado.lugares || {};
    const guardar = () => { try { localStorage.setItem(ESTADO_RELOGIO, JSON.stringify(estado)); } catch (e) { /* nada */ } };
    const eraDe = n => dados.eras.findIndex(e => n >= e.de && n <= e.ate);

    caixa.innerHTML = `
      <div class="fj-rel-topo">
        <div class="fj-rel-anel"></div>
        <div class="fj-rel-info">
          <p class="fj-rel-marca-atual"></p>
          <p class="fj-rel-era"></p>
          <p class="fj-rel-botoes">
            <button type="button" class="md-button fj-rel-voltar">− Voltar</button>
            <button type="button" class="md-button md-button--primary fj-rel-avancar">Avançar +</button>
          </p>
          <p class="fj-rel-ir"></p>
        </div>
      </div>
      <p class="fj-rel-dica">O relógio grande só anda quando você marca, num marco grande. Toque numa marca para ir direto a ela. Embaixo, toque em <em>Parar</em> num evento que o grupo impediu, e, na Era 4, em <em>Foi este</em> no dono do castelo.</p>
      <h3 class="fj-rel-titulo">Relógios dos lugares</h3>
      <p class="fj-rel-dica">Cada lugar anda sozinho: quando acontecer um marco ali, toque em <em>Avançar</em> no cartão dele. O relógio grande também empurra: na marca N, os passos marcados até N acontecem. Toque num passo se o grupo o impediu (ele fica riscado); toque de novo para desfazer.</p>
      <div class="fj-rel-lugares"></div>
      <details class="fj-rel-guardar">
        <summary>Levar para outro aparelho</summary>
        <p>O relógio fica guardado só neste navegador. Para usar em outro, copie o código aqui e cole lá.</p>
        <p class="fj-rel-botoes">
          <button type="button" class="md-button fj-rel-copiar">Copiar código</button>
          <button type="button" class="md-button fj-rel-colar">Colar código</button>
          <button type="button" class="md-button fj-rel-zerar">Zerar tudo</button>
        </p>
        <p class="fj-rel-msg" role="status"></p>
      </details>`;

    /* O anel de 12 marcas */
    const svg = no('svg', { viewBox: '0 0 200 200', role: 'group', 'aria-label': 'Relógio do Fim, 12 marcas' });
    caixa.querySelector('.fj-rel-anel').appendChild(svg);
    const fatias = [];
    for (let n = 1; n <= 12; n++) {
      const a0 = -Math.PI / 2 + (n - 1) * Math.PI / 6 + 0.035;
      const a1 = -Math.PI / 2 + n * Math.PI / 6 - 0.035;
      const g = svg.appendChild(no('g', { class: `fj-rel-fatia fj-rel-era-${eraDe(n) + 1}`, tabindex: 0, role: 'button',
        'aria-label': `Marca ${n}` }));
      g.appendChild(no('path', { d: arco(100, 100, 94, 60, a0, a1) }));
      const meio = (a0 + a1) / 2;
      const t = g.appendChild(no('text', { x: 100 + 77 * Math.cos(meio), y: 100 + 77 * Math.sin(meio),
        'text-anchor': 'middle', 'dominant-baseline': 'central' }));
      t.textContent = n;
      const escolher = () => { estado.marca = estado.marca === n ? n - 1 : n; guardar(); atualizar(); };
      g.addEventListener('click', escolher);
      g.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); escolher(); } });
      fatias.push(g);
    }
    const centro = svg.appendChild(no('text', { x: 100, y: 94, class: 'fj-rel-centro', 'text-anchor': 'middle', 'dominant-baseline': 'central' }));
    const centroMes = svg.appendChild(no('text', { x: 100, y: 120, class: 'fj-rel-centro-mes', 'text-anchor': 'middle', 'dominant-baseline': 'central' }));

    caixa.querySelector('.fj-rel-voltar').addEventListener('click', () => { estado.marca = Math.max(0, estado.marca - 1); guardar(); atualizar(); });
    caixa.querySelector('.fj-rel-avancar').addEventListener('click', () => { estado.marca = Math.min(12, estado.marca + 1); guardar(); atualizar(); });

    /* Os eventos de cada marca, no texto embaixo */
    const marcas = {};   // n -> [elementos da marca]
    const eventos = [];
    conteudo.querySelectorAll('p > strong:first-child').forEach(forte => {
      const m = forte.textContent.match(/^(?:Marca (\d+)|Em qualquer fim, na marca (\d+))/);
      if (!m) return;
      const n = Number(m[1] || m[2]);
      const p = forte.parentElement;
      p.classList.add('fj-rel-marca');
      if (m[1]) p.id = `marca-${n}`;
      (marcas[n] = marcas[n] || []).push(p);
      const lista = p.nextElementSibling;
      if (lista && lista.tagName === 'UL') {
        lista.querySelectorAll(':scope > li').forEach(li => {
          const nome = (li.querySelector('strong') || li).textContent.replace(/\.$/, '').trim();
          const botao = document.createElement('button');
          botao.type = 'button';
          botao.className = 'fj-rel-parar';
          li.appendChild(botao);
          botao.addEventListener('click', () => {
            if (estado.parados[nome]) delete estado.parados[nome]; else estado.parados[nome] = true;
            guardar(); atualizar();
          });
          li.classList.add('fj-rel-evento');
          eventos.push({ n, nome, li, botao });
          marcas[n].push(li);
        });
      }
    });

    /* Quem tomou o castelo: os blocos "#### Se … tomou", cada um com um botão */
    const linhasTomou = [];
    conteudo.querySelectorAll('h4').forEach(h4 => {
      const m = h4.textContent.trim().match(/^Se (.+) tomou$/);
      if (!m) return;
      const nome = m[1];
      const bloco = document.createElement('div');
      bloco.className = 'fj-rel-dono';
      h4.before(bloco);
      const lista = h4.nextElementSibling;
      bloco.appendChild(h4);
      if (lista && lista.tagName === 'UL') bloco.appendChild(lista);
      const botao = document.createElement('button');
      botao.type = 'button';
      botao.className = 'fj-rel-parar';
      h4.appendChild(botao);
      botao.addEventListener('click', () => { estado.tomou = estado.tomou === nome ? null : nome; guardar(); atualizar(); });
      linhasTomou.push({ nome, tr: bloco, botao });
    });

    /* Um relógio de 4 passos por lugar */
    const cartoes = dados.lugares.map(l => {
      const art = caixa.querySelector('.fj-rel-lugares').appendChild(document.createElement('article'));
      art.className = 'fj-rel-lugar';
      const topo = art.appendChild(document.createElement('div'));
      topo.className = 'fj-rel-lugar-topo';
      const mini = no('svg', { viewBox: '0 0 50 50', 'aria-hidden': 'true' });
      topo.appendChild(mini);
      const q = Math.max(l.passos.length, 1), fatia = 2 * Math.PI / q;
      const pedacos = l.passos.map((_, i) => mini.appendChild(no('path', {
        d: arco(25, 25, 22, 0, -Math.PI / 2 + i * fatia + 0.06, -Math.PI / 2 + (i + 1) * fatia - 0.06)
      })));
      const titulo = topo.appendChild(document.createElement('a'));
      titulo.href = l.href || `../${l.parte}/`;
      titulo.textContent = l.nome;
      const botoes = art.appendChild(document.createElement('p'));
      botoes.className = 'fj-rel-botoes fj-rel-lugar-botoes';
      botoes.innerHTML = '<button type="button" class="md-button fj-rel-voltar">−</button>' +
        '<button type="button" class="md-button md-button--primary fj-rel-avancar">Avançar +</button>';
      const lista = art.appendChild(document.createElement('ol'));
      const itens = l.passos.map((passo, i) => {
        const li = lista.appendChild(document.createElement('li'));
        li.tabIndex = 0;
        li.setAttribute('role', 'button');
        const quando = li.appendChild(document.createElement('span'));
        quando.className = 'fj-rel-quando';
        quando.textContent = passo.marca ? `Até a marca ${passo.marca}` + (passo.dono ? `, se ${passo.dono} tomou` : '') : '';
        li.appendChild(document.createTextNode(passo.texto));
        const chave = `${l.parte}:${i}`;
        const escolher = () => {
          if (estado.parados[chave]) delete estado.parados[chave]; else estado.parados[chave] = true;
          guardar(); atualizar();
        };
        li.addEventListener('click', escolher);
        li.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); escolher(); } });
        return li;
      });
      const c = { l, art, pedacos, itens, menos: botoes.firstChild, mais: botoes.lastChild };
      c.mais.addEventListener('click', () => {
        const i = l.passos.findIndex((_, k) => !estadoPasso(l, k).feito && !estadoPasso(l, k).fora);
        if (i < 0) return;
        estado.lugares[l.parte] = i + 1;
        guardar(); atualizar();
      });
      c.menos.addEventListener('click', () => {
        let j = (estado.lugares[l.parte] || 0) - 1;
        while (j >= 0 && (estadoPasso(l, j).peloGrande || estadoPasso(l, j).fora)) j--;
        estado.lugares[l.parte] = Math.max(0, j);
        guardar(); atualizar();
      });
      return c;
    });

    /* Um passo acontece se você avançou o lugar até ele, ou se o relógio grande chegou na marca dele */
    function estadoPasso(l, i) {
      const passo = l.passos[i];
      const parado = !!estado.parados[`${l.parte}:${i}`];
      const outroDono = !!passo.dono && !!estado.tomou && estado.tomou !== passo.dono;
      const donoOk = !passo.dono || estado.tomou === passo.dono;
      const peloGrande = !!passo.marca && passo.marca <= estado.marca && donoOk;
      const naMao = i < (estado.lugares[l.parte] || 0) && donoOk;
      const fora = parado || outroDono;
      return { parado, outroDono, peloGrande, fora, feito: (peloGrande || naMao) && !fora };
    }

    function atualizar() {
      const n = estado.marca;
      fatias.forEach((g, i) => {
        g.classList.toggle('fj-rel-cheia', i < n);
        g.classList.toggle('fj-rel-ultima', i === n - 1);
      });
      centro.textContent = n ? `Marca ${n}` : 'Início';
      centroMes.textContent = n ? `de 12` : 'nada marcado';
      const era = n ? dados.eras[eraDe(n)] : null;
      caixa.querySelector('.fj-rel-marca-atual').textContent = n ? `Marca ${n} de 12` : 'Nenhuma marca ainda';
      caixa.querySelector('.fj-rel-era').textContent = era ? `Era ${eraDe(n) + 1}: ${era.nome}` :
        'Marque quando o mundo deve andar.';
      const proxima = Math.min(12, n + 1);
      const ir = caixa.querySelector('.fj-rel-ir');
      ir.innerHTML = '';
      if (n < 12) {
        const a = ir.appendChild(document.createElement('a'));
        a.href = `#marca-${proxima}`;
        a.textContent = `O que vem na marca ${proxima} ↓`;
      }
      caixa.querySelector('.fj-rel-voltar').disabled = n === 0;
      caixa.querySelector('.fj-rel-avancar').disabled = n === 12;
      Object.entries(marcas).forEach(([k, els]) => els.forEach(el => {
        el.classList.toggle('fj-rel-passou', Number(k) < n);
        el.classList.toggle('fj-rel-agora', Number(k) === n);
      }));
      eventos.forEach(ev => {
        const parado = !!estado.parados[ev.nome];
        ev.li.classList.toggle('fj-rel-parado', parado);
        ev.botao.textContent = parado ? 'Parado ✓' : 'Parar';
        ev.botao.setAttribute('aria-pressed', parado);
      });
      linhasTomou.forEach(({ nome, tr, botao }) => {
        const este = estado.tomou === nome;
        tr.classList.toggle('fj-rel-escolhida', este);
        tr.classList.toggle('fj-rel-apagada', !!estado.tomou && !este);
        botao.textContent = este ? 'Foi este ✓' : 'Foi este';
        botao.setAttribute('aria-pressed', este);
      });
      cartoes.forEach(({ l, art, pedacos, itens, menos, mais }) => {
        let proximo = -1, feitos = 0, naMao = false;
        l.passos.forEach((passo, i) => {
          const { parado, outroDono, feito, peloGrande } = estadoPasso(l, i);
          if (feito && !peloGrande) naMao = true;
          if (feito) feitos++;
          if (!feito && !parado && !outroDono && proximo < 0) proximo = i;
          const li = itens[i];
          li.classList.toggle('fj-rel-feito', feito);
          li.classList.toggle('fj-rel-parado', parado);
          li.classList.toggle('fj-rel-descartado', outroDono && !parado);
          pedacos[i].classList.toggle('fj-rel-cheia', feito);
          pedacos[i].classList.toggle('fj-rel-riscada', parado || outroDono);
        });
        itens.forEach((li, i) => li.classList.toggle('fj-rel-proximo', i === proximo));
        art.classList.toggle('fj-rel-fim', feitos === l.passos.length);
        mais.disabled = proximo < 0;
        menos.disabled = !naMao;
      });
    }

    const msg = caixa.querySelector('.fj-rel-msg');
    caixa.querySelector('.fj-rel-copiar').addEventListener('click', async () => {
      const codigo = btoa(unescape(encodeURIComponent(JSON.stringify(estado))));
      try { await navigator.clipboard.writeText(codigo); msg.textContent = 'Código copiado.'; }
      catch (e) { window.prompt('Copie o código:', codigo); }
    });
    caixa.querySelector('.fj-rel-colar').addEventListener('click', () => {
      const codigo = window.prompt('Cole o código do outro aparelho:');
      if (!codigo) return;
      try {
        estado = Object.assign(VAZIO(), JSON.parse(decodeURIComponent(escape(atob(codigo.trim())))));
        estado.lugares = estado.lugares || {};
        guardar(); atualizar(); msg.textContent = 'Relógio carregado.';
      } catch (e) { msg.textContent = 'Esse código não funcionou.'; }
    });
    caixa.querySelector('.fj-rel-zerar').addEventListener('click', () => {
      if (!window.confirm('Zerar o relógio, os eventos parados e os relógios dos lugares?')) return;
      estado = VAZIO();
      guardar(); atualizar(); msg.textContent = 'Zerado.';
    });
    atualizar();
  }

  /* Índice da página: o conteúdo só existe depois de decifrado, então o MkDocs não
     consegue montar o índice da direita. Montamos aqui, com os ## e ### do conteúdo,
     no mesmo lugar e com as mesmas classes do Material; em tela estreita, vira uma
     caixa "Nesta página" no topo. */
  function montarIndice(conteudo) {
    const titulos = [...conteudo.querySelectorAll('h2, h3')].filter(h => !h.closest('.fj-relogio'));
    if (titulos.length < 2) return;
    const usados = new Set([...document.querySelectorAll('[id]')].map(e => e.id));
    titulos.forEach(h => {
      if (h.id) return;
      const base = h.textContent.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
        .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'secao';
      let id = base, k = 2;
      while (usados.has(id)) id = `${base}-${k++}`;
      usados.add(id);
      h.id = id;
    });
    const lista = () => {
      const ul = document.createElement('ul');
      ul.className = 'md-nav__list';
      let atual = null;
      titulos.forEach(h => {
        const li = document.createElement('li');
        li.className = 'md-nav__item';
        const a = li.appendChild(document.createElement('a'));
        a.className = 'md-nav__link';
        a.href = `#${h.id}`;
        a.appendChild(document.createElement('span')).className = 'md-ellipsis';
        a.firstChild.textContent = h.textContent;
        if (h.tagName === 'H3' && atual) {
          let sub = atual.querySelector(':scope > nav > ul');
          if (!sub) {
            const nav = atual.appendChild(document.createElement('nav'));
            nav.className = 'md-nav';
            sub = nav.appendChild(document.createElement('ul'));
            sub.className = 'md-nav__list';
          }
          sub.appendChild(li);
        } else {
          ul.appendChild(li);
          atual = li;
        }
      });
      return ul;
    };
    const lateral = document.querySelector('.md-sidebar--secondary .md-nav--secondary');
    const links = [];
    if (lateral) {
      lateral.innerHTML = '<label class="md-nav__title" for="__toc"><span class="md-nav__icon md-icon"></span>Índice</label>';
      lateral.appendChild(lista());
      links.push(...lateral.querySelectorAll('a'));
    }
    const movel = document.createElement('details');
    movel.className = 'fj-indice-movel';
    movel.innerHTML = '<summary>Nesta página</summary>';
    movel.appendChild(lista());
    movel.addEventListener('click', ev => { if (ev.target.closest('a')) movel.open = false; });
    conteudo.prepend(movel);
    /* destaca no índice a seção que está na tela */
    const marcar = () => {
      let ativo = titulos[0];
      titulos.forEach(h => { if (h.getBoundingClientRect().top < 170) ativo = h; });
      links.forEach(a => a.classList.toggle('md-nav__link--active', a.getAttribute('href') === `#${ativo.id}`));
    };
    window.addEventListener('scroll', marcar, { passive: true });
    marcar();
    if (location.hash) {
      const alvo = document.getElementById(decodeURIComponent(location.hash.slice(1)));
      if (alvo) alvo.scrollIntoView();
    }
  }

  /* Personagens: a galeria do índice (cartões, filtros e painel com o resumo) e, na página
     de cada um, o botão "Trocar personagem" e o anterior/próximo. Os dados (com as miniaturas)
     vêm no índice cifrado; as páginas de cada um decifram o índice para lê-los.
     Visual emprestado da galeria de classes (forja.css). */
  const escHtml = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const semAcento = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();

  function abrirJanela(d) {
    if (!d.open) { d.showModal(); document.documentElement.classList.add('fj-sem-rolagem'); }
  }
  function prepararJanela(d) {
    d.addEventListener('close', () => {
      if (!document.querySelector('dialog[open]')) document.documentElement.classList.remove('fj-sem-rolagem');
    });
    d.addEventListener('click', ev => { if (ev.target === d) d.close(); });
  }

  function galeriaNpcs(dados, prefixo, atual, aoEscolher) {
    const lados = [...new Map(dados.map(d => [d.ls, d.lado])).entries()];
    const sem = dados.filter(d => !d.foto).length;
    const g = document.createElement('div');
    g.className = 'fj-galeria fj-npc-galeria-pronta';
    g.innerHTML = `
      <div class="fj-galeria-barra">
        <div class="fj-chips fj-npc-lados" role="group" aria-label="Lado">${lados.map(([ls, lado]) =>
          `<button type="button" class="fj-chip fj-teia-lado-${ls}" data-lado="${ls}" aria-pressed="false"><i aria-hidden="true"></i>${escHtml(lado)}</button>`).join('')}
        </div>
        ${sem ? `<button type="button" class="fj-chip fj-npc-semfoto" aria-pressed="false" title="Quem ainda precisa de retrato">Sem retrato (${sem})</button>` : ''}
        <input type="search" class="fj-busca" placeholder="Procurar nome ou papel…" aria-label="Procurar personagem">
      </div>
      <div class="fj-classes fj-npc-grade">${dados.map(d => `
        <a class="fj-classe fj-npc-cartao fj-teia-lado-${d.ls}${d.slug === atual ? ' fj-classe-atual' : ''}" href="${prefixo}${d.slug}/"
           data-slug="${d.slug}" data-lado="${d.ls}" data-foto="${d.foto ? 1 : 0}"
           data-busca="${escHtml(semAcento(d.nome + ' ' + (d.chave || '') + ' ' + d.lado + ' ' + d.nota))}"${d.slug === atual ? ' aria-current="page"' : ''}>
          <span class="fj-npc-cartao-lado">${escHtml(d.lado)}</span>
          <span class="fj-classe-arte" aria-hidden="true">${d.fig}</span>
          <span class="fj-classe-nome">${escHtml(d.nome)}</span>
          <span class="fj-classe-info">${escHtml(d.nota)}</span>
        </a>`).join('')}
      </div>
      <p class="fj-galeria-vazia" hidden>Ninguém com esse filtro.</p>`;
    const cartoes = [...g.querySelectorAll('.fj-npc-cartao')];
    const busca = g.querySelector('.fj-busca');
    const semFoto = g.querySelector('.fj-npc-semfoto');
    const filtro = { lados: [], semFoto: false, texto: '' };
    function filtrar() {
      let n = 0;
      cartoes.forEach(el => {
        const ok = (!filtro.lados.length || filtro.lados.includes(el.dataset.lado)) &&
          (!filtro.semFoto || el.dataset.foto === '0') &&
          (!filtro.texto || el.dataset.busca.includes(filtro.texto));
        el.hidden = !ok;
        if (ok) n++;
      });
      g.querySelector('.fj-galeria-vazia').hidden = n > 0;
    }
    g.querySelectorAll('.fj-npc-lados .fj-chip').forEach(b => b.addEventListener('click', () => {
      b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
      filtro.lados = [...g.querySelectorAll('.fj-npc-lados .fj-chip[aria-pressed="true"]')].map(x => x.dataset.lado);
      filtrar();
    }));
    if (semFoto) semFoto.addEventListener('click', () => {
      filtro.semFoto = semFoto.getAttribute('aria-pressed') !== 'true';
      semFoto.setAttribute('aria-pressed', filtro.semFoto ? 'true' : 'false');
      filtrar();
    });
    busca.addEventListener('input', () => { filtro.texto = semAcento(busca.value.trim()); filtrar(); });
    if (aoEscolher) cartoes.forEach(el => el.addEventListener('click', ev => {
      // Ctrl/Cmd/Shift-clique ou botão do meio: abre a página, como um link
      if (ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button !== 0) return;
      ev.preventDefault();
      aoEscolher(el.dataset.slug);
    }));
    return { el: g, visiveis: () => cartoes.filter(el => !el.hidden), cartao: s => cartoes.find(el => el.dataset.slug === s) };
  }

  function painelNpcs(dados, galeria) {
    const porSlug = Object.fromEntries(dados.map(d => [d.slug, d]));
    const painel = document.createElement('dialog');
    painel.className = 'fj-painel fj-npc-dialogo';
    painel.setAttribute('aria-labelledby', 'fj-painel-nome');
    document.body.appendChild(painel);
    prepararJanela(painel);
    let atual = null;
    const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`;

    function abrir(s) {
      const d = porSlug[s];
      if (!d) return;
      atual = s;
      painel.innerHTML = `
        <div class="fj-painel-folha md-typeset">
          <div class="fj-painel-topo">
            <button type="button" class="fj-painel-btn" data-ir="-1" aria-label="Personagem anterior">&#8249;</button>
            <button type="button" class="fj-painel-btn" data-ir="1" aria-label="Próximo personagem">&#8250;</button>
            <button type="button" class="fj-painel-btn fj-painel-fechar" aria-label="Fechar">&#215;</button>
          </div>
          <div class="fj-painel-corpo">
            <div class="fj-painel-arte fj-npc-painel-arte">${d.fig}</div>
            <div class="fj-painel-texto">
              <span class="fj-npc-chip fj-teia-lado-${d.ls}">${escHtml(d.lado)}</span>
              <h2 id="fj-painel-nome">${escHtml(d.nome)}</h2>
              <p class="epigrafe">${escHtml(d.nota)}</p>
              ${d.resumo || '<p><em>Ainda sem resumo.</em></p>'}
              <p class="fj-npc-conta">${plural(d.lacos, 'laço', 'laços')} · ${plural(d.trechos, 'trecho', 'trechos')} no mundo e nas notas</p>
              <a class="md-button md-button--primary fj-painel-abrir" href="${d.slug}/">Abrir a página &#8594;</a>
            </div>
          </div>
        </div>`;
      abrirJanela(painel);
      painel.querySelector('.fj-painel-folha').scrollTop = 0;
      painel.querySelector('.fj-painel-fechar').focus({ preventScroll: true });
    }

    function ir(passo) {
      const vis = galeria.visiveis();
      if (!vis.length) return;
      const i = vis.findIndex(el => el.dataset.slug === atual);
      abrir(vis[(i + passo + vis.length) % vis.length].dataset.slug);
    }

    painel.addEventListener('click', ev => {
      const b = ev.target.closest('[data-ir]');
      if (b) return ir(parseInt(b.dataset.ir, 10));
      if (ev.target.closest('.fj-painel-fechar')) return painel.close();
      // nome de outro personagem no resumo: abre o resumo dele aqui mesmo
      const nome = ev.target.closest('a.fj-npc');
      if (nome && porSlug[nome.dataset.npc] && !ev.ctrlKey && !ev.metaKey) {
        ev.preventDefault();
        abrir(nome.dataset.npc);
      }
    });
    painel.addEventListener('keydown', ev => {
      if (ev.key === 'ArrowLeft') { ev.preventDefault(); ir(-1); }
      if (ev.key === 'ArrowRight') { ev.preventDefault(); ir(1); }
    });
    // no celular: arrastar para o lado passa de personagem
    let toque = null;
    painel.addEventListener('touchstart', ev => { toque = ev.touches[0]; }, { passive: true });
    painel.addEventListener('touchend', ev => {
      if (!toque) return;
      const t = ev.changedTouches[0], dx = t.clientX - toque.clientX, dy = t.clientY - toque.clientY;
      toque = null;
      if (Math.abs(dx) > 70 && Math.abs(dx) > 2 * Math.abs(dy)) ir(dx < 0 ? 1 : -1);
    });
    painel.addEventListener('close', () => {
      const el = galeria.cartao(atual);
      if (el) el.focus({ preventScroll: true });
    });
    return abrir;
  }

  function limparNavegacaoNpcs() {
    document.querySelectorAll('.fj-npc-trocar, dialog.fj-npc-dialogo').forEach(el => el.remove());
  }

  function montarIndiceNpcs(conteudo) {
    const caixa = conteudo.querySelector('.fj-npc-galeria');
    const json = conteudo.querySelector('.fj-npc-dados');
    if (!caixa || !json) return;
    const dados = JSON.parse(json.textContent);
    let abrir = null;
    const g = galeriaNpcs(dados, '', null, s => abrir(s));
    abrir = painelNpcs(dados, g);
    caixa.appendChild(g.el);
  }

  async function montarNavegacaoNpc(conteudo, senha, atual) {
    let dados;
    try {
      const t = document.createElement('template');
      t.innerHTML = await decifrar(senha, 'personagens');
      dados = JSON.parse(t.content.querySelector('.fj-npc-dados').textContent);
    } catch (e) { return; }
    const i = dados.findIndex(d => d.slug === atual);
    const h1 = document.querySelector('.md-content__inner h1');
    if (i < 0 || !h1 || !conteudo.isConnected) return;

    const botao = document.createElement('button');
    botao.type = 'button';
    botao.className = 'fj-trocar fj-npc-trocar';
    botao.setAttribute('aria-haspopup', 'dialog');
    botao.innerHTML = '<span class="fj-trocar-icone" aria-hidden="true"></span> Trocar personagem';
    const seletor = document.createElement('dialog');
    seletor.className = 'fj-seletor fj-npc-dialogo';
    seletor.setAttribute('aria-label', 'Escolha um personagem');
    seletor.innerHTML = `<div class="fj-seletor-folha md-typeset"><div class="fj-seletor-topo">
      <span class="fj-seletor-titulo">Personagens</span>
      <button type="button" class="fj-painel-btn fj-seletor-fechar" aria-label="Fechar">&#215;</button></div></div>`;
    seletor.firstElementChild.appendChild(galeriaNpcs(dados, '../', atual, null).el);
    document.body.appendChild(seletor);
    prepararJanela(seletor);
    h1.parentNode.insertBefore(botao, h1);
    botao.addEventListener('click', () => {
      abrirJanela(seletor);
      const eu = seletor.querySelector('.fj-classe-atual');
      if (eu) { eu.scrollIntoView({ block: 'center' }); eu.focus({ preventScroll: true }); }
    });
    seletor.querySelector('.fj-seletor-fechar').addEventListener('click', () => seletor.close());

    const n = dados.length;
    const vizinho = (d, rotulo, lado) => `<a class="fj-vizinha fj-vizinha-${lado}" href="../${d.slug}/">
      <span class="fj-npc-mini fj-teia-lado-${d.ls}" aria-hidden="true">${d.fig}</span>
      <span><small>${rotulo}</small>${escHtml(d.nome)}</span></a>`;
    const nav = document.createElement('nav');
    nav.className = 'fj-vizinhas';
    nav.setAttribute('aria-label', 'Outros personagens');
    nav.innerHTML = vizinho(dados[(i - 1 + n) % n], '&#8592; Anterior', 'ant') + vizinho(dados[(i + 1) % n], 'Próximo &#8594;', 'prox');
    conteudo.appendChild(nav);
  }

  // Visor em tela cheia para mapas e imagens: pinça, roda do mouse e toque duplo ampliam,
  // arrastar move; fecha no ✕, no Esc ou no voltar do celular.
  function abrirVisor(img) {
    if (!img.naturalWidth) return;
    const visor = document.createElement('div');
    visor.className = 'fj-visor';
    visor.setAttribute('role', 'dialog');
    visor.setAttribute('aria-modal', 'true');
    visor.setAttribute('aria-label', img.alt || 'Imagem ampliada');
    visor.innerHTML = '<img class="fj-visor-img" alt="" draggable="false">' +
      '<div class="fj-visor-botoes">' +
      '<button type="button" data-acao="menos" aria-label="Diminuir">−</button>' +
      '<button type="button" data-acao="caber" aria-label="Mostrar inteira">⤢</button>' +
      '<button type="button" data-acao="mais" aria-label="Aumentar">+</button>' +
      '<button type="button" data-acao="fechar" aria-label="Fechar">✕</button></div>';
    const foto = visor.querySelector('img');
    foto.src = img.currentSrc || img.src;
    foto.alt = img.alt;
    const nw = img.naturalWidth, nh = img.naturalHeight;
    foto.style.width = nw + 'px';
    foto.style.height = nh + 'px';
    document.body.appendChild(visor);
    document.documentElement.classList.add('fj-visor-aberto');
    const voltarFoco = document.activeElement;

    let s = 1, x = 0, y = 0, sCaber = 1, sMax = 2;
    const W = () => visor.clientWidth, H = () => visor.clientHeight;
    function aplicar() {
      const iw = nw * s, ih = nh * s;
      x = iw <= W() ? (W() - iw) / 2 : Math.min(0, Math.max(W() - iw, x));
      y = ih <= H() ? (H() - ih) / 2 : Math.min(0, Math.max(H() - ih, y));
      foto.style.transform = `translate(${x}px, ${y}px) scale(${s})`;
    }
    function caber() {
      sCaber = Math.min(W() / nw, H() / nh) * 0.97;
      sMax = Math.max(1.5, sCaber * 3);
      s = sCaber;
      aplicar();
    }
    function zoom(fator, cx, cy) {
      const ns = Math.min(sMax, Math.max(sCaber, s * fator));
      x = cx - (cx - x) * ns / s;
      y = cy - (cy - y) * ns / s;
      s = ns;
      aplicar();
    }
    caber();

    const dedos = new Map();
    let pinca = null, toque = null, ultimoToque = null;
    visor.addEventListener('pointerdown', ev => {
      if (ev.target.closest('button')) return;
      visor.setPointerCapture(ev.pointerId);
      dedos.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
      toque = dedos.size === 1 ? { x: ev.clientX, y: ev.clientY, t: Date.now(), moveu: false } : null;
      pinca = null;
    });
    visor.addEventListener('pointermove', ev => {
      const antes = dedos.get(ev.pointerId);
      if (!antes) return;
      const agora = { x: ev.clientX, y: ev.clientY };
      dedos.set(ev.pointerId, agora);
      if (toque && Math.hypot(agora.x - toque.x, agora.y - toque.y) > 8) toque.moveu = true;
      if (dedos.size === 1) {
        x += agora.x - antes.x;
        y += agora.y - antes.y;
        aplicar();
      } else if (dedos.size === 2) {
        const [a, b] = [...dedos.values()];
        const d = Math.hypot(a.x - b.x, a.y - b.y), m = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
        if (pinca) {
          x += m.x - pinca.m.x;
          y += m.y - pinca.m.y;
          zoom(d / pinca.d, m.x, m.y);
        }
        pinca = { d, m };
      }
    });
    function soltar(ev) {
      if (!dedos.delete(ev.pointerId)) return;
      pinca = null;
      if (toque && !toque.moveu && Date.now() - toque.t < 300) {
        if (ultimoToque && Date.now() - ultimoToque.t < 350 &&
            Math.hypot(ev.clientX - ultimoToque.x, ev.clientY - ultimoToque.y) < 30) {
          if (s > sCaber * 1.05) caber(); else zoom(3, ev.clientX, ev.clientY);
          ultimoToque = null;
        } else {
          ultimoToque = { x: ev.clientX, y: ev.clientY, t: Date.now() };
        }
      }
      toque = null;
    }
    visor.addEventListener('pointerup', soltar);
    visor.addEventListener('pointercancel', soltar);
    visor.addEventListener('wheel', ev => {
      ev.preventDefault();
      zoom(Math.exp(-ev.deltaY * 0.0015), ev.clientX, ev.clientY);
    }, { passive: false });

    function aoRedimensionar() {
      const estavaInteira = s <= sCaber * 1.01;
      sCaber = Math.min(W() / nw, H() / nh) * 0.97;
      sMax = Math.max(1.5, sCaber * 3);
      if (estavaInteira) caber(); else { s = Math.max(s, sCaber); aplicar(); }
    }
    function teclas(ev) {
      if (ev.key === 'Escape') fechar();
      else if (ev.key === '+' || ev.key === '=') zoom(1.4, W() / 2, H() / 2);
      else if (ev.key === '-') zoom(1 / 1.4, W() / 2, H() / 2);
    }
    let aberto = true;
    function desmontar() {
      if (!aberto) return;
      aberto = false;
      visor.remove();
      document.documentElement.classList.remove('fj-visor-aberto');
      window.removeEventListener('resize', aoRedimensionar);
      window.removeEventListener('keydown', teclas);
      window.removeEventListener('popstate', desmontar);
      if (voltarFoco && voltarFoco.focus) voltarFoco.focus();
    }
    function fechar() {
      if (history.state && history.state.fjVisor) history.back(); else desmontar();
    }
    history.pushState({ fjVisor: true }, '');   // o voltar do celular fecha o visor, não sai da página
    window.addEventListener('popstate', desmontar);
    window.addEventListener('resize', aoRedimensionar);
    window.addEventListener('keydown', teclas);
    visor.querySelector('.fj-visor-botoes').addEventListener('click', ev => {
      const b = ev.target.closest('button');
      if (!b) return;
      const acao = b.dataset.acao;
      if (acao === 'fechar') fechar();
      else if (acao === 'caber') caber();
      else zoom(acao === 'mais' ? 1.6 : 1 / 1.6, W() / 2, H() / 2);
    });
    visor.querySelector('[data-acao="fechar"]').focus();
  }

  function iniciar() {
    const raiz = document.getElementById('fj-area-mestre');
    if (!raiz) return;
    const parte = raiz.dataset.parte || 'index';

    async function abrir() {
      try {
        mostrarConteudo(await decifrar(null, parte));
      } catch (e) {
        raiz.innerHTML = '<p>Não achei o conteúdo da área.</p>';
      }
    }

    function mostrarConteudo(html) {
      const pdf = raiz.dataset.pdf;
      raiz.innerHTML = (pdf ? `<p class="fj-baixar-linha"><button type="button" class="md-button md-button--primary fj-baixar">Abrir para imprimir</button>
          <span class="fj-baixar-msg" role="status"></span></p>` : '') +
        `<div class="fj-area-conteudo">${html}</div>`;
      raiz.querySelectorAll('.fj-teia').forEach(desenharTeia);
      raiz.querySelectorAll('.fj-relogio').forEach(c => desenharRelogio(c, raiz.querySelector('.fj-area-conteudo')));
      if (pdf) {
        const botao = raiz.querySelector('.fj-baixar');
        const msg = raiz.querySelector('.fj-baixar-msg');
        let aberto = null;
        botao.addEventListener('click', async () => {
          // abre a aba já no clique (senão o navegador bloqueia) e põe o PDF nela quando estiver pronto
          const aba = window.open('', '_blank');
          if (aba) aba.document.title = 'Abrindo o PDF…';
          msg.textContent = 'Abrindo…';
          try {
            if (!aberto) {
              const bytes = await decifrarBytes(null, pdf);
              aberto = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }));
            }
            if (aba) aba.location.href = aberto;
            else window.location.href = aberto;
            msg.textContent = '';
          } catch (e) {
            if (aba) aba.close();
            msg.textContent = 'Não consegui abrir o PDF.';
          }
        });
      }
      raiz.querySelectorAll('.fj-area-conteudo table').forEach(tab => {
        const rolo = document.createElement('div');
        rolo.className = 'md-typeset__scrollwrap';
        const caixa = document.createElement('div');
        caixa.className = 'md-typeset__table';
        tab.replaceWith(rolo);
        rolo.appendChild(caixa);
        caixa.appendChild(tab);
      });
      raiz.querySelectorAll('.fj-area-conteudo img:not(.fj-retrato-mestre):not(.fj-arte-mapa):not(.fj-sem-ampliar)').forEach(img => {
        const caixa = document.createElement('button');
        caixa.type = 'button';
        caixa.className = 'fj-zoom';
        caixa.setAttribute('aria-label', 'Ampliar: ' + (img.alt || 'imagem'));
        img.replaceWith(caixa);
        caixa.appendChild(img);
        const dica = document.createElement('span');
        dica.className = 'fj-zoom-dica';
        dica.setAttribute('aria-hidden', 'true');
        dica.textContent = '⤢ Ampliar';
        caixa.appendChild(dica);
        caixa.addEventListener('click', () => abrirVisor(img));
      });
      montarIndice(raiz.querySelector('.fj-area-conteudo'));
      limparNavegacaoNpcs();
      if (parte === 'personagens') montarIndiceNpcs(raiz.querySelector('.fj-area-conteudo'));
      if (parte.startsWith('quem-')) montarNavegacaoNpc(raiz.querySelector('.fj-area-conteudo'), null, parte.slice(5));
      montarImpressaoNpc(raiz.querySelector('.fj-area-conteudo'));
    }

    raiz.innerHTML = '<p>Abrindo…</p>';
    abrir();
  }

  /* Ficha de papel do personagem importante: area_mestre.py deixa o cartão (meia folha A4) escondido na página.
     O botão copia o cartão para fora do site (body > .fj-impressao-solta), põe o retrato da página,
     diminui a letra até tudo caber no cartão e imprime só ele (CSS em forja.css). */
  function montarImpressaoNpc(conteudo) {
    const botao = conteudo && conteudo.querySelector('.fj-npc-imprimir');
    const molde = conteudo && conteudo.querySelector('.fj-npc-impressao');
    if (!botao || !molde) return;
    botao.addEventListener('click', () => {
      document.querySelectorAll('body > .fj-impressao-solta').forEach((e) => e.remove());
      const folha = document.createElement('div');
      folha.className = 'fj-impressao-solta';
      folha.innerHTML = molde.innerHTML;
      const foto = conteudo.querySelector('img.fj-npc-retrato');
      const alvo = folha.querySelector('img.fj-imp-retrato');
      if (alvo && foto) alvo.src = foto.src;
      else if (alvo) alvo.remove();
      document.body.appendChild(folha);
      const cartao = folha.querySelector('.fj-imp-cartao');
      let corpo = 11.5;   // pontos; desce até caber, sem ficar ilegível
      cartao.style.fontSize = corpo + 'pt';
      while (cartao.scrollHeight > cartao.clientHeight + 1 && corpo > 6) {
        corpo -= 0.25;
        cartao.style.fontSize = corpo + 'pt';
      }
      document.body.classList.add('fj-imprime-npc');
      const limpar = () => {
        document.body.classList.remove('fj-imprime-npc');
        folha.remove();
        window.removeEventListener('afterprint', limpar);
      };
      window.addEventListener('afterprint', limpar);
      window.print();
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();
})();
