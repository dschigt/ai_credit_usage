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
  renderWeekWindows(snapshot);
  renderEvents(snapshot.extraCredits || []);
  document.querySelector("[data-current-label]").textContent = snapshot.currentDateLabel;
  document.querySelector("[data-data-mode]").textContent = snapshot.dataMode;
  document.querySelector("[data-data-mode]").classList.toggle("demo", !snapshot.isLiveData);
  document.querySelector("[data-source-status]").textContent = snapshot.dataFreshness;
  document.querySelector("[data-hourly-status]").textContent = snapshot.dataMode;
  document.querySelector("[data-daily-limit-summary]").textContent = dailyLimitSummary(snapshot);
  document.querySelector("[data-last-updated]").textContent = `Updated ${snapshot.lastUpdated}`;
  for (const chart of document.querySelectorAll("[data-chart]")) {
    renderChart(chart, snapshot.series[chart.dataset.chart] || [], snapshot);
  }
}


function renderWeekWindows(snapshot) {
  const node = document.querySelector("[data-week-windows]");
  if (!node) {
    return;
  }
  const rows = (snapshot.providers || []).map((provider) => {
    const rateLimit = snapshot.rateLimits && snapshot.rateLimits[provider];
    const window = rateLimit && rateLimit.secondaryWindow;
    if (!window) {
      return `
        <article class="window-card missing-window">
          <span>${provider}</span>
          <strong>Weekly window unknown</strong>
          <small>Waiting for live provider reset metadata.</small>
        </article>
      `;
    }
    return `
      <article class="window-card">
        <span>${provider}</span>
        <strong>${window.label}</strong>
        <small>Provider-reported 7-day window. Resets at ${formatResetDateTime(window.end)} <b class="renewal-day">${formatResetWeekday(window.end)}</b>.</small>
      </article>
    `;
  });
  node.innerHTML = rows.join("");
}

function renderMetrics(snapshot) {
  const metrics = document.querySelector("[data-metrics]");
  if (!metrics) {
    return;
  }
  metrics.innerHTML = (snapshot.providers || Object.keys(snapshot.remainingCredits || {}))
    .map((provider) => {
      const rateLimit = snapshot.rateLimits && snapshot.rateLimits[provider];
      return rateLimit ? liveProviderCard(provider, rateLimit) : missingProviderCard(provider);
    })
    .join("");
}

function liveProviderCard(provider, rateLimit) {
  const weeklyUsed = numberOrNull(rateLimit.secondaryUsedPercent);
  const weeklyRemaining = numberOrNull(rateLimit.secondaryRemainingPercent);
  const primaryUsed = numberOrNull(rateLimit.primaryUsedPercent);
  const primaryRemaining = numberOrNull(rateLimit.primaryRemainingPercent);
  const windowHours = Number(rateLimit.primaryWindowMinutes || 0) / 60;
  const observed = formatObserved(rateLimit.observedAt);
  return `
    <article class="metric live-metric provider-card">
      <span>${provider}</span>
      <strong>${weeklyUsed === null ? "Live" : `${weeklyUsed.toFixed(1)}%`}</strong>
      <small>weekly used${weeklyRemaining === null ? "" : ` · ${weeklyRemaining.toFixed(1)}% remaining`}</small>
      <div class="limit-rows">
        ${limitRow("Current 5h window", primaryUsed, primaryRemaining)}
        ${limitRow("Weekly window", weeklyUsed, weeklyRemaining)}
      </div>
      <div class="metric-footer">
        <em>${provider === "Claude" ? "Claude statusline" : "Codex state"} · ${observed}</em>
      </div>
    </article>
  `;
}

function limitRow(label, used, remaining) {
  const width = used === null ? 0 : Math.min(100, used);
  const usedText = used === null ? "unknown" : `${used.toFixed(1)}% used`;
  const remainingText = remaining === null ? "" : ` · ${remaining.toFixed(1)}% left`;
  return `
    <div class="limit-row">
      <div>
        <b>${label}</b>
        <small>${usedText}${remainingText}</small>
      </div>
      <div class="percent-track"><i style="width:${width}%"></i></div>
    </div>
  `;
}

function missingProviderCard(provider) {
  return `
    <article class="metric missing-metric provider-card">
      <span>${provider}</span>
      <strong>Not connected</strong>
      <small>no live provider-state on HAWK yet</small>
      <div class="metric-footer">
        <b>Waiting for ${provider} login/session data</b>
        <em>${provider === "Codex" ? "Run codex login --device-auth on HAWK." : "Run Claude Code on HAWK and send one prompt."}</em>
      </div>
    </article>
  `;
}

