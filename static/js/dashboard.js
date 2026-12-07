/* Gráficos do dashboard (Chart.js local). Os dados vêm do servidor em <script id="dados-graficos">. */
(function () {
  "use strict";
  var fonte = document.getElementById("dados-graficos");
  if (!fonte || !window.Chart) return;
  var d = JSON.parse(fonte.textContent);

  var eixo = { grid: { display: false }, ticks: { color: "#7b8798" } };
  var eixoValor = { beginAtZero: true, ticks: { precision: 0, color: "#7b8798" }, grid: { color: "#edf0f4" } };
  var legenda = { position: "bottom", labels: { usePointStyle: true, padding: 18, font: { size: 11 } } };

  function criar(id, config) {
    var el = document.getElementById(id);
    if (el) new window.Chart(el, config);
  }
  Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  Chart.defaults.maintainAspectRatio = false;

  criar("grafico-situacao", {
    type: "doughnut",
    data: { labels: d.situacao.labels, datasets: [{ data: d.situacao.values, backgroundColor: ["#2e9b72", "#e99b42", "#8a70c5", "#2878c7"], borderWidth: 3, borderColor: "#fff", hoverOffset: 8 }] },
    options: { cutout: "66%", plugins: { legend: legenda } },
  });

  criar("grafico-movimento", {
    type: "bar",
    data: {
      labels: d.movimento.labels,
      datasets: [
        { label: "Entradas", data: d.movimento.entradas, backgroundColor: "#2878c7", borderRadius: 6 },
        { label: "Adoções", data: d.movimento.adocoes, backgroundColor: "#2e9b72", borderRadius: 6 },
      ],
    },
    options: { plugins: { legend: legenda }, scales: { x: eixo, y: eixoValor } },
  });

  criar("grafico-doacoes", {
    type: "line",
    data: {
      labels: d.doacoes.labels,
      datasets: [{ label: "Doações", data: d.doacoes.values, borderColor: "#8a70c5", backgroundColor: "rgba(138,112,197,0.13)", fill: true, tension: 0.35, pointRadius: 4, pointHoverRadius: 6, pointBackgroundColor: "#8a70c5" }],
    },
    options: { plugins: { legend: { display: false } }, scales: { x: eixo, y: eixoValor } },
  });

  criar("grafico-estoque", {
    type: "bar",
    data: {
      labels: d.estoque.labels,
      datasets: [{ label: "Quantidade disponível", data: d.estoque.values, backgroundColor: ["#2878c7", "#e99b42", "#2e9b72", "#8a70c5", "#3c9eb5"], borderRadius: 6 }],
    },
    options: { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: eixoValor, y: eixo } },
  });
})();
