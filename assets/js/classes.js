/* Galeria de classes.
   Os cartões e os dados vêm prontos do build (hooks/classes.py); aqui só
   ficam os filtros, o botão de rolar 1d20 e o que acontece ao clicar:
   - modo "previa" (página Classes): abre o painel com o resumo da classe;
   - modo "ir" (botão Trocar classe, nas páginas de classe): vai direto
     para a página da classe. */
(function () {
  "use strict";

  var reduzir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function semAcento(s) {
    return s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  }

  function esc(s) {
    var d = document.createElement("div");
    d.textContent = s;
    return d.innerHTML;
  }

  function abrirModal(d) {
    if (!d.open) {
      d.showModal();
      document.documentElement.classList.add("fj-sem-rolagem");
    }
  }

  function prepararModal(d) {
    d.addEventListener("close", function () {
      if (!document.querySelector("dialog[open]")) {
        document.documentElement.classList.remove("fj-sem-rolagem");
      }
    });
    // clique no fundo escuro fecha
    d.addEventListener("click", function (ev) {
      if (ev.target === d) d.close();
    });
  }

  /* ------------------------------------------------------------ galeria */

  function montarGaleria(galeria, aoEscolher) {
    var cartoes = Array.prototype.slice.call(galeria.querySelectorAll(".fj-classe"));
    var vazio = galeria.querySelector(".fj-galeria-vazia");
    var busca = galeria.querySelector(".fj-busca");
    var filtro = { grupo: "todas", bases: [], texto: "" };

    function filtrar() {
      var n = 0;
      cartoes.forEach(function (el) {
        var ok =
          (filtro.grupo === "todas" || el.dataset.grupo === filtro.grupo) &&
          (!filtro.bases.length || filtro.bases.indexOf(el.dataset.base) >= 0) &&
          (!filtro.texto || semAcento(el.dataset.busca).indexOf(filtro.texto) >= 0);
        el.hidden = !ok;
        if (ok) n++;
      });
      vazio.hidden = n > 0;
    }

    galeria.querySelectorAll(".fj-aba").forEach(function (b) {
      b.addEventListener("click", function () {
        galeria.querySelectorAll(".fj-aba").forEach(function (x) {
          x.setAttribute("aria-pressed", x === b ? "true" : "false");
        });
        filtro.grupo = b.dataset.grupo;
        filtrar();
      });
    });

    galeria.querySelectorAll(".fj-chip").forEach(function (b) {
      b.addEventListener("click", function () {
        b.setAttribute("aria-pressed", b.getAttribute("aria-pressed") === "true" ? "false" : "true");
        filtro.bases = Array.prototype.slice
          .call(galeria.querySelectorAll('.fj-chip[aria-pressed="true"]'))
          .map(function (x) { return x.dataset.base; });
        filtrar();
      });
    });

    busca.addEventListener("input", function () {
      filtro.texto = semAcento(busca.value.trim());
      filtrar();
    });

    function limparFiltros() {
      filtro = { grupo: "todas", bases: [], texto: "" };
      busca.value = "";
      galeria.querySelectorAll(".fj-aba").forEach(function (x) {
        x.setAttribute("aria-pressed", x.dataset.grupo === "todas" ? "true" : "false");
      });
      galeria.querySelectorAll(".fj-chip").forEach(function (x) {
        x.setAttribute("aria-pressed", "false");
      });
      filtrar();
    }

    if (aoEscolher) {
      cartoes.forEach(function (el) {
        el.addEventListener("click", function (ev) {
          // Ctrl/Cmd/Shift-clique ou botão do meio: abre a página, como um link
          if (ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.button !== 0) return;
          ev.preventDefault();
          aoEscolher(el);
        });
      });
    }

    /* rolar 1d20 entre as 20 clássicas */
    var botao = galeria.querySelector(".fj-rolar");
    var dado = botao.querySelector(".fj-rolar-dado");

    botao.addEventListener("click", function () {
      if (botao.disabled) return;
      limparFiltros();
      var classicas = cartoes.filter(function (el) { return el.dataset.grupo === "classica"; });
      var face = 1 + Math.floor(Math.random() * 20);
      var alvo = classicas[face - 1];
      var passos = reduzir ? 0 : 14;
      var k = 0;
      botao.disabled = true;

      function marcar(el, n) {
        classicas.forEach(function (x) { x.classList.toggle("fj-sorteando", x === el); });
        dado.textContent = n;
      }

      function passo() {
        if (k < passos) {
          var n = 1 + Math.floor(Math.random() * 20);
          marcar(classicas[n - 1], n);
          k++;
          setTimeout(passo, 40 + k * k * 1.1);
          return;
        }
        marcar(alvo, face);
        alvo.scrollIntoView({ block: "center", behavior: reduzir ? "auto" : "smooth" });
        setTimeout(function () {
          alvo.classList.remove("fj-sorteando");
          botao.disabled = false;
          if (aoEscolher) aoEscolher(alvo);
          else window.location.href = alvo.href;
        }, reduzir ? 0 : 550);
      }
      passo();
    });

    return {
      visiveis: function () { return cartoes.filter(function (el) { return !el.hidden; }); },
      cartao: function (slug) { return galeria.querySelector('.fj-classe[data-slug="' + slug + '"]'); }
    };
  }

  /* ------------------------------------------ painel de resumo (prévia) */

  function montarPrevia(galeria) {
    var dados = {};
    JSON.parse(galeria.querySelector(".fj-classes-dados").textContent).forEach(function (c) {
      dados[c.slug] = c;
    });

    var painel = document.createElement("dialog");
    painel.className = "fj-painel";
    painel.setAttribute("aria-labelledby", "fj-painel-nome");
    document.body.appendChild(painel);
    prepararModal(painel);
    var atual = null;

    function linha(termo, texto) {
      return texto
        ? '<div class="fj-item"><div class="fj-termo">' + termo + '</div><div class="fj-texto">' + texto + "</div></div>"
        : "";
    }

    function montar(c) {
      var selo = c.face
        ? '<span class="fj-painel-selo">Face ' + c.face + " do d20</span>"
        : '<span class="fj-painel-selo fj-painel-selo-exotica">Exótica · combine com o Mestre</span>';
      var habs = c.habilidades.length
        ? '<h3>Habilidades</h3><ul class="fj-painel-habs">' +
          c.habilidades.map(function (h) { return "<li>" + esc(h) + "</li>"; }).join("") +
          "</ul>"
        : "";
      painel.innerHTML =
        '<div class="fj-painel-folha md-typeset">' +
        '<div class="fj-painel-topo">' +
        '<button type="button" class="fj-painel-btn" data-ir="-1" aria-label="Classe anterior">&#8249;</button>' +
        '<button type="button" class="fj-painel-btn" data-ir="1" aria-label="Próxima classe">&#8250;</button>' +
        '<button type="button" class="fj-painel-btn fj-painel-fechar" aria-label="Fechar">&#215;</button>' +
        "</div>" +
        '<div class="fj-painel-corpo">' +
        (c.arte ? '<div class="fj-painel-arte"><img src="' + c.arte + '" alt="' + esc(c.alt) + '"></div>' : "") +
        '<div class="fj-painel-texto">' +
        selo +
        '<h2 id="fj-painel-nome">' + esc(c.nome) + "</h2>" +
        '<p class="epigrafe">' + c.epigrafe + "</p>" +
        '<div class="fj-lista">' +
        linha("Base", esc(c.base)) +
        linha("Atributo principal", esc(c.atributo)) +
        linha("Armas", c.armas) +
        linha("Armaduras", c.armaduras) +
        linha(c.vocacao ? "Vocação: " + esc(c.vocacao) : "", c.vocacao_texto) +
        "</div>" +
        habs +
        '<a class="md-button md-button--primary fj-painel-abrir" href="' + c.href + '">Abrir a classe &#8594;</a>' +
        "</div></div></div>";
    }

    function abrir(el) {
      var c = dados[el.dataset.slug];
      if (!c) return;
      atual = c.slug;
      montar(c);
      abrirModal(painel);
      painel.querySelector(".fj-painel-folha").scrollTop = 0;
      painel.querySelector(".fj-painel-fechar").focus({ preventScroll: true });
    }

    var g = montarGaleria(galeria, abrir);

    function ir(passo) {
      var vis = g.visiveis();
      if (!vis.length) return;
      var i = vis.findIndex(function (el) { return el.dataset.slug === atual; });
      abrir(vis[(i + passo + vis.length) % vis.length]);
    }

    painel.addEventListener("click", function (ev) {
      var b = ev.target.closest("[data-ir]");
      if (b) return ir(parseInt(b.dataset.ir, 10));
      if (ev.target.closest(".fj-painel-fechar")) painel.close();
    });

    painel.addEventListener("keydown", function (ev) {
      if (ev.key === "ArrowLeft") { ev.preventDefault(); ir(-1); }
      if (ev.key === "ArrowRight") { ev.preventDefault(); ir(1); }
    });

    painel.addEventListener("close", function () {
      var el = g.cartao(atual);
      if (el) el.focus({ preventScroll: true });
    });
  }

  /* ---------------------------- seletor "Trocar classe" (páginas de classe) */

  function montarSeletor(botao) {
    var seletor = botao.nextElementSibling;
    if (!seletor || !seletor.classList.contains("fj-seletor")) return;
    // a janela vai para o fim da página, fora do texto da classe
    document.body.appendChild(seletor);
    prepararModal(seletor);
    montarGaleria(seletor.querySelector(".fj-galeria"), null);

    botao.addEventListener("click", function () {
      abrirModal(seletor);
      var atual = seletor.querySelector(".fj-classe-atual");
      if (atual) {
        atual.scrollIntoView({ block: "center" });
        atual.focus({ preventScroll: true });
      }
    });

    seletor.querySelector(".fj-seletor-fechar").addEventListener("click", function () {
      seletor.close();
    });
  }

  function iniciar() {
    document.querySelectorAll('.fj-galeria[data-modo="previa"]').forEach(function (g) {
      if (g.dataset.pronta) return;
      g.dataset.pronta = "1";
      montarPrevia(g);
    });
    document.querySelectorAll(".fj-trocar").forEach(function (b) {
      if (b.dataset.pronto) return;
      b.dataset.pronto = "1";
      montarSeletor(b);
    });
  }

  // funciona com e sem a navegação instantânea do Material
  if (window.document$ && window.document$.subscribe) {
    window.document$.subscribe(iniciar);
  } else if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