function providerIsLive(snapshot, provider) {
  return Boolean(snapshot.rateLimits && snapshot.rateLimits[provider]);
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

function renderChart(node, rows, snapshot) {
  const chartType = node.dataset.chart;
  const providers = liveProviders(snapshot);
  if (providers.length === 0) {
    node.innerHTML = emptyChart("No live usage source connected.");
    return;
  }
  if (!hasLiveSeries(snapshot, chartType)) {
    const currentRows = currentSnapshotRows(snapshot, chartType);
    if (currentRows.length === 0) {
      node.innerHTML = emptyChart("Historical snapshots are not stored yet. Current provider limits are shown above.");
      return;
    }
    node.innerHTML = renderPercentBars(currentRows);
    return;
  }
  node.innerHTML = renderPercentBars(rows.map((row) => ({ ...row, providers })));
}

function currentSnapshotRows(snapshot, chartType) {
  const providers = liveProviders(snapshot);
  if (chartType === "hourly") {
    return [{ label: "Now", providers, values: Object.fromEntries(providers.map((provider) => [provider, primaryPercent(snapshot, provider)])) }];
  }
  if (chartType === "daily") {
    return [{ label: "This week", providers, values: Object.fromEntries(providers.map((provider) => [provider, secondaryPercent(snapshot, provider)])) }];
  }
  return [];
}

function renderPercentBars(rows) {
  return rows.map((row) => {
    const providers = row.providers || [];
    const values = row.values || row;
    const bars = providers.map((provider) => {
      const value = Number(values[provider] || 0);
      const height = Math.max(4, Math.min(100, value));
      return `
        <div class="bar-wrap">
          <div
            class="bar ${provider.toLowerCase()}"
            title="${provider}: ${value.toFixed(1)}% used"
            style="height:${height}%">
          </div>
          <span>${value.toFixed(1)}%</span>
          <small>used</small>
        </div>
      `;
    }).join("");
    return `
      <div class="bar-group">
        <div class="bars"><div class="limit-line" title="100% ceiling"></div>${bars}</div>
        <div class="bar-label">${row.label}</div>
      </div>
    `;
  }).join("");
}

function liveProviders(snapshot) {
  return Object.keys(snapshot.rateLimits || {});
}

function hasLiveSeries(snapshot, chartType) {
  return Boolean(snapshot.liveSeries && snapshot.liveSeries[chartType]);
}

function primaryPercent(snapshot, provider) {
  return Number((snapshot.rateLimits && snapshot.rateLimits[provider] || {}).primaryUsedPercent || 0);
}

function secondaryPercent(snapshot, provider) {
  return Number((snapshot.rateLimits && snapshot.rateLimits[provider] || {}).secondaryUsedPercent || 0);
}

function numberOrNull(value) {
  return value === null || value === undefined ? null : Number(value);
}

function formatResetDateTime(value) {
  if (!value) {
    return "unknown";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  const datePart = date.toLocaleDateString("nl-NL", {
    day: "numeric",
    month: "numeric",
    year: "numeric"
  });
  const timePart = date.toLocaleTimeString("nl-NL", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false
  });
  return `${datePart}, ${timePart}`;
}

function formatResetWeekday(value) {
  if (!value) {
    return "";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  return `(${date.toLocaleDateString("nl-NL", { weekday: "long" })})`;
}

function formatObserved(value) {
  if (!value) {
    return "observed time unknown";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return `observed ${value}`;
  }
  return `observed ${date.toLocaleString()}`;
}

function emptyChart(message) {
  return `<div class="empty-chart">${message}</div>`;
}

function dailyLimitSummary(snapshot) {
  return liveProviders(snapshot).length > 0 ? "current 7-day window" : "no live source";
}

function formatNumber(value) {
  return Number(value || 0).toFixed(1);
}

function weeklyUsagePercent(snapshot, provider, total) {
  if (snapshot.rateLimits && snapshot.rateLimits[provider]) {
    return Number(total || 0);
  }
  const limit = Number(snapshot.weeklyLimits[provider] || 0);
  if (limit <= 0) {
    return 0;
  }
  return (Number(total || 0) / limit) * 100;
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
    navigator.serviceWorker.register("/service-worker.js", { scope: "/" }).catch(() => {});
  });
}
