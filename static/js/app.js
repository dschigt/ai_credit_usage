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
let dashboardSnapshot = null;

if (dataNode) {
  dashboardSnapshot = JSON.parse(dataNode.textContent);
  renderDashboard(dashboardSnapshot);
  scheduleRefresh(dashboardSnapshot.refreshIntervalSeconds || 60);
}

const refreshButton = document.querySelector("[data-refresh]");
if (refreshButton) {
  refreshButton.addEventListener("click", () => refreshDashboard());
}

for (const link of document.querySelectorAll("[data-section-nav] a")) {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    const target = document.querySelector(link.getAttribute("href"));
    if (!target) {
      return;
    }
    setActiveNav(link);
    target.scrollIntoView({ behavior: "smooth", block: "start" });
  });
}

function renderDashboard(snapshot) {
  renderMetrics(snapshot);
  renderEvents(snapshot.extraCredits || []);
  document.querySelector("[data-current-label]").textContent = snapshot.currentDateLabel;
  document.querySelector("[data-data-mode]").textContent = snapshot.dataMode;
  document.querySelector("[data-hourly-status]").textContent = snapshot.dataMode;
  document.querySelector("[data-last-updated]").textContent = `Updated ${snapshot.lastUpdated}`;
  for (const chart of document.querySelectorAll("[data-chart]")) {
    renderChart(chart, snapshot.series[chart.dataset.chart] || []);
  }
}

function renderMetrics(snapshot) {
  const metrics = document.querySelector("[data-metrics]");
  if (!metrics) {
    return;
  }
  const remainingCards = Object.entries(snapshot.remainingCredits).map(([provider, amount]) => {
    const percent = Number(snapshot.remainingPercent[provider] || 0);
    return `
      <article class="metric">
        <span>${provider}</span>
        <strong>${Number(amount).toFixed(1)}</strong>
        <small>remaining credits</small>
        <div class="metric-footer">
          <b>${percent.toFixed(1)}% available</b>
          <div class="percent-track"><i style="width:${Math.min(100, percent)}%"></i></div>
        </div>
      </article>
    `;
  });
  const usageCards = Object.entries(snapshot.totals).map(([provider, total]) => `
    <article class="metric">
      <span>${provider}</span>
      <strong>${Number(total).toFixed(1)}</strong>
      <small>used this week</small>
    </article>
  `);
  metrics.innerHTML = [...remainingCards, ...usageCards].join("");
}

function renderEvents(events) {
  const eventList = document.querySelector("[data-events]");
  if (!eventList) {
    return;
  }
  eventList.innerHTML = events.map((event) => `
    <article>
      <strong>${event.provider}</strong>
      <span>${event.type}</span>
      <b>+${event.amount}</b>
      <time>${event.date}</time>
    </article>
  `).join("");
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

async function refreshDashboard() {
  if (!refreshButton) {
    return;
  }
  refreshButton.disabled = true;
  refreshButton.textContent = "Refreshing";
  try {
    const response = await fetch("/api/dashboard", {
      headers: { "Accept": "application/json" },
      cache: "no-store"
    });
    if (!response.ok) {
      throw new Error(`Refresh failed: ${response.status}`);
    }
    dashboardSnapshot = await response.json();
    renderDashboard(dashboardSnapshot);
  } finally {
    refreshButton.disabled = false;
    refreshButton.textContent = "Refresh";
  }
}

function scheduleRefresh(seconds) {
  window.setInterval(() => refreshDashboard(), seconds * 1000);
}

function setActiveNav(activeLink) {
  for (const link of document.querySelectorAll("[data-section-nav] a")) {
    link.classList.toggle("active", link === activeLink);
  }
}

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/static/service-worker.js").catch(() => {});
  });
}
