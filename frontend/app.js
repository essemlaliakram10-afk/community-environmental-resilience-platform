const tokenKey = "ifrane_resilience_token";
const appView = document.querySelector("#app-view");
const loginView = document.querySelector("#login-view");
const pageTitle = document.querySelector("#page-title");
const pageSubtitle = document.querySelector("#page-subtitle");
let resourceCache = { entries: [], resource_names: [], trend_summary: [] };

const viewTitles = {
  dashboard: ["Dashboard", "Ifrane region monitoring"],
  compare: ["Data Comparison", "Current data vs historical averages"],
  resources: ["Resource Management", "User-defined resource history"],
  alerts: ["Alerts", "Active and resolved system alerts"],
  "data-entry": ["Add Data", "Manual rainfall and snowfall entry"],
};

const months = [
  ["1", "January"],
  ["2", "February"],
  ["3", "March"],
  ["4", "April"],
  ["5", "May"],
  ["6", "June"],
  ["7", "July"],
  ["8", "August"],
  ["9", "September"],
  ["10", "October"],
  ["11", "November"],
  ["12", "December"],
];

function getToken() {
  return localStorage.getItem(tokenKey);
}

function setToken(token) {
  localStorage.setItem(tokenKey, token);
}

function clearToken() {
  localStorage.removeItem(tokenKey);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function apiFetch(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(path, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    clearToken();
    showLogin();
    throw new Error("Authentication expired.");
  }

  const contentType = response.headers.get("content-type") || "";
  const body = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const detail = body.detail || body.message || "Request failed.";
    throw new Error(detail);
  }

  return body;
}

function showLogin() {
  loginView.classList.remove("hidden");
  appView.classList.add("hidden");
}

function showApp() {
  loginView.classList.add("hidden");
  appView.classList.remove("hidden");
}

function setActiveView(viewName) {
  document.querySelectorAll(".nav-item").forEach((button) => {
    button.classList.toggle("active", button.dataset.view === viewName);
  });

  document.querySelectorAll(".view-section").forEach((section) => {
    section.classList.toggle("hidden", section.id !== viewName);
  });

  const [title, subtitle] = viewTitles[viewName] || viewTitles.dashboard;
  pageTitle.textContent = title;
  pageSubtitle.textContent = subtitle;

  if (viewName === "dashboard") loadDashboard();
  if (viewName === "compare") loadComparison();
  if (viewName === "resources") loadResources();
  if (viewName === "alerts") loadAlerts("Active");
}

function formatNumber(value, unit) {
  const number = Number(value || 0).toFixed(1);
  return `${number} ${unit}`;
}

function severityBadge(severity) {
  const css = String(severity || "Low").toLowerCase();
  return `<span class="badge ${css}">${escapeHtml(severity)}</span>`;
}

function formatPeriod(row) {
  if (!row) return "-";
  return row.month ? `${row.year}-${String(row.month).padStart(2, "0")}` : row.year;
}

function formatResourceValue(value, unit) {
  const number = Number(value || 0).toLocaleString(undefined, {
    maximumFractionDigits: 2,
  });
  return unit ? `${number} ${unit}` : number;
}

function trendClass(direction) {
  return `trend-${String(direction || "new").toLowerCase()}`;
}

function formatTrend(direction, percent) {
  if (percent === null || percent === undefined) {
    return "new";
  }
  return `${direction} (${percent}%)`;
}

function renderDashboardResourceTrends(trends = []) {
  const table = document.querySelector("#dashboard-resource-trends");
  if (!trends.length) {
    table.innerHTML = `
      <tr>
        <td colspan="4">No resource entries yet.</td>
      </tr>
    `;
    return;
  }

  table.innerHTML = trends
    .map(
      (trend) => `
        <tr>
          <td>${escapeHtml(trend.name)}</td>
          <td>${formatResourceValue(trend.latest_value, trend.unit)} (${escapeHtml(trend.latest_period)})</td>
          <td>${trend.change_percent === null ? "-" : `${escapeHtml(trend.change_percent)}%`}</td>
          <td class="${trendClass(trend.direction)}">${escapeHtml(trend.direction)}</td>
        </tr>
      `,
    )
    .join("");
}

