/* Área do Mestre: pede a senha e decifra assets/data/mestre/<parte>.json no navegador.
   O arquivo é gerado por campanhas/aethelgard/area_mestre.py (AES-GCM, chave PBKDF2).
   A senha certa fica guardada neste navegador até o Mestre tocar em "Trancar". */
(function () {
  const PASTA = new URL('../data/mestre/', document.currentScript.src).href;
  const CHAVE = 'fj-area-mestre';

  const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const normalizar = s => s.replace(/\s+/g, '').toLowerCase();

  async function decifrar(senha, parte) {
    const resp = await fetch(PASTA + parte + '.json', { cache: 'no-cache' });
    if (!resp.ok) throw new Error('sem-arquivo');
    const p = await resp.json();
    const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(normalizar(senha)), 'PBKDF2', false, ['deriveKey']);
    const chave = await crypto.subtle.deriveKey(
      { name: 'PBKDF2', hash: 'SHA-256', salt: b64(p.sal), iterations: p.iter },
      base, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
    const claro = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64(p.iv) }, chave, b64(p.dados));
    return new TextDecoder().decode(claro);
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

    async function abrir(senha, guardar, aviso) {
      try {
        const html = await decifrar(senha, parte);
        if (guardar) try { localStorage.setItem(CHAVE, senha); } catch (e) { /* navegador sem armazenamento */ }
        mostrarConteudo(html);
      } catch (e) {
        if (!aviso) return mostrarForm('');
        aviso.textContent = e.message === 'sem-arquivo' ? 'Não achei o conteúdo da área.' : 'Senha errada.';
      }
    }

    function mostrarConteudo(html) {
      raiz.innerHTML = `<div class="fj-area-conteudo">${html}</div>
        <p><button type="button" class="md-button fj-trancar">Trancar</button></p>`;
      raiz.querySelectorAll('.fj-area-conteudo table').forEach(tab => {
        const rolo = document.createElement('div');
        rolo.className = 'md-typeset__scrollwrap';
        const caixa = document.createElement('div');
        caixa.className = 'md-typeset__table';
        tab.replaceWith(rolo);
        rolo.appendChild(caixa);
        caixa.appendChild(tab);
      });
      raiz.querySelectorAll('.fj-area-conteudo img').forEach(img => {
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
