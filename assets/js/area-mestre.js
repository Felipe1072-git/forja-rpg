/* Área do Mestre: pede a senha e decifra assets/data/mestre/<parte>.json no navegador.
   O arquivo é gerado por campanhas/aethelgard/area_mestre.py (AES-GCM, chave PBKDF2).
   A senha certa fica guardada neste navegador até o Mestre tocar em "Trancar". */
(function () {
  const PASTA = new URL('../data/mestre/', document.currentScript.src).href;
  const CHAVE = 'fj-area-mestre';

  const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const normalizar = s => s.replace(/\s+/g, '').toLowerCase();

  async function decifrarBytes(senha, arquivo) {
    const resp = await fetch(PASTA + arquivo + '.json', { cache: 'no-cache' });
    if (!resp.ok) throw new Error('sem-arquivo');
    const p = await resp.json();
    const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(normalizar(senha)), 'PBKDF2', false, ['deriveKey']);
    const chave = await crypto.subtle.deriveKey(
      { name: 'PBKDF2', hash: 'SHA-256', salt: b64(p.sal), iterations: p.iter },
      base, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
    return crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(p.iv) }, chave, b64(p.dados));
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
    pontos.forEach(([nome, l, x, y, texto]) => { P[nome] = { nome, lado: l, x, y, texto }; });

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

  function iniciar() {
    const raiz = document.getElementById('fj-area-mestre');
    if (!raiz) return;
    const parte = raiz.dataset.parte || 'index';

    function mostrarForm(msg) {
      raiz.innerHTML = `
        <form class="fj-senha" autocomplete="off">
          <label for="fj-senha-campo">Senha do Mestre</label>
          <div class="fj-senha-linha">
            <input id="fj-senha-campo" type="password" autocomplete="current-password" required>
            <button type="submit" class="md-button">Entrar</button>
          </div>
          <p class="fj-senha-msg" role="status">${msg || ''}</p>
        </form>`;
      const form = raiz.querySelector('form');
      const campo = form.querySelector('input');
      const aviso = form.querySelector('.fj-senha-msg');
      form.addEventListener('submit', async e => {
        e.preventDefault();
        aviso.textContent = 'Abrindo…';
        await abrir(campo.value, true, aviso);
      });
    }

    let senhaAberta = null;

    async function abrir(senha, guardar, aviso) {
      try {
        const html = await decifrar(senha, parte);
        if (guardar) try { localStorage.setItem(CHAVE, senha); } catch (e) { /* navegador sem armazenamento */ }
        senhaAberta = senha;
        mostrarConteudo(html);
      } catch (e) {
        if (!aviso) return mostrarForm('');
        aviso.textContent = e.message === 'sem-arquivo' ? 'Não achei o conteúdo da área.' : 'Senha errada.';
      }
    }

    function mostrarConteudo(html) {
      const pdf = raiz.dataset.pdf;
      raiz.innerHTML = (pdf ? `<p class="fj-baixar-linha"><button type="button" class="md-button fj-baixar">Baixar PDF para imprimir</button>
          <span class="fj-baixar-msg" role="status"></span></p>` : '') +
        `<div class="fj-area-conteudo">${html}</div>
        <p><button type="button" class="md-button fj-trancar">Trancar</button></p>`;
      raiz.querySelectorAll('.fj-teia').forEach(desenharTeia);
      if (pdf) {
        const botao = raiz.querySelector('.fj-baixar');
        const msg = raiz.querySelector('.fj-baixar-msg');
        botao.addEventListener('click', async () => {
          msg.textContent = 'Preparando…';
          try {
            const bytes = await decifrarBytes(senhaAberta, pdf);
            const url = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }));
            const a = document.createElement('a');
            a.href = url;
            a.download = pdf;
            document.body.appendChild(a);
            a.click();
            a.remove();
            setTimeout(() => URL.revokeObjectURL(url), 60000);
            msg.textContent = '';
          } catch (e) {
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
      raiz.querySelectorAll('.fj-area-conteudo img:not(.fj-retrato-mestre)').forEach(img => {
        const caixa = document.createElement('div');
        caixa.className = 'fj-zoom';
        img.replaceWith(caixa);
        caixa.appendChild(img);
        img.addEventListener('click', () => {
          const largo = caixa.classList.toggle('fj-zoom-ativo');
          if (largo) {
            caixa.scrollLeft = (caixa.scrollWidth - caixa.clientWidth) / 2;
            caixa.scrollTop = (caixa.scrollHeight - caixa.clientHeight) / 2;
          }
        });
      });
      raiz.querySelector('.fj-trancar').addEventListener('click', () => {
        try { localStorage.removeItem(CHAVE); } catch (e) { /* nada */ }
        mostrarForm('Trancada.');
      });
    }

    let guardada = null;
    try { guardada = localStorage.getItem(CHAVE); } catch (e) { /* nada */ }
    if (guardada) { raiz.innerHTML = '<p>Abrindo…</p>'; abrir(guardada, false, null); }
    else mostrarForm('');
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();
})();
