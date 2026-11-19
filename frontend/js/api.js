const PRODUCTION_API_URL = "https://SEU-BACKEND.onrender.com";
const API_BASE_URL =
  window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost"
    ? "http://127.0.0.1:8000"
    : PRODUCTION_API_URL;

/**
 * Executa requisições HTTP para a API FastAPI com tratamento de erros amigável em PT-BR.
 */
async function apiRequest(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const config = {
    headers: {
      Accept: "application/json",
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.headers || {}),
    },
    ...options,
  };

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
    });
  },
};

window.RadarApi = RadarApi;
window.API_BASE_URL = API_BASE_URL;
window.PRODUCTION_API_URL = PRODUCTION_API_URL;
