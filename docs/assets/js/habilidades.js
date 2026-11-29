/* Páginas de classe: cartas de habilidade e tabelas de rolagem.
   As cartas vêm prontas do build (hooks/habilidades.py). Aqui ficam:
   - busca, filtro de custo e botão de rolar das cartas;
   - marcar as habilidades e melhorias que você pegou (salvo no navegador),
     com o custo da carta já somando as melhorias marcadas;
   - o botão de rolar das outras tabelas (títulos, origens, marcas...). */
(function () {
  "use strict";

  var reduzir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function semAcento(s) {
    return s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  }

  function rolarDado(rotulo) {
    var m = /^(\d*)d(\d+)$/.exec(rotulo);
    var n = parseInt(m[1] || "1", 10), faces = parseInt(m[2], 10), total = 0;
    for (var i = 0; i < n; i++) total += 1 + Math.floor(Math.random() * faces);
    return total;
  }

  /* ------------------------------------------- minhas habilidades (salvas) */

  var CHAVE = "forja:minhas:" + location.pathname;

  function lerMinhas() {
    try {
      var v = JSON.parse(localStorage.getItem(CHAVE));
      if (v && v.h && v.m) return v;
    } catch (e) { /* sem armazenamento: só não guarda */ }
    return { h: [], m: {} };
  }

  var minhas = lerMinhas();

  function salvarMinhas() {
    try { localStorage.setItem(CHAVE, JSON.stringify(minhas)); } catch (e) { /* idem */ }
  }

  function atualizarCarta(carta) {
    var id = carta.id;
    var marcada = minhas.h.indexOf(id) >= 0;
    var mels = minhas.m[id] || [];
    carta.classList.toggle("fj-hab-minha", marcada);
    var botao = carta.querySelector(".fj-hab-marcar");
    if (botao) botao.setAttribute("aria-pressed", marcada ? "true" : "false");
    carta.querySelectorAll(".fj-hab-melhorias li").forEach(function (li, k) {
      var on = mels.indexOf(k) >= 0;
      li.classList.toggle("fj-mel-marcada", on);
      li.setAttribute("aria-pressed", on ? "true" : "false");
    });
    // custo com as melhorias marcadas (só nas que têm custo em número)
    var custo = carta.querySelector(".fj-hab-custo:not(.fj-hab-passiva)");
    if (custo) {
      var base = parseInt(custo.dataset.base || custo.firstChild.textContent, 10);
      custo.dataset.base = base;
      custo.firstChild.textContent = String(base + mels.length);
      custo.classList.toggle("fj-hab-custo-mais", mels.length > 0);
      custo.title = mels.length
        ? "Custo " + base + " + " + mels.length + (mels.length > 1 ? " melhorias" : " melhoria")
        : "Custo " + base;
    }
  }

  function contarMinhas() {
    var n = document.querySelectorAll(".fj-hab.fj-hab-minha").length;
    document.querySelectorAll(".fj-minhas-conta").forEach(function (el) { el.textContent = n; });
  }

  function prepararMarcar(carta) {
    var topo = carta.querySelector(".fj-hab-topo");
    var botao = document.createElement("button");
    botao.type = "button";
    botao.className = "fj-hab-marcar";
    botao.setAttribute("aria-pressed", "false");
    botao.setAttribute("aria-label", "Marcar como minha");
    botao.title = "Marcar como minha";
    topo.appendChild(botao);
    botao.addEventListener("click", function () {
      var i = minhas.h.indexOf(carta.id);
      if (i >= 0) {
        minhas.h.splice(i, 1);
        delete minhas.m[carta.id];
      } else {
        minhas.h.push(carta.id);
      }
      salvarMinhas();
      atualizarCarta(carta);
      contarMinhas();
    });

    carta.querySelectorAll(".fj-hab-melhorias li").forEach(function (li, k) {
      li.setAttribute("role", "button");
      li.setAttribute("tabindex", "0");
      li.title = "Marcar esta melhoria";
      function alternar(ev) {
        if (ev.target.closest("a")) return;
        var lista = minhas.m[carta.id] || [];
        var j = lista.indexOf(k);
        if (j >= 0) lista.splice(j, 1); else lista.push(k);
        if (lista.length) {
          minhas.m[carta.id] = lista;
          // marcar uma melhoria marca a habilidade também
          if (minhas.h.indexOf(carta.id) < 0) minhas.h.push(carta.id);
        } else {
          delete minhas.m[carta.id];
        }
        salvarMinhas();
        atualizarCarta(carta);
        contarMinhas();
      }
      li.addEventListener("click", alternar);
      li.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); alternar(ev); }
      });
    });
    atualizarCarta(carta);
  }

  /* ------------------------------------------------- listas de cartas */

  function montar(bloco) {
    var cartas = Array.prototype.slice.call(bloco.querySelectorAll(".fj-hab"));
    var busca = bloco.querySelector(".fj-busca");
    var vazio = bloco.querySelector(".fj-galeria-vazia");
    var chips = Array.prototype.slice.call(bloco.querySelectorAll(".fj-chip"));
    var botao = bloco.querySelector(".fj-rolar");
    var dado = botao.querySelector(".fj-rolar-dado");
    var barra = bloco.querySelector(".fj-habs-barra");
    var soMinhas = false;

    cartas.forEach(prepararMarcar);

    // botão "Minhas": mostra só as marcadas
    var bMinhas = document.createElement("button");
    bMinhas.type = "button";
    bMinhas.className = "fj-chip fj-minhas";
    bMinhas.setAttribute("aria-pressed", "false");
    bMinhas.innerHTML = 'Minhas (<span class="fj-minhas-conta">0</span>)';
    barra.insertBefore(bMinhas, botao);
    bMinhas.addEventListener("click", function () {
      soMinhas = !soMinhas;
      bMinhas.setAttribute("aria-pressed", soMinhas ? "true" : "false");
      filtrar();
    });

    function filtrar() {
      var texto = semAcento(busca.value.trim());
      var custos = chips
        .filter(function (c) { return c.getAttribute("aria-pressed") === "true"; })
        .map(function (c) { return c.dataset.custo; });
      var n = 0;
      cartas.forEach(function (el) {
        var ok =
          (!custos.length || custos.indexOf(el.dataset.custo) >= 0) &&
          (!texto || el.dataset.busca.indexOf(texto) >= 0) &&
          (!soMinhas || el.classList.contains("fj-hab-minha"));
        el.hidden = !ok;
        if (ok) n++;
      });
      vazio.hidden = n > 0;
    }

    busca.addEventListener("input", filtrar);
    chips.forEach(function (c) {
      c.addEventListener("click", function () {
        c.setAttribute("aria-pressed", c.getAttribute("aria-pressed") === "true" ? "false" : "true");
        filtrar();
      });
    });

    botao.addEventListener("click", function () {
      if (botao.disabled) return;
      busca.value = "";
      soMinhas = false;
      bMinhas.setAttribute("aria-pressed", "false");
      chips.forEach(function (c) { c.setAttribute("aria-pressed", "false"); });
      filtrar();

      // sorteia entre as cartas da lista (as listas d12 do Retornado e do
      // Metamorfo são partes de uma rolagem só, então sorteiam entre si)
      var numeros = cartas.map(function (el) { return el.dataset.num; });
      var alvo = cartas[Math.floor(Math.random() * cartas.length)];
      var passos = reduzir ? 0 : 12;
      var k = 0;
      botao.disabled = true;

      function passo() {
        if (k < passos) {
          dado.textContent = numeros[Math.floor(Math.random() * numeros.length)];
          k++;
          setTimeout(passo, 40 + k * k * 1.3);
          return;
        }
        dado.textContent = alvo.dataset.num;
        botao.disabled = false;
        cartas.forEach(function (el) { el.classList.remove("fj-hab-sorteada"); });
        alvo.scrollIntoView({ block: "start", behavior: reduzir ? "auto" : "smooth" });
        void alvo.offsetWidth; // reinicia a animação mesmo se cair na mesma carta
        alvo.classList.add("fj-hab-sorteada");
      }
      passo();
    });
  }

  /* ------------------------------------------- tabelas de rolagem comuns */

  function faixa(texto) {
    var t = texto.trim().replace(/–|—/g, "-");
    var m = /^(\d+)\s*-\s*(\d+)$/.exec(t);
    if (m) return [parseInt(m[1], 10), parseInt(m[2], 10)];
    m = /^(\d+)\s*\+$/.exec(t);
    if (m) return [parseInt(m[1], 10), Infinity];
    m = /^(\d+)$/.exec(t);
    if (m) return [parseInt(m[1], 10), parseInt(m[1], 10)];
    return null;
  }

  function montarTabela(caixa) {
    var rotulo = caixa.dataset.dado;
    var botao = caixa.querySelector(".fj-rolar-tabela");
    var dado = botao.querySelector(".fj-rolar-dado");
    var tabela = caixa.querySelector("table");
    var cab = Array.prototype.map.call(tabela.querySelectorAll("thead th"), function (th) {
      return th.textContent.trim();
    });
    // colunas de dado: a primeira, e outras iguais a ela (tabela em duas metades)
    var colsDado = [];
    cab.forEach(function (t, i) { if (t === cab[0]) colsDado.push(i); });

    // cada resultado possível: [mín, máx, células a acender]
    var resultados = [];
    tabela.querySelectorAll("tbody tr").forEach(function (tr) {
      var tds = tr.children;
      colsDado.forEach(function (c, k) {
        if (!tds[c]) return;
        var f = faixa(tds[c].textContent);
        if (!f) return;
        var fim = k + 1 < colsDado.length ? colsDado[k + 1] : tds.length;
        var celulas = Array.prototype.slice.call(tds, c, fim);
        resultados.push([f[0], f[1], celulas]);
      });
    });
    if (!resultados.length) { botao.hidden = true; return; }

    function acender(celulas) {
      tabela.querySelectorAll(".fj-sorteada").forEach(function (td) { td.classList.remove("fj-sorteada"); });
      celulas.forEach(function (td) { td.classList.add("fj-sorteada"); });
    }

    botao.addEventListener("click", function () {
      if (botao.disabled) return;
      var passos = reduzir ? 0 : 10;
      var k = 0;
      botao.disabled = true;
      function passo() {
        var v = rolarDado(rotulo);
        var r = resultados.find(function (x) { return v >= x[0] && v <= x[1]; });
        dado.textContent = v;
        if (r) acender(r[2]);
        if (k < passos) {
          k++;
          setTimeout(passo, 40 + k * k * 1.5);
          return;
        }
        botao.disabled = false;
        if (r) {
          var linha = r[2][0].parentElement;
          var caixaLinha = linha.getBoundingClientRect();
          if (caixaLinha.top < 80 || caixaLinha.bottom > window.innerHeight) {
            linha.scrollIntoView({ block: "center", behavior: reduzir ? "auto" : "smooth" });
          }
        }
      }
      passo();
    });
  }

  function iniciar() {
    document.querySelectorAll(".fj-habs:not(.fj-dons)").forEach(function (b) {
      if (b.dataset.pronto) return;
      b.dataset.pronto = "1";
      montar(b);
    });
    document.querySelectorAll(".fj-rolavel").forEach(function (c) {
      if (c.dataset.pronto) return;
      c.dataset.pronto = "1";
      montarTabela(c);
    });
    contarMinhas();
  }

  if (window.document$ && window.document$.subscribe) {
    window.document$.subscribe(iniciar);
  } else if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
