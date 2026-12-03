document.addEventListener("DOMContentLoaded", () => {
  const PRIORITY_ROUTE_ORDER = [
    "Travessia da Balsa (Centro / Porto ↔ Ponta da Barra)",
    "Acesso Principal BR-101 / Av. Colombo Machado Salles",
    "Centro Histórico & Mercado Público",
    "Magalhães & Orla da Lagoa",
    "Mar Grosso & Molhes da Barra",
  ];
  const INITIAL_VISIBLE_ROUTES_COUNT = 5;

  const state = {
    tariffs: [],
    routes: [],
    showAllRoutes: false,
    activeEventFilter: "all",
    activeNoticeFilter: "",
    placesSearchTimer: null,
  };

  function escapeHtml(text) {
    if (text === null || text === undefined) return "";
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function safeUrl(url) {
    if (!url || typeof url !== "string") return null;
    const trimmed = url.trim();
    if (!/^https?:\/\//i.test(trimmed)) return null;
    try {
      const parsed = new URL(trimmed);
      if (parsed.protocol === "http:" || parsed.protocol === "https:") {
        return trimmed;
      }
    } catch {
      return null;
    }
    return null;
  }

  function optionalText(value) {
    if (value === null || value === undefined) return null;
    const trimmed = String(value).trim();
    return trimmed.length > 0 ? trimmed : null;
  }

  function formatCurrencyBRL(value) {
    const num = Number(value);
    if (Number.isNaN(num)) return "R$ --";
    if (num === 0) return "Gratuito";
    return num.toLocaleString("pt-BR", {
      style: "currency",
      currency: "BRL",
    });
  }

  function formatFerryTariffPrice(value) {
    const num = Number(value);
    if (value === null || value === undefined || Number.isNaN(num)) return "R$ --";
    if (num === 0) return "LIVRE";
    return num.toLocaleString("pt-BR", {
      style: "currency",
      currency: "BRL",
    });
  }

  function formatDateParts(isoString) {
    if (!isoString) return { day: "--", month: "---", time: "--:--", full: "" };
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return { day: "--", month: "---", time: "--:--", full: "" };

    const day = date.toLocaleDateString("pt-BR", { day: "2-digit" });
    const month = date
      .toLocaleDateString("pt-BR", { month: "short" })
      .replace(".", "")
      .toUpperCase();
    const time = date.toLocaleTimeString("pt-BR", {
      hour: "2-digit",
      minute: "2-digit",
    });
    const full = date.toLocaleDateString("pt-BR", {
      weekday: "short",
      day: "2-digit",
      month: "2-digit",
    });
    return { day, month, time, full };
  }

  function formatRelativeTime(isoString) {
    if (!isoString) return "";
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return "";
    const diffMinutes = Math.max(0, Math.floor((Date.now() - date.getTime()) / 60000));
    if (diffMinutes < 1) return "agora";
    if (diffMinutes < 60) return `há ${diffMinutes} min`;
    const diffHours = Math.floor(diffMinutes / 60);
    if (diffHours < 24) return `há ${diffHours}h`;
    return date.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" });
  }

  function refreshIcons() {
    if (window.lucide && typeof window.lucide.createIcons === "function") {
      window.lucide.createIcons();
    }
  }

  function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    if (!container) return;

    const styles = {
      success: "bg-emerald-700 text-white border-emerald-600",
      warning: "bg-amber-600 text-white border-amber-500",
      error: "bg-rose-700 text-white border-rose-600",
      info: "bg-ocean-900 text-white border-ocean-800",
    };

    const toast = document.createElement("div");
    toast.className = `pointer-events-auto rounded-2xl border px-4 py-3 text-sm font-semibold shadow-lg animate-fade-up flex items-start gap-2.5 ${
      styles[type] || styles.info
    }`;
    toast.innerHTML = `<span class="flex-1">${escapeHtml(message)}</span>`;

    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.25s ease";
      setTimeout(() => toast.remove(), 250);
    }, 4200);
  }

  function renderWeatherDashboard(data) {
    if (!data || typeof data !== "object") {
      throw new Error("Dados meteorológicos indisponíveis no momento.");
    }

    const weather = data.weather || {};
    const marine = data.marine || {};
    const beaches = Array.isArray(data.beach_recommendations) ? data.beach_recommendations : [];

    const tempEl = document.getElementById("weather-temp");
    const descEl = document.getElementById("weather-desc");
    const windEl = document.getElementById("weather-wind");
    const waveEl = document.getElementById("weather-wave");
    const periodEl = document.getElementById("weather-wave-period");
    const heroSummaryEl = document.getElementById("hero-weather-summary");
    const updatedLabelEl = document.getElementById("last-updated-label");
    const beachesListEl = document.getElementById("beaches-list");

    const tempText =
      weather.temperature_celsius !== null && weather.temperature_celsius !== undefined
        ? `${Number(weather.temperature_celsius).toFixed(1)} °C`
        : "-- °C";
    const windSpeed =
      weather.wind_speed_kmh !== null && weather.wind_speed_kmh !== undefined
        ? `${Number(weather.wind_speed_kmh).toFixed(0)} km/h`
        : "-- km/h";
    const windDir = weather.wind_direction_cardinal || "";
    const waveHeight =
      marine.wave_height_meters !== null && marine.wave_height_meters !== undefined
        ? `${Number(marine.wave_height_meters).toFixed(1)} m`
        : "-- m";
    const waveDir = marine.wave_direction_cardinal || "";
    const wavePeriod =
      marine.wave_period_seconds !== null && marine.wave_period_seconds !== undefined
        ? `${Number(marine.wave_period_seconds).toFixed(1)} s`
        : "-- s";

    tempEl.textContent = tempText;
    descEl.textContent = weather.weather_description || "Sem leitura atual";
    windEl.textContent = windDir ? `${windSpeed} (${windDir})` : windSpeed;
    waveEl.textContent = waveDir ? `${waveHeight} (${waveDir})` : waveHeight;
    periodEl.textContent = wavePeriod;

    const topBeach = beaches.find((b) => b.condition === "Ideal hoje") || beaches[0];
    if (topBeach && topBeach.beach && topBeach.beach.name) {
      heroSummaryEl.innerHTML = `
        <span class="font-bold">${escapeHtml(tempText)}</span> • Vento ${escapeHtml(windDir || "--")} (${escapeHtml(windSpeed)})
        • Praia destaque: <strong class="text-emerald-300">${escapeHtml(topBeach.beach.name)}</strong>
      `;
    } else {
      heroSummaryEl.textContent = `${tempText} • Vento ${windSpeed}${windDir ? ` ${windDir}` : ""}`;
    }

    if (data?.timestamp) {
      const { time } = formatDateParts(data.timestamp);
      updatedLabelEl.textContent = `Atualizado às ${time}`;
    }

    if (beaches.length === 0) {
      beachesListEl.innerHTML = `
        <div class="p-4 rounded-2xl bg-slate-50 text-sm text-slate-500 text-center">
          Nenhuma praia cadastrada no momento.
        </div>`;
      return;
    }

    beachesListEl.innerHTML = beaches
      .map((item) => {
        const beach = item.beach || {};
        const badgeStyles = {
          "Ideal hoje": "bg-emerald-100 text-emerald-800 border-emerald-200",
          Moderada: "bg-amber-100 text-amber-800 border-amber-200",
          "Vento direto": "bg-rose-100 text-rose-800 border-rose-200",
        };
        const badgeClass = badgeStyles[item.condition] || "bg-slate-100 text-slate-700 border-slate-200";

        return `
          <div class="rounded-2xl border border-slate-200/80 bg-slate-50/70 p-3.5 hover:bg-white hover:border-ocean-200 transition-colors">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex items-center gap-2">
                <span class="font-bold text-sm text-slate-900">${escapeHtml(beach.name)}</span>
                ${
                  beach.has_lifeguard
                    ? '<span class="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-sky-100 text-sky-800" title="Posto de guarda-vidas">Guarda-vidas</span>'
                    : ""
                }
              </div>
              <span class="text-xs font-bold px-2.5 py-0.5 rounded-full border ${badgeClass}">
                ${escapeHtml(item.condition)}
              </span>
            </div>
            <p class="text-xs text-slate-600 mt-1.5 leading-relaxed">
              ${escapeHtml(item.recommendation_reason)}
            </p>
            ${
              item.sheltered_winds
                ? `<p class="text-[11px] text-slate-500 mt-1"><strong class="text-slate-700">Abrigo:</strong> ${escapeHtml(item.sheltered_winds)}</p>`
                : ""
            }
          </div>
        `;
      })
      .join("");
    refreshIcons();
  }

  async function loadWeather() {
    try {
      const data = await RadarApi.getWeatherDashboard();
      renderWeatherDashboard(data);
    } catch (error) {
      document.getElementById("weather-desc").textContent = "Indisponível";
      document.getElementById("beaches-list").innerHTML = `
        <div class="p-4 rounded-2xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
          ${escapeHtml(error.message)}
        </div>`;
      document.getElementById("hero-weather-summary").textContent = "Clima indisponível no momento";
    }
  }

  function updateSelectedTariffDisplay() {
    const selectEl = document.getElementById("ferry-tariff-select");
    const priceEl = document.getElementById("ferry-tariff-price");
    const descEl = document.getElementById("ferry-tariff-desc");
    const residentBoxEl = document.getElementById("ferry-resident-tariff-box");
    const residentPriceEl = document.getElementById("ferry-resident-tariff-price");
    const selectedId = Number(selectEl.value);

    const found = state.tariffs.find((t) => t.id === selectedId);
    if (!found) {
      priceEl.textContent = "R$ --";
      descEl.textContent = "Selecione o tipo de veículo para consultar o valor.";
      if (residentBoxEl) residentBoxEl.classList.add("hidden");
      return;
    }

    priceEl.textContent = formatFerryTariffPrice(found.price);

    const hasResident =
      found.resident_price !== null &&
      found.resident_price !== undefined &&
      Number(found.resident_price) > 0;
    if (residentBoxEl && residentPriceEl) {
      if (hasResident) {
        residentPriceEl.textContent = formatFerryTariffPrice(found.resident_price);
        residentBoxEl.classList.remove("hidden");
      } else {
        residentBoxEl.classList.add("hidden");
      }
    }

    const baseDesc = found.description || found.category;
    const hasCrossingInfo = /travessia|passageiro|unidade/i.test(baseDesc);
    const returnNote = found.return_included
      ? " (ida e volta)"
      : hasCrossingInfo
      ? ""
      : " (por travessia)";
    descEl.textContent = `${baseDesc}${returnNote}`;
  }

  async function loadFerryTariffs() {
    const selectEl = document.getElementById("ferry-tariff-select");
    try {
      const tariffs = await RadarApi.getFerryTariffs();
      state.tariffs = Array.isArray(tariffs) ? tariffs : [];

      if (state.tariffs.length === 0) {
        selectEl.innerHTML = `<option value="">Nenhuma tarifa cadastrada</option>`;
        updateSelectedTariffDisplay();
        return;
      }

      selectEl.innerHTML = state.tariffs
        .map(
          (t) =>
            `<option value="${Number(t.id)}">${escapeHtml(t.category)} — ${escapeHtml(formatFerryTariffPrice(t.price))}</option>`
        )
        .join("");

      updateSelectedTariffDisplay();
    } catch (error) {
      selectEl.innerHTML = `<option value="">Erro ao carregar tarifas</option>`;
      document.getElementById("ferry-tariff-desc").textContent = error.message;
    }
  }

  function mapRouteStatusBadge(rawStatus) {
    switch (rawStatus) {
      case "free":
        return { label: "Livre", cls: "bg-emerald-100 text-emerald-800" };
      case "moderate":
        return { label: "Moderada", cls: "bg-amber-100 text-amber-800" };
      case "heavy":
        return { label: "Longa", cls: "bg-rose-100 text-rose-800" };
      default:
        return { label: "Sem relatos (Livre)", cls: "bg-slate-100 text-slate-700" };
    }
  }

  function sortRoutesByPriority(routes) {
    if (!Array.isArray(routes)) return [];
    const priorityMap = new Map(
      PRIORITY_ROUTE_ORDER.map((name, idx) => [name.toLowerCase(), idx])
    );
    return [...routes].sort((a, b) => {
      const aKey = (a.name || "").trim().toLowerCase();
      const bKey = (b.name || "").trim().toLowerCase();
      const aRank = priorityMap.has(aKey) ? priorityMap.get(aKey) : PRIORITY_ROUTE_ORDER.length;
      const bRank = priorityMap.has(bKey) ? priorityMap.get(bKey) : PRIORITY_ROUTE_ORDER.length;
      return aRank - bRank;
    });
  }

  function updateRoutesToggleButton(totalCount) {
    const toggleBtn = document.getElementById("toggle-routes-btn");
    const labelEl = document.getElementById("toggle-routes-label");
    const iconEl = document.getElementById("toggle-routes-icon");
    if (!toggleBtn) return;

    if (totalCount <= INITIAL_VISIBLE_ROUTES_COUNT) {
      toggleBtn.classList.add("hidden");
      return;
    }

    toggleBtn.classList.remove("hidden");
    if (labelEl) {
      labelEl.textContent = state.showAllRoutes
        ? "Mostrar apenas principais"
        : `Ver todos os bairros e trechos (${totalCount})`;
    }
    if (iconEl) {
      iconEl.setAttribute("data-lucide", state.showAllRoutes ? "chevron-up" : "chevron-down");
    }
  }

  function renderMonitoredRoutes(routes) {
    const container = document.getElementById("routes-status-list");
    if (!container) return;

    const sortedRoutes = sortRoutesByPriority(routes);
    state.routes = sortedRoutes;

    if (sortedRoutes.length === 0) {
      updateRoutesToggleButton(0);
      container.innerHTML = `
        <div class="rounded-2xl border border-dashed border-slate-300 p-4 bg-white text-xs text-slate-500 text-center">
          Nenhum trecho monitorado ativo no momento.
        </div>`;
      return;
    }

    updateRoutesToggleButton(sortedRoutes.length);
    const visibleRoutes = state.showAllRoutes
      ? sortedRoutes
      : sortedRoutes.slice(0, INITIAL_VISIBLE_ROUTES_COUNT);

    container.innerHTML = visibleRoutes
      .map((route) => {
        const badge = mapRouteStatusBadge(route.status);
        const count = route.total_reports_last_2h ?? 0;
        const reportsLabel = `${count} ${count === 1 ? "relato" : "relatos"} (2h)`;
        const timeLabel = route.latest_report_time
          ? `Último ${formatRelativeTime(route.latest_report_time)}`
          : "";
        const categoryChip =
          route.category === "transito"
            ? `<span class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-sky-100 text-sky-800">Trânsito</span>`
            : `<span class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">Balsa</span>`;

        return `
          <div class="rounded-2xl border border-slate-200 p-3.5 bg-white">
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="flex flex-wrap items-center gap-1.5">
                  <span class="text-sm font-bold text-slate-900 leading-snug">${escapeHtml(route.name)}</span>
                  ${categoryChip}
                </div>
                ${
                  route.subtitle
                    ? `<p class="text-[11px] text-slate-500 mt-0.5">${escapeHtml(route.subtitle)}</p>`
                    : ""
                }
              </div>
              <span class="text-xs font-bold px-2.5 py-0.5 rounded-full shrink-0 whitespace-nowrap ${badge.cls}">
                ${escapeHtml(route.status_label || badge.label)}
              </span>
            </div>

            <p class="mt-1.5 text-xs text-slate-600 leading-relaxed">
              ${escapeHtml(route.status_message || "")}
            </p>

            <div class="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-500">
              <span>${escapeHtml(reportsLabel)}</span>
              ${timeLabel ? `<span class="text-slate-400">${escapeHtml(timeLabel)}</span>` : ""}
            </div>

            <div class="mt-2.5 pt-2 border-t border-slate-100">
              <span class="block text-[11px] font-semibold text-slate-500 mb-1.5">Como está o trecho agora? (1 clique)</span>
              <div class="grid grid-cols-3 gap-1.5">
                <button
                  type="button"
                  data-route-report
                  data-route-id="${Number(route.route_id)}"
                  data-queue-status="free"
                  class="px-2 py-2 rounded-lg text-xs font-semibold whitespace-nowrap bg-emerald-50 text-emerald-700 hover:bg-emerald-100 border border-emerald-200 transition-colors"
                >
                  Livre
                </button>
                <button
                  type="button"
                  data-route-report
                  data-route-id="${Number(route.route_id)}"
                  data-queue-status="moderate"
                  class="px-2 py-2 rounded-lg text-xs font-semibold whitespace-nowrap bg-amber-50 text-amber-700 hover:bg-amber-100 border border-amber-200 transition-colors"
                >
                  Moderada
                </button>
                <button
                  type="button"
                  data-route-report
                  data-route-id="${Number(route.route_id)}"
                  data-queue-status="heavy"
                  class="px-2 py-2 rounded-lg text-xs font-semibold whitespace-nowrap bg-rose-50 text-rose-700 hover:bg-rose-100 border border-rose-200 transition-colors"
                >
                  Longa
                </button>
              </div>
            </div>
          </div>`;
      })
      .join("");

    refreshIcons();
  }

  async function loadFerryStatus() {
    const overallEl = document.getElementById("ferry-overall-badge");
    try {
      const data = await RadarApi.getFerryStatus();
      const overallLabel = data?.overall_label || "Trânsito e Travessia Fluindo Normalmente";
      const overallTone = data?.overall_status || "green";

      overallEl.textContent = overallLabel;
      if (overallTone === "red") {
        overallEl.className = "text-xs font-bold px-2.5 py-1 rounded-full bg-rose-100 text-rose-800 text-right";
      } else if (overallTone === "amber") {
        overallEl.className = "text-xs font-bold px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 text-right";
      } else {
        overallEl.className = "text-xs font-bold px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-right";
      }

      renderMonitoredRoutes(data?.routes || []);
    } catch (error) {
      overallEl.textContent = "Indisponível";
      overallEl.className = "text-xs font-bold px-2.5 py-1 rounded-full bg-rose-100 text-rose-700 text-right";
      const listEl = document.getElementById("routes-status-list");
      if (listEl) {
        listEl.innerHTML = `
          <div class="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700 text-center">
            ${escapeHtml(error.message)}
          </div>`;
      }
    }
  }

  async function handleFerryReportClick(button) {
    const routeId = Number(button.dataset.routeId);
    const queueStatus = button.dataset.queueStatus;
    if (!routeId || !queueStatus) return;

    const originalText = button.textContent;
    button.disabled = true;
    button.textContent = "Enviando...";

    try {
      await RadarApi.submitFerryReport({
        route_id: routeId,
        queue_status: queueStatus,
      });
      showToast("Obrigado! Seu relato foi registrado no Radar Laguna.", "success");
      await loadFerryStatus();
    } catch (error) {
      showToast(error.message, error.status === 429 ? "warning" : "error");
    } finally {
      button.disabled = false;
      button.textContent = originalText;
    }
  }

  function isFreeTicketInfo(ticketInfo) {
    if (!ticketInfo) return false;
    const lower = ticketInfo.toLowerCase();
    return ["gratuit", "grátis", "gratis", "free", "aberto", "franca", "0,00"].some((kw) =>
      lower.includes(kw)
    ) || lower.trim() === "0";
  }

  function formatCategoryLabel(category) {
    const map = {
      musica: "Festas & Música",
      festas: "Festas & Música",
      show: "Festas & Música",
      cultura: "Feiras & Cultura",
      gastronomia: "Gastronomia",
      feira: "Feiras & Cultura",
      esporte: "Esporte",
      comunidade: "Comunidade",
      ponto_turistico: "Ponto Turístico",
      hospedagem: "Hospedagem",
      comercio: "Comércio",
    };
    return map[(category || "").toLowerCase()] || category || "Geral";
  }

  function renderEvents(events) {
    const gridEl = document.getElementById("events-grid");
    const emptyEl = document.getElementById("events-empty");

    if (!events || events.length === 0) {
      gridEl.innerHTML = "";
      emptyEl.classList.remove("hidden");
      return;
    }

    emptyEl.classList.add("hidden");
    gridEl.innerHTML = events
      .map((ev) => {
        const { day, month, time } = formatDateParts(ev.start_date);
        const free = isFreeTicketInfo(ev.ticket_info);
        const ticketBadge = ev.ticket_info
          ? `<span class="text-[11px] font-bold px-2.5 py-0.5 rounded-full ${
              free ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"
            }">${escapeHtml(ev.ticket_info)}</span>`
          : "";

        const mapQuery = encodeURIComponent(`${ev.location_name} ${ev.address || ""} Laguna SC`);
        const mapUrl = `https://www.google.com/maps/search/?api=1&query=${mapQuery}`;
        const externalLink = safeUrl(ev.source_url);

        return `
          <article class="coastal-card bg-white rounded-3xl border border-slate-200/90 p-5 flex flex-col justify-between shadow-sm">
            <div>
              <div class="flex items-start justify-between gap-3">
                <div class="flex items-center gap-3">
                  <div class="w-12 h-14 rounded-2xl bg-ocean-50 border border-ocean-100 flex flex-col items-center justify-center shrink-0">
                    <span class="text-lg font-extrabold text-ocean-900 leading-none">${escapeHtml(day)}</span>
                    <span class="text-[10px] font-bold text-ocean-700 mt-1">${escapeHtml(month)}</span>
                  </div>
                  <div>
                    <div class="flex flex-wrap items-center gap-1.5">
                      <span class="text-[11px] font-bold uppercase tracking-wide text-ocean-700">
                        ${escapeHtml(formatCategoryLabel(ev.category))}
                      </span>
                      <span class="text-slate-300">•</span>
                      <span class="text-xs font-semibold text-slate-500">${escapeHtml(time)}</span>
                    </div>
                    <h3 class="text-base font-extrabold text-slate-900 mt-1 leading-snug">
                      ${escapeHtml(ev.title)}
                    </h3>
                  </div>
                </div>
              </div>

              ${
                ev.description
                  ? `<p class="text-xs sm:text-sm text-slate-600 mt-3 line-clamp-3 leading-relaxed">${escapeHtml(ev.description)}</p>`
                  : ""
              }

              <div class="mt-4 space-y-1.5 text-xs text-slate-500">
                <div class="flex items-start gap-1.5">
                  <i data-lucide="map-pin" class="w-3.5 h-3.5 text-ocean-700 shrink-0 mt-0.5"></i>
                  <span>
                    <strong class="text-slate-700">${escapeHtml(ev.location_name)}</strong>
                    ${ev.address ? ` — ${escapeHtml(ev.address)}` : ""}
                  </span>
                </div>
              </div>
            </div>

            <div class="mt-4 pt-3.5 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
              <div>${ticketBadge}</div>
              <div class="flex items-center gap-2">
                <a
                  href="${mapUrl}"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-700 transition-colors"
                >
                  <i data-lucide="navigation" class="w-3.5 h-3.5"></i>
                  Mapa
                </a>
                ${
                  externalLink
                    ? `<a
                        href="${escapeHtml(externalLink)}"
                        target="_blank"
                        rel="noopener noreferrer"
                        class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-ocean-700 hover:bg-ocean-800 text-white transition-colors"
                      >
                        Ingressos
                        <i data-lucide="external-link" class="w-3 h-3"></i>
                      </a>`
                    : ""
                }
              </div>
            </div>
          </article>
        `;
      })
      .join("");

    refreshIcons();
  }

  async function loadEvents(filterKey = state.activeEventFilter) {
    state.activeEventFilter = filterKey;
    const gridEl = document.getElementById("events-grid");

    document.querySelectorAll("[data-event-filter]").forEach((btn) => {
      const isSelected = btn.dataset.eventFilter === filterKey;
      btn.className = isSelected
        ? "px-3.5 py-1.5 rounded-full text-xs font-semibold bg-ocean-700 text-white shadow-sm transition-colors"
        : "px-3.5 py-1.5 rounded-full text-xs font-semibold bg-white text-slate-700 border border-slate-200 hover:bg-slate-100 transition-colors";
    });

    try {
      const queryParams = {};
      if (filterKey === "weekend") queryParams.weekend_only = true;
      if (filterKey === "free") queryParams.is_free = true;

      let events = await RadarApi.getEvents(queryParams);
      if (!Array.isArray(events)) events = [];

      if (filterKey === "music") {
        events = events.filter((ev) =>
          ["musica", "música", "festas", "festa", "show"].includes((ev.category || "").toLowerCase())
        );
      } else if (filterKey === "culture") {
        events = events.filter((ev) =>
          ["cultura", "gastronomia", "feira", "feiras", "cultural"].includes((ev.category || "").toLowerCase())
        );
      }

      renderEvents(events);
    } catch (error) {
      gridEl.innerHTML = `
        <div class="col-span-full p-6 rounded-3xl bg-rose-50 border border-rose-200 text-center text-sm text-rose-700">
          ${escapeHtml(error.message)}
        </div>`;
    }
  }

  function renderPlaces(places) {
    const gridEl = document.getElementById("places-grid");
    const emptyEl = document.getElementById("places-empty");

    if (!places || places.length === 0) {
      gridEl.innerHTML = "";
      emptyEl.classList.remove("hidden");
      return;
    }

    emptyEl.classList.add("hidden");
    gridEl.innerHTML = places
      .map((place) => {
        const website = safeUrl(place.website_url);
        const mapQuery = encodeURIComponent(`${place.name} ${place.neighborhood} Laguna SC`);
        const mapUrl = `https://www.google.com/maps/search/?api=1&query=${mapQuery}`;

        return `
          <article class="coastal-card bg-white rounded-3xl border border-slate-200/90 p-5 flex flex-col justify-between shadow-sm">
            <div>
              <div class="flex items-start justify-between gap-2">
                <div class="flex flex-wrap items-center gap-1.5">
                  <span class="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-ocean-50 text-ocean-800 border border-ocean-100">
                    ${escapeHtml(formatCategoryLabel(place.category))}
                  </span>
                  <span class="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-sand-100 text-slate-700">
                    ${escapeHtml(place.neighborhood)}
                  </span>
                </div>
              </div>

              <h3 class="text-lg font-extrabold text-slate-900 mt-3 leading-snug">
                ${escapeHtml(place.name)}
              </h3>

              ${
                place.description
                  ? `<p class="text-xs sm:text-sm text-slate-600 mt-2 line-clamp-3 leading-relaxed">${escapeHtml(place.description)}</p>`
                  : ""
              }

              <div class="mt-3 space-y-1 text-xs text-slate-500">
                ${
                  place.address
                    ? `<div class="flex items-start gap-1.5">
                        <i data-lucide="map-pin" class="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5"></i>
                        <span>${escapeHtml(place.address)}</span>
                      </div>`
                    : ""
                }
                ${
                  place.instagram
                    ? `<div class="flex items-center gap-1.5">
                        <i data-lucide="instagram" class="w-3.5 h-3.5 text-slate-400 shrink-0"></i>
                        <span>${escapeHtml(place.instagram)}</span>
                      </div>`
                    : ""
                }
              </div>
            </div>

            <div class="mt-4 pt-3.5 border-t border-slate-100 flex items-center justify-between gap-2">
              <button
                type="button"
                data-like-place="${Number(place.id)}"
                class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 transition-colors"
                title="Favorito da Galera"
              >
                <i data-lucide="heart" class="w-3.5 h-3.5"></i>
                <span>Favorito</span>
                <span data-like-count="${Number(place.id)}" class="px-1.5 py-0.5 rounded-md bg-white text-rose-800 text-[11px]">
                  ${Number(place.likes_count || 0)}
                </span>
              </button>

              <div class="flex items-center gap-1.5">
                <a
                  href="${mapUrl}"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-700 transition-colors"
                >
                  <i data-lucide="navigation" class="w-3.5 h-3.5"></i>
                  Ir
                </a>
                ${
                  website
                    ? `<a
                        href="${escapeHtml(website)}"
                        target="_blank"
                        rel="noopener noreferrer"
                        class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-ocean-50 hover:bg-ocean-100 text-ocean-800 transition-colors"
                      >
                        Site
                        <i data-lucide="external-link" class="w-3 h-3"></i>
                      </a>`
                    : ""
                }
              </div>
            </div>
          </article>
        `;
      })
      .join("");

    refreshIcons();
  }

  function syncPlaceCategoryPills(activeCategory) {
    document.querySelectorAll("[data-place-category-pill]").forEach((btn) => {
      const isSelected = btn.dataset.placeCategoryPill === activeCategory;
      btn.className = isSelected
        ? "px-3.5 py-1.5 rounded-full text-xs font-semibold bg-ocean-700 text-white shadow-sm transition-colors"
        : "px-3.5 py-1.5 rounded-full text-xs font-semibold bg-white text-slate-700 border border-slate-200 hover:bg-slate-100 transition-colors";
    });
  }

  async function loadPlaces() {
    const gridEl = document.getElementById("places-grid");
    const search = document.getElementById("place-search-input").value.trim();
    const category = document.getElementById("place-category-select").value;
    const neighborhood = document.getElementById("place-neighborhood-select").value;
    syncPlaceCategoryPills(category);

    try {
      const places = await RadarApi.getPlaces({ search, category, neighborhood });
      renderPlaces(places);
    } catch (error) {
      gridEl.innerHTML = `
        <div class="col-span-full p-6 rounded-3xl bg-rose-50 border border-rose-200 text-center text-sm text-rose-700">
          ${escapeHtml(error.message)}
        </div>`;
    }
  }

  async function handleLikePlace(button) {
    const placeId = Number(button.dataset.likePlace);
    if (!placeId) return;

    button.disabled = true;
    try {
      const updated = await RadarApi.likePlace(placeId);
      const countEl = document.querySelector(`[data-like-count="${placeId}"]`);
      if (countEl && updated) {
        countEl.textContent = String(updated.likes_count);
      }
      showToast("Curtida registrada! Obrigado por recomendar esse lugar.", "success");
    } catch (error) {
      showToast(error.message, error.status === 429 ? "warning" : "error");
    } finally {
      button.disabled = false;
    }
  }

  function mapNoticeCategory(category) {
    const map = {
      traffic: { label: "Trânsito", cls: "bg-amber-100 text-amber-800" },
      transito: { label: "Trânsito", cls: "bg-amber-100 text-amber-800" },
      utility: { label: "Utilidade Pública", cls: "bg-ocean-50 text-ocean-800" },
      utilidade: { label: "Utilidade Pública", cls: "bg-ocean-50 text-ocean-800" },
    };
    return map[(category || "").toLowerCase()] || { label: category || "Aviso", cls: "bg-slate-100 text-slate-700" };
  }

  function mapNoticePriority(priority) {
    if (priority === "urgent") return `<span class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-rose-600 text-white">URGENTE</span>`;
    if (priority === "high") return `<span class="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-500 text-white">ATENÇÃO</span>`;
    return "";
  }

  async function loadNotices(noticeType = state.activeNoticeFilter) {
    state.activeNoticeFilter = noticeType;
    const listEl = document.getElementById("notices-list");

    document.querySelectorAll("[data-notice-filter]").forEach((btn) => {
      const isSelected = btn.dataset.noticeFilter === noticeType;
      btn.className = isSelected
        ? "px-3 py-1 rounded-full text-xs font-semibold bg-ocean-700 text-white transition-colors"
        : "px-3 py-1 rounded-full text-xs font-semibold bg-white text-slate-600 border border-slate-200 hover:bg-slate-100 transition-colors";
    });

    try {
      const notices = await RadarApi.getNotices(noticeType || null);
      const filteredNotices = (Array.isArray(notices) ? notices : []).filter((notice) => {
        const typeVal = (notice.notice_type || notice.category || "").toLowerCase();
        return typeVal !== "pharmacy" && typeVal !== "farmacia";
      });

      if (filteredNotices.length === 0) {
        listEl.innerHTML = `
          <div class="p-6 rounded-2xl bg-white border border-dashed border-slate-300 text-center text-sm text-slate-500">
            Nenhum aviso ativo nesta categoria no momento.
          </div>`;
        return;
      }

      listEl.innerHTML = filteredNotices
        .map((notice) => {
          const catBadge = mapNoticeCategory(notice.notice_type || notice.category);
          const priorityBadge = mapNoticePriority(notice.priority);
          const validText = notice.valid_until
            ? `Válido até ${formatDateParts(notice.valid_until).full}`
            : "Aviso permanente";

          return `
            <article class="rounded-2xl bg-white border border-slate-200/90 p-4 shadow-sm">
              <div class="flex flex-wrap items-center justify-between gap-2 mb-2">
                <span class="text-[11px] font-bold px-2.5 py-0.5 rounded-full ${catBadge.cls}">
                  ${escapeHtml(catBadge.label)}
                </span>
                ${priorityBadge}
              </div>
              <h3 class="text-sm font-extrabold text-slate-900">${escapeHtml(notice.title)}</h3>
              <p class="text-xs sm:text-sm text-slate-600 mt-1.5 leading-relaxed">${escapeHtml(notice.message)}</p>
              <span class="block text-[11px] text-slate-400 mt-2.5">${escapeHtml(validText)}</span>
            </article>
          `;
        })
        .join("");
    } catch (error) {
      listEl.innerHTML = `
        <div class="p-4 rounded-2xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
          ${escapeHtml(error.message)}
        </div>`;
    }
  }

  async function loadNews() {
    const listEl = document.getElementById("news-list");
    try {
      const items = await RadarApi.getNews(6);
      if (!items || items.length === 0) {
        listEl.innerHTML = `
          <div class="col-span-full p-6 rounded-2xl bg-white border border-dashed border-slate-300 text-center text-sm text-slate-500">
            Nenhuma manchete em destaque no momento.
          </div>`;
        return;
      }

      listEl.innerHTML = items
        .map((news) => {
          const articleUrl = safeUrl(news.source_url);
          const pubTime = formatRelativeTime(news.published_at || news.created_at);

          return `
            <article class="coastal-card rounded-2xl bg-white border border-slate-200/90 p-4 flex flex-col justify-between shadow-sm">
              <div>
                <div class="flex items-center justify-between gap-2 text-[11px] font-semibold text-slate-400 mb-2">
                  <span class="text-amber-700 font-bold">${escapeHtml(news.source_name || "Redação Local")}</span>
                  <span>${escapeHtml(pubTime)}</span>
                </div>
                <h3 class="text-sm font-extrabold text-slate-900 leading-snug">
                  ${escapeHtml(news.title)}
                </h3>
                ${
                  news.summary
                    ? `<p class="text-xs text-slate-600 mt-2 line-clamp-3 leading-relaxed">${escapeHtml(news.summary)}</p>`
                    : ""
                }
              </div>

              ${
                articleUrl
                  ? `<div class="mt-4 pt-3 border-t border-slate-100">
                      <a
                        href="${escapeHtml(articleUrl)}"
                        target="_blank"
                        rel="noopener noreferrer"
                        class="inline-flex items-center gap-1 text-xs font-bold text-ocean-700 hover:text-ocean-900 transition-colors"
                      >
                        Ler matéria completa ↗
                      </a>
                    </div>`
                  : ""
              }
            </article>
          `;
        })
        .join("");
    } catch (error) {
      listEl.innerHTML = `
        <div class="col-span-full p-4 rounded-2xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
          ${escapeHtml(error.message)}
        </div>`;
    }
  }

  function toggleModal(modalId, open) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    if (open) {
      modal.classList.remove("hidden");
      document.body.classList.add("overflow-hidden");
    } else {
      modal.classList.add("hidden");
      document.body.classList.remove("overflow-hidden");
    }
  }

  function showFormFeedback(elementId, message, isSuccess) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.textContent = message;
    el.className = isSuccess
      ? "rounded-xl p-3 text-sm font-medium bg-emerald-50 text-emerald-800 border border-emerald-200"
      : "rounded-xl p-3 text-sm font-medium bg-rose-50 text-rose-800 border border-rose-200";
    el.classList.remove("hidden");
  }

  async function handleEventFormSubmit(e) {
    e.preventDefault();
    const submitBtn = document.getElementById("event-submit-btn");
    const feedbackEl = document.getElementById("event-form-feedback");
    feedbackEl.classList.add("hidden");

    const dateVal = document.getElementById("event-date").value;
    const timeVal = document.getElementById("event-time").value || "19:00";
    const startDateIso = `${dateVal}T${timeVal}:00-03:00`;

    const payload = {
      title: document.getElementById("event-title").value.trim(),
      category: optionalText(document.getElementById("event-category").value),
      location_name: document.getElementById("event-location").value.trim(),
      address: optionalText(document.getElementById("event-address").value),
      start_date: startDateIso,
      ticket_info: optionalText(document.getElementById("event-ticket").value),
      source_url: optionalText(document.getElementById("event-source-url").value),
      image_url: optionalText(document.getElementById("event-image-url").value),
      description: optionalText(document.getElementById("event-description").value),
      submitter_name: optionalText(document.getElementById("event-submitter-name").value),
      submitter_contact: optionalText(document.getElementById("event-submitter-contact").value),
    };

    submitBtn.disabled = true;
    submitBtn.textContent = "Enviando...";

    try {
      await RadarApi.submitEvent(payload);
      document.getElementById("event-form").reset();
      showFormFeedback(
        "event-form-feedback",
        "Evento enviado com sucesso! Ele entrou na fila de moderação e será publicado após aprovação.",
        true
      );
      showToast("Evento enviado para análise da equipe!", "success");
    } catch (error) {
      showFormFeedback("event-form-feedback", error.message, false);
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Enviar Evento";
    }
  }

  async function handlePlaceFormSubmit(e) {
    e.preventDefault();
    const submitBtn = document.getElementById("place-submit-btn");
    const feedbackEl = document.getElementById("place-form-feedback");
    feedbackEl.classList.add("hidden");

    const payload = {
      name: document.getElementById("place-name").value.trim(),
      category: document.getElementById("place-category").value,
      neighborhood: document.getElementById("place-neighborhood").value.trim(),
      address: optionalText(document.getElementById("place-address").value),
      phone: optionalText(document.getElementById("place-phone").value),
      instagram: optionalText(document.getElementById("place-instagram").value),
      website_url: optionalText(document.getElementById("place-website-url").value),
      image_url: optionalText(document.getElementById("place-image-url").value),
      description: optionalText(document.getElementById("place-description").value),
      submitter_name: optionalText(document.getElementById("place-submitter-name").value),
      submitter_contact: optionalText(document.getElementById("place-submitter-contact").value),
    };

    submitBtn.disabled = true;
    submitBtn.textContent = "Enviando...";

    try {
      await RadarApi.submitPlace(payload);
      document.getElementById("place-form").reset();
      showFormFeedback(
        "place-form-feedback",
        "Sugestão enviada com sucesso! O local entrou na fila de moderação e aparecerá no guia após aprovação.",
        true
      );
      showToast("Sugestão de local enviada para moderação!", "success");
    } catch (error) {
      showFormFeedback("place-form-feedback", error.message, false);
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Enviar Sugestão";
    }
  }

  const mobileMenuBtn = document.getElementById("mobile-menu-btn");
  const mobileMenu = document.getElementById("mobile-menu");
  if (mobileMenuBtn && mobileMenu) {
    mobileMenuBtn.addEventListener("click", () => mobileMenu.classList.toggle("hidden"));
    mobileMenu.querySelectorAll("a, button").forEach((el) => {
      el.addEventListener("click", () => mobileMenu.classList.add("hidden"));
    });
  }

  document.getElementById("ferry-tariff-select").addEventListener("change", updateSelectedTariffDisplay);
  document.getElementById("refresh-ferry-btn").addEventListener("click", loadFerryStatus);

  document.getElementById("routes-status-list").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-route-report]");
    if (btn) handleFerryReportClick(btn);
  });

  const toggleRoutesBtn = document.getElementById("toggle-routes-btn");
  if (toggleRoutesBtn) {
    toggleRoutesBtn.addEventListener("click", () => {
      state.showAllRoutes = !state.showAllRoutes;
      renderMonitoredRoutes(state.routes);
      const listEl = document.getElementById("routes-status-list");
      if (listEl && !state.showAllRoutes) {
        listEl.scrollTop = 0;
      }
    });
  }

  document.getElementById("event-filters").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-event-filter]");
    if (btn) loadEvents(btn.dataset.eventFilter);
  });

  document.getElementById("place-search-input").addEventListener("input", () => {
    clearTimeout(state.placesSearchTimer);
    state.placesSearchTimer = setTimeout(loadPlaces, 300);
  });
  document.getElementById("place-category-select").addEventListener("change", loadPlaces);
  document.getElementById("place-neighborhood-select").addEventListener("change", loadPlaces);
  const placeCategoryPills = document.getElementById("place-category-pills");
  if (placeCategoryPills) {
    placeCategoryPills.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-place-category-pill]");
      if (!btn) return;
      document.getElementById("place-category-select").value = btn.dataset.placeCategoryPill || "";
      loadPlaces();
    });
  }
  document.getElementById("place-clear-filters-btn").addEventListener("click", () => {
    document.getElementById("place-search-input").value = "";
    document.getElementById("place-category-select").value = "";
    document.getElementById("place-neighborhood-select").value = "";
    loadPlaces();
  });

  document.getElementById("places-grid").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-like-place]");
    if (btn) handleLikePlace(btn);
  });

  document.getElementById("notice-filters").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-notice-filter]");
    if (btn) loadNotices(btn.dataset.noticeFilter);
  });

  document.getElementById("open-event-modal-btn").addEventListener("click", () => {
    document.getElementById("event-form-feedback").classList.add("hidden");
    toggleModal("event-modal", true);
  });
  document.getElementById("open-event-modal-mobile-btn").addEventListener("click", () => {
    document.getElementById("event-form-feedback").classList.add("hidden");
    toggleModal("event-modal", true);
  });
  document.getElementById("close-event-modal-btn").addEventListener("click", () => toggleModal("event-modal", false));
  document.getElementById("cancel-event-modal-btn").addEventListener("click", () => toggleModal("event-modal", false));

  document.getElementById("open-place-modal-btn").addEventListener("click", () => {
    document.getElementById("place-form-feedback").classList.add("hidden");
    toggleModal("place-modal", true);
  });
  document.getElementById("open-place-modal-mobile-btn").addEventListener("click", () => {
    document.getElementById("place-form-feedback").classList.add("hidden");
    toggleModal("place-modal", true);
  });
  document.getElementById("close-place-modal-btn").addEventListener("click", () => toggleModal("place-modal", false));
  document.getElementById("cancel-place-modal-btn").addEventListener("click", () => toggleModal("place-modal", false));

  ["event-modal", "place-modal"].forEach((modalId) => {
    const modal = document.getElementById(modalId);
    modal.addEventListener("click", (e) => {
      if (e.target === modal) toggleModal(modalId, false);
    });
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      toggleModal("event-modal", false);
      toggleModal("place-modal", false);
    }
  });

  document.getElementById("event-form").addEventListener("submit", handleEventFormSubmit);
  document.getElementById("place-form").addEventListener("submit", handlePlaceFormSubmit);

  function getAnonymousVisitorId() {
    const key = "radar_laguna_visitor_id";
    try {
      let existing = sessionStorage.getItem(key);
      if (!existing) {
        existing =
          window.crypto && typeof window.crypto.randomUUID === "function"
            ? window.crypto.randomUUID()
            : `v-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
        sessionStorage.setItem(key, existing);
      }
      return existing;
    } catch {
      return `v-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
    }
  }

  async function sendVisitPing() {
    if (document.visibilityState !== "visible") return;
    try {
      await RadarApi.sendAnalyticsPing({
        visitor_id: getAnonymousVisitorId(),
        path: window.location.pathname || "/",
      });
    } catch {
    }
  }

  async function initApp() {
    refreshIcons();
    RadarApi.ping();
    const coldStart = window.RadarColdStart;
    if (coldStart && typeof coldStart.begin === "function") {
      coldStart.begin();
    }

    try {
      sendVisitPing();
      setInterval(sendVisitPing, 60000);

      await Promise.allSettled([
        loadWeather(),
        loadFerryTariffs(),
        loadFerryStatus(),
        loadEvents("all"),
        loadPlaces(),
        loadNotices(""),
        loadNews(),
      ]);
    } finally {
      if (coldStart && typeof coldStart.end === "function") {
        coldStart.end();
      }
    }
  }

  initApp();
});
