// Клієнтська логіка: малює граф (Plotly), виконує SPARQL-запити через /api/sparql.
(function () {
  "use strict";
  const DEFAULT_QUERY = document.getElementById("sparql-input").value;

  function drawGraph() {
    return fetch("/api/graph")
      .then((r) => r.json())
      .then((data) => {
        const layout = {
          showlegend: false,
          margin: { l: 10, r: 10, t: 10, b: 10 },
          xaxis: { showgrid: false, zeroline: false, showticklabels: false },
          yaxis: { showgrid: false, zeroline: false, showticklabels: false },
          font: { size: window.innerWidth < 480 ? 9 : 12 },
        };
        // responsive: true — графік підлаштовується під ширину контейнера
        return Plotly.newPlot("graph", [data.edge_trace, data.node_trace], layout,
          { responsive: true, displayModeBar: false });
      });
  }

  function showResults(data) {
    const thead = document.querySelector("#results thead");
    const tbody = document.querySelector("#results tbody");
    thead.innerHTML = "";
    tbody.innerHTML = "";
    const hr = document.createElement("tr");
    data.vars.forEach((v) => {
      const th = document.createElement("th");
      th.textContent = v;
      hr.appendChild(th);
    });
    thead.appendChild(hr);
    data.rows.forEach((row) => {
      const tr = document.createElement("tr");
      row.forEach((cell) => {
        const td = document.createElement("td");
        td.textContent = cell;
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
  }

  function runQuery(event) {
    if (event) event.preventDefault();
    const status = document.getElementById("status");
    const query = document.getElementById("sparql-input").value;
    status.textContent = "Виконується...";
    return fetch("/api/sparql", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: query }),
    })
      .then((r) => r.json().then((j) => ({ ok: r.ok, body: j })))
      .then(({ ok, body }) => {
        if (!ok) {
          status.textContent = "Помилка запиту: " + body.error;
          return;
        }
        showResults(body);
        status.textContent = "Знайдено рядків: " + body.count + " (" + body.time_ms + " мс)";
        status.dataset.timeMs = body.time_ms;
      });
  }

  document.getElementById("query-form").addEventListener("submit", runQuery);
  document.getElementById("reset-query").addEventListener("click", () => {
    document.getElementById("sparql-input").value = DEFAULT_QUERY;
  });
  window.addEventListener("load", drawGraph);
})();