async function loadDashboard() {
  const dashboard = await apiFetch("/dashboard");

  document.querySelector("#dash-period").textContent = dashboard.current_period;
  document.querySelector("#dash-rainfall").textContent = formatNumber(
    dashboard.current_rainfall,
    "mm",
  );
  document.querySelector("#dash-rainfall-trend").textContent =
    `Trend: ${dashboard.rainfall_trend}`;
  document.querySelector("#dash-snowfall").textContent = formatNumber(
    dashboard.current_snowfall,
    "cm",
  );
  document.querySelector("#dash-snowfall-trend").textContent =
    `Trend: ${dashboard.snowfall_trend}`;
  document.querySelector("#dash-alerts").textContent = dashboard.active_alerts;

  document.querySelector("#dash-insights").innerHTML = dashboard.summary_insights
    .map((item) => `<li>${escapeHtml(item)}</li>`)
    .join("");

  document.querySelector("#recent-data-table").innerHTML = dashboard.recent_data
    .map(
      (row) => `
        <tr>
          <td>${escapeHtml(row.record_date)}</td>
          <td>${formatNumber(row.rainfall_mm, "mm")}</td>
          <td>${formatNumber(row.snowfall_cm, "cm")}</td>
        </tr>
      `,
    )
    .join("");

  renderDashboardResourceTrends(dashboard.resource_trends || []);
}

function setupMonthOptions() {
  const select = document.querySelector("#compare-month");
  select.innerHTML = months
    .map(([value, label]) => `<option value="${value}">${label}</option>`)
    .join("");
  select.value = "4";

  const resourceMonth = document.querySelector("#resource-month");
  resourceMonth.innerHTML = [
    `<option value="">Yearly</option>`,
    ...months.map(([value, label]) => `<option value="${value}">${label}</option>`),
  ].join("");
}

function comparisonBar(label, current, historical, unit) {
  const maxValue = Math.max(Number(current), Number(historical), 1);
  const currentWidth = Math.round((Number(current) / maxValue) * 100);
  const historicalWidth = Math.round((Number(historical) / maxValue) * 100);

  return `
    <div class="comparison-card">
      <h4>${escapeHtml(label)}</h4>
      <div class="bar-row">
        <span>Current</span>
        <div class="bar-track">
          <div class="bar" style="width: ${currentWidth}%"></div>
        </div>
        <strong>${formatNumber(current, unit)}</strong>
      </div>
      <div class="bar-row">
        <span>Historical</span>
        <div class="bar-track">
          <div class="bar historical" style="width: ${historicalWidth}%"></div>
        </div>
        <strong>${formatNumber(historical, unit)}</strong>
      </div>
    </div>
  `;
}

async function loadComparison() {
  const month = document.querySelector("#compare-month").value || "4";
  const year = document.querySelector("#compare-year").value || "2026";
  const comparison = await apiFetch(`/compare?month=${month}&year=${year}`);

  document.querySelector("#comparison-result").innerHTML = `
    <div class="comparison-cards">
      ${comparisonBar(
        "Rainfall",
        comparison.current_rainfall,
        comparison.historical_avg_rainfall,
        "mm",
      )}
      ${comparisonBar(
        "Snowfall",
        comparison.current_snowfall,
        comparison.historical_avg_snowfall,
        "cm",
      )}
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Period</th>
            <th>Rainfall Change</th>
            <th>Snowfall Change</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>${escapeHtml(comparison.month_name)} ${escapeHtml(comparison.year)}</td>
            <td>${escapeHtml(comparison.rainfall_change_percent)}%</td>
            <td>${escapeHtml(comparison.snowfall_change_percent)}%</td>
            <td>${escapeHtml(comparison.status)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  `;
}

async function loadResources() {
  resourceCache = await apiFetch("/resources");
  renderResourceTable(resourceCache.entries || []);
  renderResourceSelector(resourceCache.resource_names || []);

  const selectedName = document.querySelector("#resource-select").value;
  if (selectedName) {
    await loadResourceHistory(selectedName);
  } else {
    clearResourceHistory();
  }
}

function renderResourceSelector(names) {
  const select = document.querySelector("#resource-select");
  const previousValue = select.value;

  if (!names.length) {
    select.innerHTML = `<option value="">No resources</option>`;
    return;
  }

  select.innerHTML = names
    .map((name) => `<option value="${escapeHtml(name)}">${escapeHtml(name)}</option>`)
    .join("");

  select.value = names.includes(previousValue) ? previousValue : names[0];
}

