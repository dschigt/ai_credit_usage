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
  document.querySelector("[data-data-mode]").classList.toggle("demo", !snapshot.isLiveData);
  document.querySelector("[data-source-status]").textContent = snapshot.dataFreshness;
  document.querySelector("[data-hourly-status]").textContent = snapshot.dataMode;
  document.querySelector("[data-daily-limit-summary]").textContent = dailyLimitSummary(snapshot);
  document.querySelector("[data-last-updated]").textContent = `Updated ${snapshot.lastUpdated}`;
  for (const chart of document.querySelectorAll("[data-chart]")) {
    renderChart(chart, snapshot.series[chart.dataset.chart] || [], snapshot);
  }
}

function renderMetrics(snapshot) {
  const metrics = document.querySelector("[data-metrics]");
  if (!metrics) {
    return;
  }
  const remainingCards = Object.entries(snapshot.remainingCredits).map(([provider, amount]) => {
    const rateLimit = snapshot.rateLimits && snapshot.rateLimits[provider];
    if (rateLimit) {
      return liveRateLimitCard(provider, rateLimit);
    }
    if (!providerIsLive(snapshot, provider)) {
      return missingProviderCard(provider, "remaining usage");
    }
    const percent = Number(snapshot.remainingPercent[provider] || 0);
    return `
      <article class="metric">
        <span>${provider}</span>
        <strong>${Number(amount).toFixed(1)}</strong>
        <small>${snapshot.isLiveData ? "remaining credits" : "example remaining credits"}</small>
        <div class="metric-footer">
          <b>${snapshot.isLiveData ? "" : "Example · "}${percent.toFixed(1)}% available</b>
          <div class="percent-track"><i style="width:${Math.min(100, percent)}%"></i></div>
        </div>
      </article>
    `;
  });
  const usageCards = Object.entries(snapshot.totals).map(([provider, total]) => {
    if (!providerIsLive(snapshot, provider)) {
      return missingProviderCard(provider, "weekly usage");
    }
    return `
      <article class="metric">
        <span>${provider}</span>
        <strong>${Number(total).toFixed(1)}%</strong>
        <small>real used this week</small>
        <div class="metric-footer">
          <b>${weeklyUsagePercent(snapshot, provider, total).toFixed(1)}% of weekly ceiling</b>
          <div class="percent-track"><i style="width:${Math.min(100, weeklyUsagePercent(snapshot, provider, total))}%"></i></div>
          <em>${formatNumber(total)} / ${formatNumber(snapshot.weeklyLimits[provider])} percent max</em>
        </div>
      </article>
    `;
  });
  metrics.innerHTML = [...remainingCards, ...usageCards].join("");
}

function liveRateLimitCard(provider, rateLimit) {
  const weeklyUsed = Number(rateLimit.secondaryUsedPercent || 0);
  const weeklyRemaining = Number(rateLimit.secondaryRemainingPercent || 0);
  const primaryUsed = Number(rateLimit.primaryUsedPercent || 0);
  const windowHours = Number(rateLimit.primaryWindowMinutes || 0) / 60;
  return `
    <article class="metric live-metric">
      <span>${provider}</span>
      <strong>${weeklyUsed.toFixed(1)}%</strong>
      <small>real weekly usage · ${weeklyRemaining.toFixed(1)}% remaining</small>
      <div class="metric-footer">
        <b>${primaryUsed.toFixed(1)}% used in ${windowHours.toFixed(0)}h window</b>
        <div class="percent-track"><i style="width:${Math.min(100, weeklyUsed)}%"></i></div>
        <em>Plan ${rateLimit.planType || "unknown"} · observed ${rateLimit.observedAt || "unknown"}</em>
      </div>
    </article>
  `;
}

function missingProviderCard(provider, metricName) {
  return `
    <article class="metric missing-metric">
      <span>${provider}</span>
      <strong>Not connected</strong>
      <small>${metricName} source missing</small>
      <div class="metric-footer">
        <b>No live percentage available yet</b>
        <em>Do not compare this provider against placeholder values.</em>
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
    node.innerHTML = emptyChart(`${providers.join(" and ")} live ${chartType} history is not collected yet.`);
    return;
  }
  const limitMax = chartType === "daily"
    ? Math.max(...providers.map((provider) => Number(snapshot.dailyLimits[provider] || 0)))
    : 0;
  const usageMax = Math.max(
    ...rows.flatMap((row) => providers.map((provider) => Number(row[provider] || 0))),
    1
  );
  const max = Math.max(usageMax, limitMax, 1);
  node.innerHTML = rows.map((row) => {
    const bars = providers.map((provider) => {
      const value = Number(row[provider] || 0);
      const limit = Number(snapshot.dailyLimits[provider] || 0);
      const percent = limit > 0 ? (value / limit) * 100 : 0;
      const height = Math.max(4, (value / max) * 100);
      return `
        <div class="bar-wrap">
          <div
            class="bar ${provider.toLowerCase()}"
            title="${provider}: ${formatNumber(value)} credits · ${percent.toFixed(1)}% of daily limit"
            style="height:${height}%">
          </div>
          <span>${formatNumber(value)}</span>
          <small>${percent.toFixed(1)}%</small>
        </div>
      `;
    }).join("");
    const limitLine = chartType === "daily" ? `<div class="limit-line" title="Highest daily limit ceiling"></div>` : "";
    return `
      <div class="bar-group">
        <div class="bars">
          ${limitLine}
          ${bars}
        </div>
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

function emptyChart(message) {
  return `<div class="empty-chart">${message}</div>`;
}

function dailyLimitSummary(snapshot) {
  const prefix = snapshot.isLiveData ? "" : "example limits · ";
  return prefix + Object.entries(snapshot.dailyLimits || {})
    .map(([provider, limit]) => `${provider} ${formatNumber(limit)}/day`)
    .join(" · ");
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
    navigator.serviceWorker.register("/static/service-worker.js").catch(() => {});
  });
}
