/* PetGestão — comportamentos comuns a todas as telas (sem dependências além dos ícones Lucide). */
(function () {
  "use strict";

  function icones() {
    if (window.lucide) window.lucide.createIcons();
  }

  // ---------------------------------------------------------------- Menu lateral (celular)
  function iniciarMenu() {
    var botao = document.getElementById("menu-toggle");
    var menu = document.getElementById("sidebar");
    var fundo = document.getElementById("sidebar-overlay");
    if (!botao || !menu) return;

    function alternar(abrir) {
      menu.classList.toggle("open", abrir);
      if (fundo) fundo.classList.toggle("active", abrir);
      botao.setAttribute("aria-expanded", String(abrir));
      botao.setAttribute("aria-label", abrir ? "Fechar menu" : "Abrir menu");
    }
    botao.addEventListener("click", function () { alternar(!menu.classList.contains("open")); });
    if (fundo) fundo.addEventListener("click", function () { alternar(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") alternar(false); });
  }

  // ---------------------------------------------------------------- Menu da página inicial
  function iniciarMenuLanding() {
    var botao = document.getElementById("landing-menu-toggle");
    var nav = document.getElementById("mainNavigation");
    if (!botao || !nav) return;
    botao.addEventListener("click", function () {
      var aberto = nav.classList.toggle("active");
      botao.setAttribute("aria-expanded", String(aberto));
    });
    nav.addEventListener("click", function (e) {
      if (e.target.closest("a")) { nav.classList.remove("active"); botao.setAttribute("aria-expanded", "false"); }
    });
  }

  // ---------------------------------------------------------------- Avisos (toasts)
  function iniciarAvisos() {
    var pilha = document.getElementById("toasts");
    if (!pilha) return;
    function fechar(aviso) { if (aviso && aviso.parentNode) aviso.parentNode.removeChild(aviso); }
    pilha.addEventListener("click", function (e) {
      if (e.target.closest("[data-fechar-toast]")) fechar(e.target.closest(".toast"));
    });
    Array.prototype.forEach.call(pilha.querySelectorAll(".toast"), function (aviso) {
      var erro = aviso.classList.contains("toast-error");
      setTimeout(function () { fechar(aviso); }, erro ? 9000 : 5000);
    });
  }

  // ---------------------------------------------------------------- Confirmação de exclusão
  function iniciarExclusao() {
    var dialogo = document.getElementById("dialogo-exclusao");
    if (!dialogo || typeof dialogo.showModal !== "function") return;
    var form = document.getElementById("form-exclusao");
    var texto = document.getElementById("dialogo-texto");

    document.addEventListener("click", function (e) {
      var botao = e.target.closest("[data-excluir]");
      if (botao) {
        form.setAttribute("action", botao.getAttribute("data-excluir"));
        // textContent (nunca innerHTML): o nome vem do banco e não pode virar HTML.
        texto.textContent = "Deseja realmente excluir " + (botao.getAttribute("data-tipo") || "este item") +
          " “" + (botao.getAttribute("data-nome") || "") + "”? Essa ação não pode ser desfeita.";
        dialogo.showModal();
        return;
      }
      if (e.target.closest("[data-fechar-dialogo]")) dialogo.close();
    });
    // Clique no fundo escuro fecha o diálogo.
    dialogo.addEventListener("click", function (e) { if (e.target === dialogo) dialogo.close(); });
  }

  // Confirmação simples para formulários marcados com data-confirmar.
  function iniciarConfirmacoes() {
    document.addEventListener("submit", function (e) {
      var msg = e.target.getAttribute && e.target.getAttribute("data-confirmar");
      if (msg && !window.confirm(msg)) e.preventDefault();
    });
  }

  // ---------------------------------------------------------------- Filtros e seletores que enviam sozinhos
  function iniciarAutoEnvio() {
    document.addEventListener("change", function (e) {
      if (e.target.matches("[data-auto-enviar]") && e.target.form) e.target.form.submit();
    });
  }

  // ---------------------------------------------------------------- Mostrar/ocultar senha
  function iniciarSenhas() {
    document.addEventListener("click", function (e) {
      var botao = e.target.closest("[data-alternar-senha]");
      if (!botao) return;
      var caixa = botao.closest(".input-wrapper, .password-field");
      var campo = caixa && caixa.querySelector("input");
      if (!campo) return;
      var mostrar = campo.type === "password";
      campo.type = mostrar ? "text" : "password";
      botao.setAttribute("aria-label", mostrar ? "Ocultar senha" : "Mostrar senha");
      botao.innerHTML = '<i data-lucide="' + (mostrar ? "eye-off" : "eye") + '"></i>';
      icones();
    });
  }

  // ---------------------------------------------------------------- CEP (ViaCEP via servidor)
  function iniciarCep() {
    var campos = document.querySelectorAll("input[data-cep]");
    Array.prototype.forEach.call(campos, function (campo) {
      var form = campo.form;
      var prefixo = campo.name.replace(/cep$/, "");
      var status = campo.parentNode.querySelector(".cep-status");
      if (!status) {
        status = document.createElement("small");
        status.className = "cep-status";
        status.setAttribute("aria-live", "polite");
        campo.parentNode.appendChild(status);
      }
      var ultimo = "";

      function mostrar(tipo, msg) {
        status.className = "cep-status" + (tipo ? " " + tipo : "");
        status.textContent = msg || "";
      }
      function preencher(nome, valor) {
        var alvo = form.querySelector('[name="' + prefixo + nome + '"]');
        if (alvo && valor) alvo.value = valor;
      }

      function buscar() {
        var digitos = campo.value.replace(/\D/g, "").slice(0, 8);
        campo.value = digitos.length > 5 ? digitos.slice(0, 5) + "-" + digitos.slice(5) : digitos;
        if (digitos.length < 8) { mostrar("", ""); ultimo = ""; return; }
        if (digitos === ultimo) return;
        ultimo = digitos;
        mostrar("loading", "Buscando endereço...");
        fetch("/cep/?cep=" + digitos, { headers: { Accept: "application/json" } })
          .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, dados: d }; }); })
          .then(function (res) {
            if (!res.ok) { mostrar("error", res.dados.erro || "Não foi possível consultar o CEP."); return; }
            preencher("rua", res.dados.rua);
            preencher("bairro", res.dados.bairro);
            preencher("cidade", res.dados.cidade);
            preencher("estado", res.dados.estado);
            mostrar("success", "Endereço encontrado. Confira e informe o número.");
            var numero = form.querySelector('[name="' + prefixo + 'numero"]');
            if (numero) numero.focus();
          })
          .catch(function () { mostrar("error", "Sem conexão para consultar o CEP. Preencha o endereço manualmente."); ultimo = ""; });
      }
      campo.addEventListener("input", buscar);
      campo.addEventListener("blur", buscar);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    iniciarMenu();
    iniciarMenuLanding();
    iniciarAvisos();
    iniciarExclusao();
    iniciarConfirmacoes();
    iniciarAutoEnvio();
    iniciarSenhas();
    iniciarCep();
    icones();
  });
})();