function renderResourceTable(entries) {
  const table = document.querySelector("#resources-table");

  if (!entries.length) {
    table.innerHTML = `
      <tr>
        <td colspan="7">No resource entries yet.</td>
      </tr>
    `;
    return;
  }

  table.innerHTML = entries
    .map(
      (entry) => `
        <tr>
          <td>${entry.id}</td>
          <td>${escapeHtml(entry.name)}</td>
          <td>${escapeHtml(formatPeriod(entry))}</td>
          <td>${formatResourceValue(entry.value, "")}</td>
          <td>${escapeHtml(entry.unit || "-")}</td>
          <td>${escapeHtml(entry.updated_at || entry.timestamp)}</td>
          <td>
            <div class="button-row">
              <button class="secondary-button" data-edit-resource="${entry.id}">Edit</button>
              <button class="secondary-button" data-delete-resource="${entry.id}">Delete</button>
            </div>
          </td>
        </tr>
      `,
    )
    .join("");
}

async function loadResourceHistory(name) {
  if (!name) {
    clearResourceHistory();
    return;
  }

  const history = await apiFetch(`/resources/${encodeURIComponent(name)}`);
  renderResourceChart(history.trend_data || [], history.summary?.unit || "");
  renderResourceHistoryTable(history.history || []);
}

function clearResourceHistory() {
  document.querySelector("#resource-chart").innerHTML = "";
  document.querySelector("#resource-history-table").innerHTML = "";
}

function renderResourceChart(trendData, unit) {
  const chart = document.querySelector("#resource-chart");

  if (!trendData.length) {
    chart.innerHTML = `<div class="chart-empty">No history available.</div>`;
    return;
  }

  const maxValue = Math.max(...trendData.map((item) => Number(item.value)), 1);
  chart.innerHTML = trendData
    .map((item) => {
      const height = Math.max(8, Math.round((Number(item.value) / maxValue) * 190));
      return `
        <div class="chart-bar-item">
          <div class="chart-value">${formatResourceValue(item.value, unit)}</div>
          <div class="chart-bar" style="height: ${height}px"></div>
          <div class="chart-period">${escapeHtml(item.period)}</div>
        </div>
      `;
    })
    .join("");
}

function renderResourceHistoryTable(history) {
  const table = document.querySelector("#resource-history-table");
  table.innerHTML = history
    .map(
      (entry) => `
        <tr>
          <td>${escapeHtml(entry.period)}</td>
          <td>${formatResourceValue(entry.value, entry.unit)}</td>
          <td>${entry.change_percent === null ? "-" : `${escapeHtml(entry.change_percent)}%`}</td>
          <td class="${trendClass(entry.direction)}">${escapeHtml(entry.direction)}</td>
        </tr>
      `,
    )
    .join("");
}

async function saveResourceEntry(event) {
  event.preventDefault();
  const resourceId = document.querySelector("#resource-id").value;
  const monthValue = document.querySelector("#resource-month").value;
  const unitValue = document.querySelector("#resource-unit").value.trim();
  const payload = {
    name: document.querySelector("#resource-name").value,
    value: Number(document.querySelector("#resource-value").value),
    unit: unitValue || null,
    year: Number(document.querySelector("#resource-year").value),
    month: monthValue ? Number(monthValue) : null,
  };

  const path = resourceId ? `/resources/${resourceId}` : "/resources";
  const method = resourceId ? "PUT" : "POST";
  const result = await apiFetch(path, {
    method,
    body: JSON.stringify(payload),
  });

  document.querySelector("#resource-message").textContent =
    `${result.name} saved for ${formatPeriod(result)}.`;
  resetResourceForm();
  await loadResources();
  await loadDashboard();
}

function fillResourceForm(entry) {
  document.querySelector("#resource-id").value = entry.id;
  document.querySelector("#resource-name").value = entry.name;
  document.querySelector("#resource-value").value = entry.value;
  document.querySelector("#resource-unit").value = entry.unit || "";
  document.querySelector("#resource-year").value = entry.year;
  document.querySelector("#resource-month").value = entry.month || "";
  document.querySelector("#resource-submit").textContent = "Update Resource";
  document.querySelector("#resource-cancel").classList.remove("hidden");
}

function resetResourceForm() {
  document.querySelector("#resource-id").value = "";
  document.querySelector("#resource-name").value = "";
  document.querySelector("#resource-value").value = "";
  document.querySelector("#resource-unit").value = "";
  document.querySelector("#resource-year").value = new Date().getFullYear();
  document.querySelector("#resource-month").value = "";
  document.querySelector("#resource-submit").textContent = "Save Resource";
  document.querySelector("#resource-cancel").classList.add("hidden");
}

