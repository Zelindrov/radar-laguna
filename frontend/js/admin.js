const ADMIN_API_BASE = (() => {
  if (window.API_BASE_URL) return window.API_BASE_URL;
  const PRODUCTION_API_URL = "https://SEU-BACKEND.onrender.com";
  return window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost"
    ? "http://127.0.0.1:8000"
    : PRODUCTION_API_URL;
})();
const TOKEN_STORAGE_KEY = "radar_laguna_token";

const adminState = {
  token: null,
  currentAdmin: null,
  activeTab: "moderation",
  moderationStatus: "pending",
  events: [],
  places: [],
  news: [],
  notices: [],
  routes: [],
  tariffs: [],
  beaches: [],
  admins: [],
  analytics: null,
  analyticsTrendMode: "daily",
  trendChart: null,
  hourlyChart: null,
};

// ---------------------------------------------------------------------------
// Helpers de Segurança, Formatação e UI
// ---------------------------------------------------------------------------

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function sanitizeUrl(url) {
  if (!url || typeof url !== "string") return "";
  const trimmed = url.trim();
  if (!/^https?:\/\//i.test(trimmed)) return "";
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") {
      return trimmed;
    }
  } catch {
    return "";
  }
  return "";
}

function formatDateTimePtBr(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function refreshIcons() {
  if (window.lucide && typeof window.lucide.createIcons === "function") {
    window.lucide.createIcons();
  }
}

function showToast(message, type = "success") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const palette = {
    success: "bg-emerald-700 text-white border-emerald-800",
    error: "bg-rose-700 text-white border-rose-800",
    info: "bg-ocean-800 text-white border-ocean-900",
  };

  const toast = document.createElement("div");
  toast.className = `pointer-events-auto rounded-2xl border px-4 py-3 text-xs sm:text-sm font-semibold shadow-lg transition-all duration-300 ${
    palette[type] || palette.info
  }`;
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.add("opacity-0", "translate-y-2");
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

// ---------------------------------------------------------------------------
// Cliente HTTP Autenticado (Bearer JWT + Auto-logout em 401)
// ---------------------------------------------------------------------------

function getStoredToken() {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

function saveToken(token) {
  adminState.token = token;
  try {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } catch {
    // Ignora caso localStorage esteja indisponível
  }
}

function clearSession(reasonMessage = null) {
  adminState.token = null;
  adminState.currentAdmin = null;
  try {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  } catch {
    // Ignora caso localStorage esteja indisponível
  }
  showLoginView(reasonMessage);
}

async function adminRequest(path, options = {}, requiresAuth = true) {
  const headers = {
    Accept: "application/json",
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(options.headers || {}),
  };

  if (requiresAuth) {
    const token = adminState.token || getStoredToken();
    if (!token) {
      clearSession("Faça login para acessar o painel.");
      throw new Error("Sessão não autenticada.");
    }
    headers.Authorization = `Bearer ${token}`;
  }

  let response;
  try {
    response = await fetch(`${ADMIN_API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new Error(
      "Não foi possível conectar à API do Radar Laguna. Verifique se o backend está ativo."
    );
  }

  if (response.status === 401 && requiresAuth) {
    clearSession("Sua sessão expirou ou o token é inválido. Entre novamente.");
    throw new Error("Sessão expirada (401).");
  }

  if (response.status === 204) {
    return null;
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json().catch(() => null);
  }

  if (!response.ok) {
    let message = `Erro na requisição (HTTP ${response.status}).`;
    if (data && data.detail) {
      if (typeof data.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data.detail) && data.detail.length > 0) {
        const firstErr = data.detail[0];
        const field = Array.isArray(firstErr.loc) ? firstErr.loc[firstErr.loc.length - 1] : "";
        message = field
          ? `Campo inválido (${field}): ${firstErr.msg}`
          : firstErr.msg || message;
      }
    }
    const err = new Error(message);
    err.status = response.status;
    throw err;
  }

  return data;
}

// ---------------------------------------------------------------------------
// Controle de Telas (Login vs Área Logada) e Abas
// ---------------------------------------------------------------------------

function showLoginView(errorMsg = null) {
  const loginView = document.getElementById("login-view");
  const dashboardView = document.getElementById("dashboard-view");
  const loginError = document.getElementById("login-error");

  if (dashboardView) dashboardView.classList.add("hidden");
  if (loginView) loginView.classList.remove("hidden");

  if (loginError) {
    if (errorMsg) {
      loginError.textContent = errorMsg;
      loginError.classList.remove("hidden");
    } else {
      loginError.textContent = "";
      loginError.classList.add("hidden");
    }
  }
  refreshIcons();
}

function showDashboardView() {
  const loginView = document.getElementById("login-view");
  const dashboardView = document.getElementById("dashboard-view");

  if (loginView) loginView.classList.add("hidden");
  if (dashboardView) dashboardView.classList.remove("hidden");
  refreshIcons();
}

function renderAdminIdentity(admin) {
  const nameEl = document.getElementById("admin-name");
  const orgEl = document.getElementById("admin-org");
  const badgeEl = document.getElementById("admin-role-badge");
  const teamTabBtn = document.getElementById("tab-btn-team");

  const isOwner = admin.role === "owner";
  const orgName = isOwner
    ? "Radar Laguna"
    : admin.email && admin.email.toLowerCase().includes("agoralaguna")
    ? "Agora Laguna"
    : "Agora Laguna (Parceiro)";

  if (nameEl) nameEl.textContent = admin.name;
  if (orgEl) orgEl.textContent = orgName;

  if (badgeEl) {
    badgeEl.textContent = isOwner ? "Dono / Owner" : "Editor Parceiro";
    badgeEl.className = isOwner
      ? "inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-100 text-amber-900"
      : "inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-ocean-100 text-ocean-800";
  }

  if (teamTabBtn) {
    if (isOwner) {
      teamTabBtn.classList.remove("hidden");
      teamTabBtn.classList.add("inline-flex");
    } else {
      teamTabBtn.classList.remove("inline-flex");
      teamTabBtn.classList.add("hidden");
      if (adminState.activeTab === "team") {
        switchTab("moderation");
      }
    }
  }
}

function switchTab(tabName) {
  adminState.activeTab = tabName;

  const panels = ["moderation", "news", "notices", "city", "analytics", "team"];
  panels.forEach((panel) => {
    const el = document.getElementById(`tab-panel-${panel}`);
    if (!el) return;
    if (panel === tabName) {
      el.classList.remove("hidden");
    } else {
      el.classList.add("hidden");
    }
  });

  document.querySelectorAll(".admin-tab-btn").forEach((btn) => {
    const isActive = btn.dataset.tab === tabName;
    if (isActive) {
      btn.classList.remove("bg-white", "text-slate-600", "border", "border-slate-200", "hover:bg-slate-50");
      btn.classList.add("bg-ocean-700", "text-white", "shadow-sm");
    } else {
      btn.classList.remove("bg-ocean-700", "text-white", "shadow-sm");
      btn.classList.add("bg-white", "text-slate-600", "border", "border-slate-200", "hover:bg-slate-50");
    }
  });

  if (tabName === "analytics") {
    loadAnalytics()
      .then(() => refreshIcons())
      .catch((err) => {
        if (err.status !== 401) showToast(err.message || "Erro ao carregar audiência.", "error");
      });
  }
}

// ---------------------------------------------------------------------------
// Carregamento Geral do Painel
// ---------------------------------------------------------------------------

async function loadSummary() {
  const summary = await adminRequest("/admin/summary");
  document.getElementById("summary-pending-events").textContent = summary.pending_events;
  document.getElementById("summary-pending-places").textContent = summary.pending_places;
  document.getElementById("summary-active-notices").textContent = summary.active_notices;
  document.getElementById("summary-featured-news").textContent = summary.featured_news;

  const modBadge = document.getElementById("tab-badge-moderation");
  if (modBadge) {
    modBadge.textContent = String((summary.pending_events || 0) + (summary.pending_places || 0));
  }
}

async function loadModerationLists() {
  const qs = adminState.moderationStatus
    ? `?status=${encodeURIComponent(adminState.moderationStatus)}`
    : "";

  const [events, places] = await Promise.all([
    adminRequest(`/admin/events${qs}`),
    adminRequest(`/admin/places${qs}`),
  ]);

  adminState.events = Array.isArray(events) ? events : [];
  adminState.places = Array.isArray(places) ? places : [];

  renderEventsModeration();
  renderPlacesModeration();
}

async function loadNewsList() {
  const news = await adminRequest("/admin/news");
  adminState.news = Array.isArray(news) ? news : [];
  renderNewsList();
}

async function loadNoticesList() {
  const notices = await adminRequest("/admin/notices");
  adminState.notices = Array.isArray(notices) ? notices : [];
  renderNoticesList();
}

async function loadCityConfig() {
  const [routes, tariffs, weather] = await Promise.all([
    adminRequest("/admin/routes"),
    adminRequest("/ferry/tariffs", {}, false),
    adminRequest("/weather/laguna", {}, false),
  ]);

  adminState.routes = Array.isArray(routes) ? routes : [];
  adminState.tariffs = Array.isArray(tariffs) ? tariffs : [];
  adminState.beaches =
    weather && Array.isArray(weather.beach_recommendations)
      ? weather.beach_recommendations.map((rec) => ({
          ...rec.beach,
          current_condition: rec.condition,
        }))
      : [];

  renderRoutesList();
  renderTariffsList();
  renderBeachesList();
}

async function loadAnalytics() {
  const data = await adminRequest("/analytics/dashboard");
  adminState.analytics = data;
  renderAnalyticsDashboard();
}

async function loadTeamList() {
  if (!adminState.currentAdmin || adminState.currentAdmin.role !== "owner") {
    return;
  }
  const admins = await adminRequest("/auth/admins");
  adminState.admins = Array.isArray(admins) ? admins : [];
  renderTeamList();
}

async function refreshAllData() {
  try {
    const tasks = [
      loadSummary(),
      loadModerationLists(),
      loadNewsList(),
      loadNoticesList(),
      loadCityConfig(),
      loadAnalytics(),
    ];
    if (adminState.currentAdmin && adminState.currentAdmin.role === "owner") {
      tasks.push(loadTeamList());
    }
    await Promise.all(tasks);
    refreshIcons();
  } catch (err) {
    if (err.status !== 401) {
      showToast(err.message || "Erro ao carregar dados do painel.", "error");
    }
  }
}

// ---------------------------------------------------------------------------
// Renderização: Moderação (Eventos & Locais)
// ---------------------------------------------------------------------------

function getStatusBadge(status) {
  const map = {
    pending: { label: "Pendente", cls: "bg-amber-100 text-amber-800 border-amber-200" },
    approved: { label: "Aprovado", cls: "bg-emerald-100 text-emerald-800 border-emerald-200" },
    rejected: { label: "Rejeitado", cls: "bg-rose-100 text-rose-800 border-rose-200" },
  };
  const item = map[status] || { label: status, cls: "bg-slate-100 text-slate-700 border-slate-200" };
  return `<span class="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-bold border ${item.cls}">${escapeHtml(item.label)}</span>`;
}

function renderEventsModeration() {
  const container = document.getElementById("events-mod-list");
  const countEl = document.getElementById("events-mod-count");
  if (!container) return;

  if (countEl) {
    countEl.textContent = `${adminState.events.length} ${adminState.events.length === 1 ? "item" : "itens"}`;
  }

  if (adminState.events.length === 0) {
    container.innerHTML = `
      <div class="bg-white rounded-2xl border border-dashed border-slate-300 p-6 text-center text-xs text-slate-500">
        Nenhum evento encontrado para este filtro.
      </div>`;
    return;
  }

  container.innerHTML = adminState.events
    .map((ev) => {
      const contactInfo = ev.submitter_contact
        ? escapeHtml(ev.submitter_contact)
        : "Não informado";
      const submitterName = ev.submitter_name ? escapeHtml(ev.submitter_name) : "Anônimo";

      return `
        <article class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-3">
          <div class="flex items-start justify-between gap-2">
            <div>
              <h4 class="text-sm font-bold text-slate-900">${escapeHtml(ev.title)}</h4>
              <p class="text-xs text-slate-500 mt-0.5">
                ${ev.category ? `<span class="font-semibold text-ocean-700">${escapeHtml(ev.category)}</span> • ` : ""}
                ${escapeHtml(ev.location_name)}${ev.address ? ` (${escapeHtml(ev.address)})` : ""}
              </p>
            </div>
            ${getStatusBadge(ev.status)}
          </div>

          <div class="text-xs text-slate-600 space-y-1">
            <p><strong>Data:</strong> ${escapeHtml(formatDateTimePtBr(ev.start_date))}${ev.ticket_info ? ` • <strong>Ingresso:</strong> ${escapeHtml(ev.ticket_info)}` : ""}</p>
            ${ev.description ? `<p class="text-slate-600 leading-relaxed">${escapeHtml(ev.description)}</p>` : ""}
          </div>

          <div class="rounded-xl bg-amber-50/70 border border-amber-200/80 px-3 py-2 text-[11px] text-amber-950">
            <strong>Enviado por:</strong> ${submitterName} • <strong>Contato interno:</strong> ${contactInfo}
          </div>

          <div class="flex flex-wrap items-center gap-2 pt-1">
            ${
              ev.status !== "approved"
                ? `<button type="button" data-action="approve-event" data-id="${ev.id}" class="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold transition-colors">
                    <i data-lucide="check" class="w-3.5 h-3.5"></i> Aprovar
                  </button>`
                : ""
            }
            ${
              ev.status !== "rejected"
                ? `<button type="button" data-action="reject-event" data-id="${ev.id}" class="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-600 text-white text-xs font-bold transition-colors">
                    <i data-lucide="x" class="w-3.5 h-3.5"></i> Rejeitar
                  </button>`
                : ""
            }
            <button type="button" data-action="delete-event" data-id="${ev.id}" class="ml-auto inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-bold transition-colors">
              <i data-lucide="trash-2" class="w-3.5 h-3.5"></i> Excluir
            </button>
          </div>
        </article>`;
    })
    .join("");
}

function renderPlacesModeration() {
  const container = document.getElementById("places-mod-list");
  const countEl = document.getElementById("places-mod-count");
  if (!container) return;

  if (countEl) {
    countEl.textContent = `${adminState.places.length} ${adminState.places.length === 1 ? "item" : "itens"}`;
  }

  if (adminState.places.length === 0) {
    container.innerHTML = `
      <div class="bg-white rounded-2xl border border-dashed border-slate-300 p-6 text-center text-xs text-slate-500">
        Nenhum local encontrado para este filtro.
      </div>`;
    return;
  }

  container.innerHTML = adminState.places
    .map((place) => {
      const contactInfo = place.submitter_contact
        ? escapeHtml(place.submitter_contact)
        : "Não informado";
      const submitterName = place.submitter_name ? escapeHtml(place.submitter_name) : "Anônimo";

      return `
        <article class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-3">
          <div class="flex items-start justify-between gap-2">
            <div>
              <h4 class="text-sm font-bold text-slate-900">${escapeHtml(place.name)}</h4>
              <p class="text-xs text-slate-500 mt-0.5">
                <span class="font-semibold text-ocean-700">${escapeHtml(place.category)}</span> • ${escapeHtml(place.neighborhood)}
                ${place.address ? ` (${escapeHtml(place.address)})` : ""}
              </p>
            </div>
            ${getStatusBadge(place.status)}
          </div>

          <div class="text-xs text-slate-600 space-y-1">
            ${place.description ? `<p class="leading-relaxed">${escapeHtml(place.description)}</p>` : ""}
            <p class="text-[11px] text-slate-500">
              ${place.phone ? `Tel: ${escapeHtml(place.phone)} • ` : ""}
              ${place.instagram ? `IG: ${escapeHtml(place.instagram)} • ` : ""}
              Curtidas: <strong>${Number(place.likes_count || 0)}</strong>
            </p>
          </div>

          <div class="rounded-xl bg-amber-50/70 border border-amber-200/80 px-3 py-2 text-[11px] text-amber-950">
            <strong>Sugerido por:</strong> ${submitterName} • <strong>Contato interno:</strong> ${contactInfo}
          </div>

          <div class="flex flex-wrap items-center gap-2 pt-1">
            ${
              place.status !== "approved"
                ? `<button type="button" data-action="approve-place" data-id="${place.id}" class="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold transition-colors">
                    <i data-lucide="check" class="w-3.5 h-3.5"></i> Aprovar
                  </button>`
                : ""
            }
            ${
              place.status !== "rejected"
                ? `<button type="button" data-action="reject-place" data-id="${place.id}" class="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-600 text-white text-xs font-bold transition-colors">
                    <i data-lucide="x" class="w-3.5 h-3.5"></i> Rejeitar
                  </button>`
                : ""
            }
            <button type="button" data-action="delete-place" data-id="${place.id}" class="ml-auto inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-bold transition-colors">
              <i data-lucide="trash-2" class="w-3.5 h-3.5"></i> Excluir
            </button>
          </div>
        </article>`;
    })
    .join("");
}

// ---------------------------------------------------------------------------
// Renderização: Últimas da Cidade (Notícias)
// ---------------------------------------------------------------------------

function renderNewsList() {
  const container = document.getElementById("news-admin-list");
  const countEl = document.getElementById("news-admin-count");
  if (!container) return;

  if (countEl) {
    countEl.textContent = `${adminState.news.length} ${adminState.news.length === 1 ? "item" : "itens"}`;
  }

  if (adminState.news.length === 0) {
    container.innerHTML = `
      <div class="bg-white rounded-2xl border border-dashed border-slate-300 p-6 text-center text-xs text-slate-500">
        Nenhuma manchete cadastrada ainda.
      </div>`;
    return;
  }

  container.innerHTML = adminState.news
    .map((item) => {
      const safeUrl = sanitizeUrl(item.source_url);
      const statusBadge = item.is_active
        ? `<span class="px-2 py-0.5 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-800">Ativa</span>`
        : `<span class="px-2 py-0.5 rounded-full text-[11px] font-bold bg-slate-100 text-slate-600">Oculta</span>`;

      return `
        <article class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-2.5">
          <div class="flex items-start justify-between gap-2">
            <div>
              <span class="text-[11px] font-bold uppercase tracking-wider text-ocean-700">${escapeHtml(item.source_name || "Agora Laguna")}</span>
              <h4 class="text-sm font-bold text-slate-900 mt-0.5">${escapeHtml(item.title)}</h4>
            </div>
            ${statusBadge}
          </div>

          ${item.summary ? `<p class="text-xs text-slate-600 leading-relaxed">${escapeHtml(item.summary)}</p>` : ""}

          <div class="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-slate-500">
            <span>Publicada em ${escapeHtml(formatDateTimePtBr(item.published_at || item.created_at))}</span>
            <div class="flex items-center gap-2">
              ${
                safeUrl
                  ? `<a href="${escapeHtml(safeUrl)}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 font-semibold text-ocean-700 hover:underline">
                      Ler matéria <i data-lucide="external-link" class="w-3 h-3"></i>
                    </a>`
                  : ""
              }
              <button
                type="button"
                data-action="toggle-news"
                data-id="${item.id}"
                data-active="${item.is_active ? "1" : "0"}"
                class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold transition-colors"
              >
                ${item.is_active ? "Ocultar" : "Ativar"}
              </button>
              <button
                type="button"
                data-action="delete-news"
                data-id="${item.id}"
                class="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 font-semibold transition-colors"
              >
                <i data-lucide="trash-2" class="w-3 h-3"></i> Excluir
              </button>
            </div>
          </div>
        </article>`;
    })
    .join("");
}

// ---------------------------------------------------------------------------
// Renderização: Avisos & Utilidade Pública
// ---------------------------------------------------------------------------

function formatAdminNoticeCategory(rawCat) {
  const map = {
    traffic: "Alerta de Trânsito",
    transito: "Alerta de Trânsito",
    utility: "Utilidade Pública",
    utilidade: "Utilidade Pública",
    pharmacy: "Farmácia (Legado)",
    farmacia: "Farmácia (Legado)",
  };
  return map[(rawCat || "").toLowerCase()] || rawCat;
}

function renderNoticesList() {
  const container = document.getElementById("notices-admin-list");
  const countEl = document.getElementById("notices-admin-count");
  if (!container) return;

  if (countEl) {
    countEl.textContent = `${adminState.notices.length} ${adminState.notices.length === 1 ? "item" : "itens"}`;
  }

  if (adminState.notices.length === 0) {
    container.innerHTML = `
      <div class="bg-white rounded-2xl border border-dashed border-slate-300 p-6 text-center text-xs text-slate-500">
        Nenhum aviso cadastrado.
      </div>`;
    return;
  }

  const priorityMap = {
    urgent: { label: "Urgente", cls: "bg-rose-100 text-rose-800" },
    high: { label: "Alta", cls: "bg-amber-100 text-amber-800" },
    normal: { label: "Normal", cls: "bg-sky-100 text-sky-800" },
    low: { label: "Informativo", cls: "bg-slate-100 text-slate-700" },
  };

  container.innerHTML = adminState.notices
    .map((notice) => {
      const prio = priorityMap[notice.priority] || priorityMap.normal;
      const catValue = notice.notice_type || notice.category;
      const validText = notice.valid_until
        ? `Válido até ${formatDateTimePtBr(notice.valid_until)}`
        : "Sem data de expiração";

      return `
        <article class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-2.5">
          <div class="flex items-start justify-between gap-2">
            <div>
              <div class="flex flex-wrap items-center gap-1.5 mb-1">
                ${catValue ? `<span class="px-2 py-0.5 rounded-full text-[11px] font-bold bg-ocean-50 text-ocean-800">${escapeHtml(formatAdminNoticeCategory(catValue))}</span>` : ""}
                <span class="px-2 py-0.5 rounded-full text-[11px] font-bold ${prio.cls}">${escapeHtml(prio.label)}</span>
                ${!notice.is_active ? `<span class="px-2 py-0.5 rounded-full text-[11px] font-bold bg-slate-100 text-slate-600">Inativo</span>` : ""}
              </div>
              <h4 class="text-sm font-bold text-slate-900">${escapeHtml(notice.title)}</h4>
            </div>
          </div>

          <p class="text-xs text-slate-600 whitespace-pre-line leading-relaxed">${escapeHtml(notice.message)}</p>

          <div class="flex flex-wrap items-center justify-between gap-2 pt-1 text-[11px] text-slate-500">
            <span>${escapeHtml(validText)}</span>
            <div class="flex items-center gap-2">
              <button
                type="button"
                data-action="toggle-notice"
                data-id="${notice.id}"
                data-active="${notice.is_active ? "1" : "0"}"
                class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold transition-colors"
              >
                ${notice.is_active ? "Desativar" : "Reativar"}
              </button>
              <button
                type="button"
                data-action="delete-notice"
                data-id="${notice.id}"
                class="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 font-semibold transition-colors"
              >
                <i data-lucide="trash-2" class="w-3 h-3"></i> Excluir
              </button>
            </div>
          </div>
        </article>`;
    })
    .join("");
}

// ---------------------------------------------------------------------------
// Renderização: Trechos Monitorados, Balsa & Praias
// ---------------------------------------------------------------------------

function renderRoutesList() {
  const container = document.getElementById("routes-admin-list");
  const countEl = document.getElementById("routes-admin-count");
  if (!container) return;

  if (countEl) {
    countEl.textContent = `${adminState.routes.length} ${adminState.routes.length === 1 ? "trecho" : "trechos"}`;
  }

  if (adminState.routes.length === 0) {
    container.innerHTML = `<p class="text-xs text-slate-500">Nenhum trecho monitorado cadastrado.</p>`;
    return;
  }

  container.innerHTML = adminState.routes
    .map((route) => {
      return `
        <form data-route-id="${route.id}" class="route-edit-form rounded-2xl border border-slate-200 bg-sky-50/40 p-4 space-y-3">
          <div class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <span class="px-2 py-0.5 rounded-full text-[11px] font-bold ${
                route.category === "transito" ? "bg-sky-100 text-sky-800" : "bg-amber-100 text-amber-800"
              }">
                ${route.category === "transito" ? "Trânsito" : "Balsa"}
              </span>
              <h3 class="text-sm font-bold text-ocean-950 truncate">${escapeHtml(route.name)}</h3>
            </div>
            <span class="px-2 py-0.5 rounded-full text-[11px] font-bold ${
              route.is_active ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-600"
            }">
              ${route.is_active ? "Ativo" : "Pausado"}
            </span>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-12 gap-2.5">
            <div class="sm:col-span-5">
              <label class="block text-[11px] font-bold text-slate-600 mb-1">Nome</label>
              <input
                name="name"
                type="text"
                maxlength="120"
                required
                value="${escapeHtml(route.name)}"
                class="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-ocean-600"
              />
            </div>
            <div class="sm:col-span-5">
              <label class="block text-[11px] font-bold text-slate-600 mb-1">Subtítulo</label>
              <input
                name="subtitle"
                type="text"
                maxlength="180"
                value="${escapeHtml(route.subtitle || "")}"
                class="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-ocean-600"
              />
            </div>
            <div class="sm:col-span-2">
              <label class="block text-[11px] font-bold text-slate-600 mb-1">Ordem</label>
              <input
                name="display_order"
                type="number"
                min="0"
                value="${Number(route.display_order || 0)}"
                class="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-ocean-600"
              />
            </div>
          </div>

          <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
            <div class="flex items-center gap-3 text-xs text-slate-700">
              <select name="category" class="rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs">
                <option value="balsa" ${route.category === "balsa" ? "selected" : ""}>Balsa</option>
                <option value="transito" ${route.category === "transito" ? "selected" : ""}>Trânsito</option>
              </select>
              <button
                type="button"
                data-action="toggle-route"
                data-id="${route.id}"
                data-active="${route.is_active ? "1" : "0"}"
                class="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition-colors"
              >
                ${route.is_active ? "Desativar" : "Ativar"}
              </button>
            </div>
            <div class="flex items-center gap-2">
              <button
                type="button"
                data-action="delete-route"
                data-id="${route.id}"
                data-label="${escapeHtml(route.name)}"
                class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-semibold transition-colors"
              >
                <i data-lucide="trash-2" class="w-3.5 h-3.5"></i> Excluir
              </button>
              <button
                type="submit"
                class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-ocean-700 hover:bg-ocean-800 text-white text-xs font-bold transition-colors"
              >
                <i data-lucide="save" class="w-3.5 h-3.5"></i> Salvar
              </button>
            </div>
          </div>
        </form>`;
    })
    .join("");
}

function renderTariffsList() {
  const container = document.getElementById("tariffs-admin-list");
  const countEl = document.getElementById("tariffs-admin-count");
  if (!container) return;

  if (countEl) {
    countEl.textContent = `${adminState.tariffs.length} ${adminState.tariffs.length === 1 ? "categoria" : "categorias"}`;
  }

  if (adminState.tariffs.length === 0) {
    container.innerHTML = `<p class="text-xs text-slate-500">Nenhuma tarifa cadastrada.</p>`;
    return;
  }

  container.innerHTML = adminState.tariffs
    .map((tariff) => {
      const numericPrice = Number(tariff.price || 0).toFixed(2);
      return `
        <form data-tariff-id="${tariff.id}" class="tariff-edit-form rounded-2xl border border-slate-200 bg-sand-50/70 p-4 space-y-3">
          <div class="flex items-center justify-between gap-2">
            <h3 class="text-sm font-bold text-ocean-950">${escapeHtml(tariff.category)}</h3>
            <span class="text-[11px] font-semibold text-slate-400">#${tariff.id}</span>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <div>
              <label class="block text-[11px] font-bold text-slate-600 mb-1">Valor (R$)</label>
              <input
                name="price"
                type="number"
                step="0.01"
                min="0"
                required
                value="${escapeHtml(numericPrice)}"
                class="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-sm font-bold text-ocean-900 focus:outline-none focus:ring-2 focus:ring-ocean-600"
              />
            </div>
            <div class="sm:col-span-2">
              <label class="block text-[11px] font-bold text-slate-600 mb-1">Descrição</label>
              <input
                name="description"
                type="text"
                maxlength="255"
                value="${escapeHtml(tariff.description || "")}"
                class="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-ocean-600"
              />
            </div>
          </div>

          <div class="flex flex-wrap items-center justify-between gap-3 pt-1">
            <div class="flex items-center gap-4 text-xs text-slate-700">
              <label class="inline-flex items-center gap-1.5 cursor-pointer">
                <input name="return_included" type="checkbox" ${tariff.return_included ? "checked" : ""} class="rounded border-slate-300 text-ocean-700" />
                Ida e volta
              </label>
              <label class="inline-flex items-center gap-1.5 cursor-pointer">
                <input name="is_active" type="checkbox" ${tariff.is_active ? "checked" : ""} class="rounded border-slate-300 text-ocean-700" />
                Ativa
              </label>
            </div>
            <div class="flex items-center gap-2">
              <button
                type="button"
                data-action="delete-tariff"
                data-id="${tariff.id}"
                data-label="${escapeHtml(tariff.category)}"
                class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-semibold transition-colors"
              >
                <i data-lucide="trash-2" class="w-3.5 h-3.5"></i> Excluir
              </button>
              <button
                type="submit"
                class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-ocean-700 hover:bg-ocean-800 text-white text-xs font-bold transition-colors"
              >
                <i data-lucide="save" class="w-3.5 h-3.5"></i> Salvar
              </button>
            </div>
          </div>
        </form>`;
    })
    .join("");
}

function renderBeachesList() {
  const container = document.getElementById("beaches-admin-list");
  const countEl = document.getElementById("beaches-admin-count");
  if (!container) return;

  if (countEl) {
    countEl.textContent = `${adminState.beaches.length} ${adminState.beaches.length === 1 ? "praia" : "praias"}`;
  }

  if (adminState.beaches.length === 0) {
    container.innerHTML = `<p class="text-xs text-slate-500">Nenhuma praia cadastrada.</p>`;
    return;
  }

  container.innerHTML = adminState.beaches
    .map((beach) => {
      return `
        <form data-beach-id="${beach.id}" class="beach-edit-form rounded-2xl border border-slate-200 bg-ocean-50/40 p-4 space-y-3">
          <div class="flex items-center justify-between gap-2">
            <h3 class="text-sm font-bold text-ocean-950">${escapeHtml(beach.name)}</h3>
            <span class="px-2 py-0.5 rounded-full text-[11px] font-bold bg-white border border-ocean-200 text-ocean-800">
              ${escapeHtml(beach.current_condition || "Monitorada")}
            </span>
          </div>

          <div class="space-y-2.5">
            <div>
              <label class="block text-[11px] font-bold text-slate-600 mb-1">Ventos abrigados</label>
              <input
                name="sheltered_winds"
                type="text"
                maxlength="150"
                value="${escapeHtml(beach.sheltered_winds || "")}"
                placeholder="Ex: Sul, Sudoeste"
                class="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-ocean-600"
              />
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <div>
                <label class="block text-[11px] font-bold text-slate-600 mb-1">Perfil do mar</label>
                <input
                  name="sea_profile"
                  type="text"
                  maxlength="150"
                  value="${escapeHtml(beach.sea_profile || "")}"
                  class="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-ocean-600"
                />
              </div>
              <div>
                <label class="block text-[11px] font-bold text-slate-600 mb-1">Melhor ondulação</label>
                <input
                  name="best_swell_direction"
                  type="text"
                  maxlength="100"
                  value="${escapeHtml(beach.best_swell_direction || "")}"
                  class="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-ocean-600"
                />
              </div>
            </div>

            <div>
              <label class="block text-[11px] font-bold text-slate-600 mb-1">Dica / Descrição</label>
              <textarea
                name="description"
                rows="2"
                class="w-full rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-ocean-600"
              >${escapeHtml(beach.description || "")}</textarea>
            </div>
          </div>

          <div class="flex flex-wrap items-center justify-between gap-3 pt-1">
            <div class="flex items-center gap-4 text-xs text-slate-700">
              <label class="inline-flex items-center gap-1.5 cursor-pointer">
                <input name="has_lifeguard" type="checkbox" ${beach.has_lifeguard ? "checked" : ""} class="rounded border-slate-300 text-ocean-700" />
                Guarda-vidas
              </label>
              <label class="inline-flex items-center gap-1.5 cursor-pointer">
                <input name="has_kiosks" type="checkbox" ${beach.has_kiosks ? "checked" : ""} class="rounded border-slate-300 text-ocean-700" />
                Quiosques
              </label>
            </div>
            <div class="flex items-center gap-2">
              <button
                type="button"
                data-action="delete-beach"
                data-id="${beach.id}"
                data-label="${escapeHtml(beach.name)}"
                class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-semibold transition-colors"
              >
                <i data-lucide="trash-2" class="w-3.5 h-3.5"></i> Excluir
              </button>
              <button
                type="submit"
                class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-ocean-700 hover:bg-ocean-800 text-white text-xs font-bold transition-colors"
              >
                <i data-lucide="save" class="w-3.5 h-3.5"></i> Salvar
              </button>
            </div>
          </div>
        </form>`;
    })
    .join("");
}

// ---------------------------------------------------------------------------
// Renderização: Audiência & Acessos (Chart.js)
// ---------------------------------------------------------------------------

function formatUniqueLabel(count) {
  const num = Number(count || 0);
  return `${num} ${num === 1 ? "visitante único" : "visitantes únicos"}`;
}

function renderTrendChart() {
  const data = adminState.analytics;
  const canvas = document.getElementById("analytics-trend-chart");
  if (!data || !canvas || typeof window.Chart === "undefined") return;

  const isMonthly = adminState.analyticsTrendMode === "monthly";
  const series = isMonthly ? data.monthly_series || [] : data.daily_series || [];
  const labels = series.map((item) => (isMonthly ? item.month : item.date));
  const values = series.map((item) => Number(item.views || 0));

  if (adminState.trendChart) {
    adminState.trendChart.destroy();
  }

  adminState.trendChart = new window.Chart(canvas.getContext("2d"), {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: isMonthly ? "Acessos por mês" : "Acessos por dia",
          data: values,
          borderColor: "#09163A",
          backgroundColor: "rgba(9, 22, 58, 0.12)",
          borderWidth: 2.5,
          fill: true,
          tension: 0.3,
          pointRadius: 3,
          pointBackgroundColor: "#09163A",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { precision: 0 },
        },
      },
    },
  });
}

function renderHourlyChart() {
  const data = adminState.analytics;
  const canvas = document.getElementById("analytics-hourly-chart");
  if (!data || !canvas || typeof window.Chart === "undefined") return;

  const series = data.hourly_distribution || [];
  const labels = series.map((item) => item.hour);
  const values = series.map((item) => Number(item.views || 0));

  if (adminState.hourlyChart) {
    adminState.hourlyChart.destroy();
  }

  adminState.hourlyChart = new window.Chart(canvas.getContext("2d"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Acessos no horário",
          data: values,
          backgroundColor: "#09163A",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
      },
      scales: {
        y: {
          beginAtZero: true,
          ticks: { precision: 0 },
        },
      },
    },
  });
}

function renderAnalyticsDashboard() {
  const data = adminState.analytics;
  if (!data) return;

  const onlineEl = document.getElementById("analytics-online-now");
  const todayViewsEl = document.getElementById("analytics-today-views");
  const todayUniqueEl = document.getElementById("analytics-today-unique");
  const monthViewsEl = document.getElementById("analytics-month-views");
  const monthUniqueEl = document.getElementById("analytics-month-unique");
  const yearViewsEl = document.getElementById("analytics-year-views");
  const yearUniqueEl = document.getElementById("analytics-year-unique");
  const peakHourEl = document.getElementById("analytics-peak-hour");

  if (onlineEl) onlineEl.textContent = String(data.online_now ?? 0);
  if (todayViewsEl) todayViewsEl.textContent = String(data.today_views ?? 0);
  if (todayUniqueEl) todayUniqueEl.textContent = formatUniqueLabel(data.today_unique);
  if (monthViewsEl) monthViewsEl.textContent = String(data.month_views ?? 0);
  if (monthUniqueEl) monthUniqueEl.textContent = formatUniqueLabel(data.month_unique);
  if (yearViewsEl) yearViewsEl.textContent = String(data.year_views ?? 0);
  if (yearUniqueEl) yearUniqueEl.textContent = formatUniqueLabel(data.year_unique);
  if (peakHourEl) peakHourEl.textContent = data.peak_hour_label || "Sem dados suficientes";

  renderTrendChart();
  renderHourlyChart();
}

// ---------------------------------------------------------------------------
// Renderização: Equipe & Parceiros (Apenas Owner)
// ---------------------------------------------------------------------------

function renderTeamList() {
  const container = document.getElementById("team-admin-list");
  const countEl = document.getElementById("team-admin-count");
  if (!container) return;

  if (countEl) {
    countEl.textContent = `${adminState.admins.length} ${adminState.admins.length === 1 ? "conta" : "contas"}`;
  }

  if (adminState.admins.length === 0) {
    container.innerHTML = `<p class="text-xs text-slate-500">Nenhuma conta listada.</p>`;
    return;
  }

  const currentAdminId = adminState.currentAdmin ? adminState.currentAdmin.id : null;

  container.innerHTML = adminState.admins
    .map((acc) => {
      const isOwner = acc.role === "owner";
      const isCurrentUser = currentAdminId !== null && acc.id === currentAdminId;
      const isProtected = isOwner || isCurrentUser;
      const roleLabel = isOwner ? "Dono / Owner" : "Editor Parceiro";
      const roleCls = isOwner
        ? "bg-amber-100 text-amber-900"
        : "bg-ocean-100 text-ocean-800";

      const actionHtml = isProtected
        ? `<span class="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 text-slate-600 border border-slate-200 text-[11px] font-semibold">
             <i data-lucide="shield" class="w-3 h-3"></i> Conta protegida
           </span>`
        : `<button
             type="button"
             data-action="delete-admin"
             data-id="${acc.id}"
             data-label="${escapeHtml(acc.name)}"
             class="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-semibold transition-colors"
           >
             <i data-lucide="user-x" class="w-3.5 h-3.5"></i> Excluir Acesso
           </button>`;

      return `
        <article class="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <h4 class="text-sm font-bold text-slate-900">${escapeHtml(acc.name)}</h4>
              <span class="px-2 py-0.5 rounded-full text-[11px] font-bold ${roleCls}">${roleLabel}</span>
              ${isCurrentUser ? `<span class="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">Você</span>` : ""}
            </div>
            <p class="text-xs text-slate-500 mt-0.5">${escapeHtml(acc.email)}</p>
            <p class="text-[11px] text-slate-400 mt-1">Criado em ${escapeHtml(formatDateTimePtBr(acc.created_at))}</p>
          </div>
          <div class="flex flex-col items-end gap-2 text-[11px] text-slate-500">
            <span class="inline-block px-2 py-0.5 rounded-full font-semibold ${
              acc.is_active ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-700"
            }">
              ${acc.is_active ? "Ativo" : "Inativo"}
            </span>
            ${actionHtml}
          </div>
        </article>`;
    })
    .join("");
}

// ---------------------------------------------------------------------------
// Listeners e Ações
// ---------------------------------------------------------------------------

function bindEvents() {
  // Login
  const loginForm = document.getElementById("login-form");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = document.getElementById("login-email").value.trim();
      const password = document.getElementById("login-password").value;
      const errorBox = document.getElementById("login-error");
      const submitBtn = document.getElementById("login-submit-btn");

      errorBox.classList.add("hidden");
      submitBtn.disabled = true;

      try {
        const res = await adminRequest(
          "/auth/login",
          {
            method: "POST",
            body: JSON.stringify({ email, password }),
          },
          false
        );

        saveToken(res.access_token);
        adminState.currentAdmin = res.admin;
        renderAdminIdentity(res.admin);
        showDashboardView();
        await refreshAllData();
        showToast(`Bem-vindo(a), ${res.admin.name}!`, "success");
      } catch (err) {
        errorBox.textContent = err.message || "Falha ao autenticar.";
        errorBox.classList.remove("hidden");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  // Logout & Atualizar
  const logoutBtn = document.getElementById("logout-btn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", () => {
      clearSession();
      showToast("Você saiu do painel administrativo.", "info");
    });
  }

  const refreshBtn = document.getElementById("refresh-all-btn");
  if (refreshBtn) {
    refreshBtn.addEventListener("click", async () => {
      await refreshAllData();
      showToast("Dados atualizados.", "info");
    });
  }

  // Navegação por Abas
  document.querySelectorAll(".admin-tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      switchTab(btn.dataset.tab);
    });
  });

  // Filtros de Moderação
  document.querySelectorAll(".mod-filter-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      adminState.moderationStatus = btn.dataset.modStatus || "";
      document.querySelectorAll(".mod-filter-btn").forEach((other) => {
        if (other === btn) {
          other.classList.add("bg-white", "text-ocean-800", "shadow-sm", "font-bold");
          other.classList.remove("text-slate-600", "font-semibold");
        } else {
          other.classList.remove("bg-white", "text-ocean-800", "shadow-sm", "font-bold");
          other.classList.add("text-slate-600", "font-semibold");
        }
      });

      try {
        await loadModerationLists();
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      }
    });
  });

  // Delegação de cliques nas listas (Moderação, Notícias, Avisos)
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;

    const action = btn.dataset.action;
    const id = btn.dataset.id;
    if (!action || !id) return;

    try {
      if (action === "approve-event" || action === "reject-event") {
        const nextStatus = action === "approve-event" ? "approved" : "rejected";
        await adminRequest(`/admin/events/${id}`, {
          method: "PATCH",
          body: JSON.stringify({ status: nextStatus }),
        });
        showToast(
          nextStatus === "approved" ? "Evento aprovado e publicado!" : "Evento rejeitado.",
          "success"
        );
        await Promise.all([loadSummary(), loadModerationLists()]);
      } else if (action === "delete-event") {
        if (!window.confirm("Tem certeza que deseja excluir este evento permanentemente?")) return;
        await adminRequest(`/admin/events/${id}`, { method: "DELETE" });
        showToast("Evento excluído.", "info");
        await Promise.all([loadSummary(), loadModerationLists()]);
      } else if (action === "approve-place" || action === "reject-place") {
        const nextStatus = action === "approve-place" ? "approved" : "rejected";
        await adminRequest(`/admin/places/${id}`, {
          method: "PATCH",
          body: JSON.stringify({ status: nextStatus }),
        });
        showToast(
          nextStatus === "approved" ? "Local aprovado e publicado!" : "Local rejeitado.",
          "success"
        );
        await Promise.all([loadSummary(), loadModerationLists()]);
      } else if (action === "delete-place") {
        if (!window.confirm("Tem certeza que deseja excluir este local permanentemente?")) return;
        await adminRequest(`/admin/places/${id}`, { method: "DELETE" });
        showToast("Local excluído.", "info");
        await Promise.all([loadSummary(), loadModerationLists()]);
      } else if (action === "toggle-news") {
        const currentlyActive = btn.dataset.active === "1";
        await adminRequest(`/admin/news/${id}`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: !currentlyActive }),
        });
        showToast(currentlyActive ? "Manchete ocultada." : "Manchete ativada!", "success");
        await Promise.all([loadSummary(), loadNewsList()]);
      } else if (action === "delete-news") {
        if (!window.confirm("Excluir esta manchete?")) return;
        await adminRequest(`/admin/news/${id}`, { method: "DELETE" });
        showToast("Manchete excluída.", "info");
        await Promise.all([loadSummary(), loadNewsList()]);
      } else if (action === "toggle-notice") {
        const currentlyActive = btn.dataset.active === "1";
        await adminRequest(`/admin/notices/${id}`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: !currentlyActive }),
        });
        showToast(currentlyActive ? "Aviso desativado." : "Aviso reativado!", "success");
        await Promise.all([loadSummary(), loadNoticesList()]);
      } else if (action === "delete-notice") {
        if (!window.confirm("Excluir este aviso?")) return;
        await adminRequest(`/admin/notices/${id}`, { method: "DELETE" });
        showToast("Aviso excluído.", "info");
        await Promise.all([loadSummary(), loadNoticesList()]);
      } else if (action === "delete-tariff") {
        const label = btn.dataset.label || "esta modalidade";
        if (!window.confirm(`Tem certeza que deseja excluir a tarifa "${label}"?`)) return;
        await adminRequest(`/admin/ferry/tariffs/${id}`, { method: "DELETE" });
        showToast("Modalidade de tarifa excluída.", "info");
        await loadCityConfig();
      } else if (action === "delete-beach") {
        const label = btn.dataset.label || "esta praia";
        if (!window.confirm(`Tem certeza que deseja excluir a praia "${label}" do painel e do clima?`)) return;
        await adminRequest(`/admin/beaches/${id}`, { method: "DELETE" });
        showToast("Praia excluída.", "info");
        await loadCityConfig();
      } else if (action === "delete-admin") {
        const label = btn.dataset.label || "este parceiro";
        if (!window.confirm(`Tem certeza que deseja revogar e excluir o acesso de "${label}"?`)) return;
        await adminRequest(`/auth/admins/${id}`, { method: "DELETE" });
        showToast("Acesso de editor parceiro excluído.", "info");
        await loadTeamList();
      } else if (action === "toggle-route") {
        const currentlyActive = btn.dataset.active === "1";
        await adminRequest(`/admin/routes/${id}`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: !currentlyActive }),
        });
        showToast(currentlyActive ? "Trecho pausado." : "Trecho ativado!", "success");
        await loadCityConfig();
      } else if (action === "delete-route") {
        const label = btn.dataset.label || "este trecho";
        if (!window.confirm(`Tem certeza que deseja excluir o trecho "${label}"?`)) return;
        await adminRequest(`/admin/routes/${id}`, { method: "DELETE" });
        showToast("Trecho excluído.", "info");
        await loadCityConfig();
      }
      refreshIcons();
    } catch (err) {
      if (err.status !== 401) showToast(err.message || "Falha ao executar ação.", "error");
    }
  });

  // Criar Manchete
  const newsForm = document.getElementById("news-form");
  if (newsForm) {
    newsForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const submitBtn = document.getElementById("news-submit-btn");
      submitBtn.disabled = true;

      const payload = {
        title: document.getElementById("news-title").value.trim(),
        source_url: document.getElementById("news-source-url").value.trim(),
        source_name: document.getElementById("news-source-name").value.trim() || "Agora Laguna",
        image_url: document.getElementById("news-image-url").value.trim() || null,
        summary: document.getElementById("news-summary").value.trim() || null,
        is_active: document.getElementById("news-is-active").checked,
      };

      try {
        await adminRequest("/admin/news", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        newsForm.reset();
        document.getElementById("news-source-name").value = "Agora Laguna";
        document.getElementById("news-is-active").checked = true;
        showToast("Manchete publicada com sucesso!", "success");
        await Promise.all([loadSummary(), loadNewsList()]);
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  // Criar Aviso / Comunicado
  const noticeForm = document.getElementById("notice-form");
  if (noticeForm) {
    noticeForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const submitBtn = document.getElementById("notice-submit-btn");
      submitBtn.disabled = true;

      const baseMsg = document.getElementById("notice-message").value.trim();
      const contact = document.getElementById("notice-contact").value.trim();
      const fullMessage = contact ? `${baseMsg}\nEndereço/Contato: ${contact}` : baseMsg;

      const validUntilRaw = document.getElementById("notice-valid-until").value;
      const validUntil = validUntilRaw ? new Date(validUntilRaw).toISOString() : null;

      const payload = {
        title: document.getElementById("notice-title").value.trim(),
        category: document.getElementById("notice-category").value || null,
        priority: document.getElementById("notice-priority").value || "normal",
        message: fullMessage,
        valid_until: validUntil,
        is_active: true,
      };

      try {
        await adminRequest("/admin/notices", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        noticeForm.reset();
        showToast("Aviso publicado!", "success");
        await Promise.all([loadSummary(), loadNoticesList()]);
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  // Seletor do Gráfico de Tendência de Audiência (14 dias vs Meses do Ano)
  document.querySelectorAll("[data-trend-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      adminState.analyticsTrendMode = btn.dataset.trendMode === "monthly" ? "monthly" : "daily";
      document.querySelectorAll("[data-trend-mode]").forEach((other) => {
        if (other === btn) {
          other.classList.add("bg-white", "text-ocean-800", "shadow-sm", "font-bold");
          other.classList.remove("text-slate-600", "font-semibold");
        } else {
          other.classList.remove("bg-white", "text-ocean-800", "shadow-sm", "font-bold");
          other.classList.add("text-slate-600", "font-semibold");
        }
      });
      renderTrendChart();
    });
  });

  // Edição inline de Trechos, Tarifas da Balsa e Praias (delegação de submit)
  document.addEventListener("submit", async (e) => {
    const routeForm = e.target.closest("form.route-edit-form");
    if (routeForm) {
      e.preventDefault();
      const routeId = routeForm.dataset.routeId;
      const orderVal = parseInt(routeForm.elements.display_order.value, 10);
      const payload = {
        name: routeForm.elements.name.value.trim(),
        subtitle: routeForm.elements.subtitle.value.trim() || null,
        category: routeForm.elements.category.value || "balsa",
        display_order: Number.isFinite(orderVal) ? orderVal : 0,
      };

      try {
        await adminRequest(`/admin/routes/${routeId}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        showToast("Trecho atualizado com sucesso!", "success");
        await loadCityConfig();
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      }
      return;
    }

    const tariffForm = e.target.closest("form.tariff-edit-form");
    if (tariffForm) {
      e.preventDefault();
      const tariffId = tariffForm.dataset.tariffId;
      const priceVal = Number(tariffForm.elements.price.value);
      const payload = {
        price: Number.isFinite(priceVal) ? priceVal.toFixed(2) : "0.00",
        description: tariffForm.elements.description.value.trim() || null,
        return_included: tariffForm.elements.return_included.checked,
        is_active: tariffForm.elements.is_active.checked,
      };

      try {
        await adminRequest(`/admin/ferry/tariffs/${tariffId}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        showToast("Tarifa atualizada com sucesso!", "success");
        await loadCityConfig();
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      }
      return;
    }

    const beachForm = e.target.closest("form.beach-edit-form");
    if (beachForm) {
      e.preventDefault();
      const beachId = beachForm.dataset.beachId;
      const payload = {
        sheltered_winds: beachForm.elements.sheltered_winds.value.trim() || null,
        sea_profile: beachForm.elements.sea_profile.value.trim() || null,
        best_swell_direction: beachForm.elements.best_swell_direction.value.trim() || null,
        description: beachForm.elements.description.value.trim() || null,
        has_lifeguard: beachForm.elements.has_lifeguard.checked,
        has_kiosks: beachForm.elements.has_kiosks.checked,
      };

      try {
        await adminRequest(`/admin/beaches/${beachId}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        showToast("Informações da praia atualizadas!", "success");
        await loadCityConfig();
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      }
    }
  });

  // Criar Novo Trecho Monitorado
  const routeCreateForm = document.getElementById("route-create-form");
  if (routeCreateForm) {
    routeCreateForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const submitBtn = document.getElementById("new-route-submit-btn");
      submitBtn.disabled = true;

      const orderVal = parseInt(document.getElementById("new-route-order").value, 10);
      const payload = {
        name: document.getElementById("new-route-name").value.trim(),
        subtitle: document.getElementById("new-route-subtitle").value.trim() || null,
        category: document.getElementById("new-route-category").value || "balsa",
        display_order: Number.isFinite(orderVal) ? orderVal : 0,
        is_active: document.getElementById("new-route-active").checked,
      };

      try {
        await adminRequest("/admin/routes", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        routeCreateForm.reset();
        document.getElementById("new-route-order").value = "0";
        document.getElementById("new-route-active").checked = true;
        showToast("Novo trecho adicionado e ativo!", "success");
        await loadCityConfig();
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  // Criar Nova Modalidade de Tarifa da Balsa
  const tariffCreateForm = document.getElementById("tariff-create-form");
  if (tariffCreateForm) {
    tariffCreateForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const submitBtn = document.getElementById("new-tariff-submit-btn");
      submitBtn.disabled = true;

      const priceVal = Number(document.getElementById("new-tariff-price").value);
      const orderVal = parseInt(document.getElementById("new-tariff-order").value, 10);

      const payload = {
        category: document.getElementById("new-tariff-category").value.trim(),
        price: Number.isFinite(priceVal) ? priceVal.toFixed(2) : "0.00",
        description: document.getElementById("new-tariff-description").value.trim() || null,
        display_order: Number.isFinite(orderVal) ? orderVal : 0,
        return_included: document.getElementById("new-tariff-return").checked,
        is_active: document.getElementById("new-tariff-active").checked,
      };

      try {
        await adminRequest("/admin/ferry/tariffs", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        tariffCreateForm.reset();
        document.getElementById("new-tariff-order").value = "0";
        document.getElementById("new-tariff-active").checked = true;
        showToast("Modalidade de tarifa adicionada!", "success");
        await loadCityConfig();
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  // Cadastrar Nova Praia
  const beachCreateForm = document.getElementById("beach-create-form");
  if (beachCreateForm) {
    beachCreateForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const submitBtn = document.getElementById("new-beach-submit-btn");
      submitBtn.disabled = true;

      const neighborhood = document.getElementById("new-beach-neighborhood").value.trim();
      const rawDesc = document.getElementById("new-beach-description").value.trim();
      const combinedDesc =
        neighborhood && rawDesc
          ? `Bairro/Região: ${neighborhood}. ${rawDesc}`
          : neighborhood
          ? `Bairro/Região: ${neighborhood}.`
          : rawDesc || null;

      const orderVal = parseInt(document.getElementById("new-beach-order").value, 10);

      const payload = {
        name: document.getElementById("new-beach-name").value.trim(),
        description: combinedDesc,
        sheltered_winds: document.getElementById("new-beach-winds").value.trim() || null,
        sea_profile: document.getElementById("new-beach-sea-profile").value.trim() || null,
        best_swell_direction: document.getElementById("new-beach-swell").value.trim() || null,
        display_order: Number.isFinite(orderVal) ? orderVal : 0,
        has_lifeguard: document.getElementById("new-beach-lifeguard").checked,
        has_kiosks: document.getElementById("new-beach-kiosks").checked,
      };

      try {
        await adminRequest("/admin/beaches", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        beachCreateForm.reset();
        document.getElementById("new-beach-order").value = "0";
        document.getElementById("new-beach-lifeguard").checked = true;
        document.getElementById("new-beach-kiosks").checked = true;
        showToast("Praia cadastrada e conectada ao clima!", "success");
        await loadCityConfig();
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  // Criar Novo Admin / Editor Parceiro (Owner)
  const teamForm = document.getElementById("team-form");
  if (teamForm) {
    teamForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const submitBtn = document.getElementById("team-submit-btn");
      submitBtn.disabled = true;

      const payload = {
        name: document.getElementById("team-name").value.trim(),
        email: document.getElementById("team-email").value.trim(),
        role: document.getElementById("team-role").value || "partner_editor",
        password: document.getElementById("team-password").value,
      };

      try {
        await adminRequest("/auth/admins", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        teamForm.reset();
        document.getElementById("team-role").value = "partner_editor";
        showToast("Conta criada com sucesso!", "success");
        await loadTeamList();
        refreshIcons();
      } catch (err) {
        if (err.status !== 401) showToast(err.message, "error");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }
}

// ---------------------------------------------------------------------------
// Inicialização
// ---------------------------------------------------------------------------

async function initAdminPanel() {
  bindEvents();
  refreshIcons();

  const token = getStoredToken();
  if (!token) {
    showLoginView();
    return;
  }

  adminState.token = token;
  try {
    const me = await adminRequest("/auth/me");
    adminState.currentAdmin = me;
    renderAdminIdentity(me);
    showDashboardView();
    await refreshAllData();
  } catch (err) {
    if (err.status !== 401) {
      showLoginView(err.message || "Não foi possível validar sua sessão.");
    }
  }
}

document.addEventListener("DOMContentLoaded", initAdminPanel);
