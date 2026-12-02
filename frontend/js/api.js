const PRODUCTION_API_URL = "https://radar-laguna-api.onrender.com";
const API_BASE_URL =
  window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost"
    ? "http://127.0.0.1:8000"
    : PRODUCTION_API_URL;

const coldStartTracker = (() => {
  let activeRequests = 0;
  let timerId = null;

  function setBannerVisible(visible) {
    const banner = document.getElementById("cold-start-banner");
    if (!banner) return;
    banner.classList.toggle("hidden", !visible);
  }

  return {
    begin() {
      activeRequests += 1;
      if (activeRequests === 1 && timerId === null) {
        timerId = window.setTimeout(() => {
          setBannerVisible(true);
        }, 2500);
      }
    },
    end() {
      activeRequests = Math.max(0, activeRequests - 1);
      if (activeRequests === 0) {
        if (timerId !== null) {
          window.clearTimeout(timerId);
          timerId = null;
        }
        setBannerVisible(false);
      }
    },
  };
})();

async function apiRequest(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const { silent = false, ...fetchOptions } = options;
  const config = {
    headers: {
      Accept: "application/json",
      ...(fetchOptions.body ? { "Content-Type": "application/json" } : {}),
      ...(fetchOptions.headers || {}),
    },
    ...fetchOptions,
  };

  if (!silent) {
    coldStartTracker.begin();
  }

  try {
    let response;
    try {
      response = await fetch(url, config);
    } catch (networkError) {
      throw new Error(
        "Não foi possível conectar à API do Radar Laguna. Verifique se o servidor backend está em execução."
      );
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
  } finally {
    if (!silent) {
      coldStartTracker.end();
    }
  }
}

function buildQueryString(params = {}) {
  const searchParams = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      searchParams.append(key, String(value));
    }
  });
  const qs = searchParams.toString();
  return qs ? `?${qs}` : "";
}

const RadarApi = {
  ping() {
    return fetch(`${API_BASE_URL}/ping`, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
    }).catch(() => null);
  },

  getWeatherDashboard() {
    return apiRequest("/weather/laguna");
  },

  getFerryTariffs() {
    return apiRequest("/ferry/tariffs");
  },

  getFerryStatus() {
    return apiRequest("/ferry/status");
  },

  submitFerryReport(payload) {
    return apiRequest("/ferry/reports", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getEvents(params = {}) {
    const qs = buildQueryString(params);
    return apiRequest(`/events${qs}`);
  },

  submitEvent(payload) {
    return apiRequest("/events", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getPlaces(params = {}) {
    const qs = buildQueryString(params);
    return apiRequest(`/places${qs}`);
  },

  likePlace(placeId) {
    return apiRequest(`/places/${placeId}/like`, {
      method: "POST",
    });
  },

  submitPlace(payload) {
    return apiRequest("/places", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getNotices(noticeType = null) {
    const qs = buildQueryString({ notice_type: noticeType });
    return apiRequest(`/notices${qs}`);
  },

  getNews(limit = 6) {
    const qs = buildQueryString({ limit });
    return apiRequest(`/news${qs}`);
  },

  sendAnalyticsPing(payload) {
    return apiRequest("/analytics/ping", {
      method: "POST",
      body: JSON.stringify(payload),
      silent: true,
    });
  },
};

window.RadarApi = RadarApi;
window.RadarColdStart = coldStartTracker;
window.API_BASE_URL = API_BASE_URL;
window.PRODUCTION_API_URL = PRODUCTION_API_URL;