async function loadAlerts(status = "Active") {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  const alerts = await apiFetch(`/alerts${query}`);
  document.querySelector("#alerts-table").innerHTML = alerts
    .map((alert) => {
      const resolved = alert.status === "Resolved";
      return `
        <tr>
          <td>${escapeHtml(alert.resource)}</td>
          <td>${severityBadge(alert.severity)}</td>
          <td>${escapeHtml(alert.message)}</td>
          <td><span class="badge ${resolved ? "resolved" : alert.severity.toLowerCase()}">${escapeHtml(alert.status)}</span></td>
          <td>
            ${
              resolved
                ? "-"
                : `<button class="secondary-button" data-resolve="${alert.id}">Resolve</button>`
            }
          </td>
        </tr>
      `;
    })
    .join("");
}

async function saveEnvironmentalData(event) {
  event.preventDefault();
  const payload = {
    region: "Ifrane",
    record_date: document.querySelector("#data-date").value,
    rainfall_mm: Number(document.querySelector("#data-rainfall").value),
    snowfall_cm: Number(document.querySelector("#data-snowfall").value),
    source: document.querySelector("#data-source").value || "manual",
  };

  const result = await apiFetch("/data", {
    method: "POST",
    body: JSON.stringify(payload),
  });

  document.querySelector("#data-message").textContent =
    `Saved data record #${result.data_id}. Alerts generated: ${result.alerts_generated}.`;
  await loadDashboard();
}

document.querySelector("#login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  document.querySelector("#login-error").textContent = "";

  try {
    const result = await apiFetch("/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: document.querySelector("#email").value,
        password: document.querySelector("#password").value,
      }),
    });
    setToken(result.access_token);
    showApp();
    setActiveView("dashboard");
  } catch (error) {
    document.querySelector("#login-error").textContent = error.message;
  }
});

document.querySelector("#logout-button").addEventListener("click", () => {
  clearToken();
  showLogin();
});

document.querySelectorAll(".nav-item").forEach((button) => {
  button.addEventListener("click", () => setActiveView(button.dataset.view));
});

document.querySelector("#compare-form").addEventListener("submit", (event) => {
  event.preventDefault();
  loadComparison();
});

document.querySelector("#refresh-resources").addEventListener("click", loadResources);

document.querySelector("#resource-form").addEventListener("submit", saveResourceEntry);

document.querySelector("#resource-cancel").addEventListener("click", () => {
  resetResourceForm();
  document.querySelector("#resource-message").textContent = "";
});

document.querySelector("#resource-select").addEventListener("change", (event) => {
  loadResourceHistory(event.target.value);
});

document.querySelector("#resources-table").addEventListener("click", async (event) => {
  const editButton = event.target.closest("[data-edit-resource]");
  const deleteButton = event.target.closest("[data-delete-resource]");

  if (editButton) {
    const resourceId = Number(editButton.dataset.editResource);
    const entry = resourceCache.entries.find((item) => item.id === resourceId);
    if (entry) fillResourceForm(entry);
    return;
  }

  if (deleteButton) {
    const resourceId = Number(deleteButton.dataset.deleteResource);
    const confirmed = confirm("Delete this resource entry?");
    if (!confirmed) return;
    await apiFetch(`/resources/${resourceId}`, { method: "DELETE" });
    document.querySelector("#resource-message").textContent =
      `Resource entry #${resourceId} deleted.`;
    resetResourceForm();
    await loadResources();
    await loadDashboard();
  }
});

document.querySelector("#show-active-alerts").addEventListener("click", () => {
  loadAlerts("Active");
});

document.querySelector("#show-all-alerts").addEventListener("click", () => {
  loadAlerts("");
});

document.querySelector("#alerts-table").addEventListener("click", async (event) => {
  const alertId = event.target.dataset.resolve;
  if (!alertId) return;
  await apiFetch(`/alerts/${alertId}/resolve`, { method: "PATCH" });
  await loadAlerts("Active");
  await loadDashboard();
});

document.querySelector("#data-form").addEventListener("submit", saveEnvironmentalData);

setupMonthOptions();
document.querySelector("#data-date").value = new Date().toISOString().slice(0, 10);
document.querySelector("#resource-year").value = new Date().getFullYear();

if (getToken()) {
  showApp();
  setActiveView("dashboard");
} else {
  showLogin();
}
