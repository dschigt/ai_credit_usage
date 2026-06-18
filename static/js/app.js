const root = document.documentElement;
const toggle = document.querySelector("[data-theme-toggle]");

if (toggle) {
  toggle.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    window.localStorage.setItem("theme", next);
  });
}

const savedTheme = window.localStorage.getItem("theme");
if (savedTheme) {
  root.dataset.theme = savedTheme;
}

const dataNode = document.getElementById("dashboard-data");
if (dataNode) {
  const snapshot = JSON.parse(dataNode.textContent);
  for (const chart of document.querySelectorAll("[data-chart]")) {
    renderChart(chart, snapshot.series[chart.dataset.chart] || []);
  }
}

function renderChart(node, rows) {
  const max = Math.max(
    ...rows.flatMap((row) => [Number(row.Codex || 0), Number(row.Claude || 0)]),
    1
  );
  node.innerHTML = rows.map((row) => {
    const codex = Math.max(4, (Number(row.Codex || 0) / max) * 100);
    const claude = Math.max(4, (Number(row.Claude || 0) / max) * 100);
    return `
      <div class="bar-group">
        <div class="bars">
          <div class="bar codex" title="Codex ${row.Codex}" style="height:${codex}%"></div>
          <div class="bar claude" title="Claude ${row.Claude}" style="height:${claude}%"></div>
        </div>
        <div class="bar-label">${row.label}</div>
      </div>
    `;
  }).join("");
}

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/static/service-worker.js").catch(() => {});
  });
}

