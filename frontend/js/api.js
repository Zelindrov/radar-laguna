const PRODUCTION_API_URL = "https://radar-laguna-api.onrender.com";
const IS_LOCAL_HOST =
  window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost";
const API_BASE_URL = IS_LOCAL_HOST ? "http://127.0.0.1:8000" : PRODUCTION_API_URL;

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

function sleep(ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

async function fetchWithTimeout(url, config = {}, timeoutMs = 15000) {
  const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
  const timer = controller ? window.setTimeout(() => controller.abort(), timeoutMs) : null;
  try {
    return await fetch(url, {
      ...config,
      ...(controller ? { signal: controller.signal } : {}),
    });
  } finally {
    if (timer !== null) {
      window.clearTimeout(timer);
    }
  }
}

async function parseErrorMessage(response) {
  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json().catch(() => null);
  }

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
  return message;
}

const TRANSIENT_HTTP_STATUS = new Set([502, 503, 504]);
let sharedWakePromise = null;

async function ensureBackendAwake() {
  if (sharedWakePromise) {
    return sharedWakePromise;
  }

  sharedWakePromise = (async () => {
    coldStartTracker.begin();
    const deadline = Date.now() + (IS_LOCAL_HOST ? 6000 : 45000);
    const attemptTimeout = IS_LOCAL_HOST ? 5000 : 10000;
    let awake = false;

    try {
      while (Date.now() < deadline) {
        try {
          const response = await fetchWithTimeout(
            `${API_BASE_URL}/ping`,
            {
              method: "GET",
              headers: { Accept: "application/json" },
              cache: "no-store",
            },
            attemptTimeout
          );
          if (response.ok) {
            awake = true;
            return true;
          }
          if (!TRANSIENT_HTTP_STATUS.has(response.status)) {
            return false;
          }
        } catch {
          if (IS_LOCAL_HOST) {
            return false;
          }
        }

        const remaining = deadline - Date.now();
        if (remaining <= 0) break;
        await sleep(Math.min(2500, remaining));
      }
      return false;
    } finally {
      coldStartTracker.end();
      if (awake) {
        window.setTimeout(() => {
          sharedWakePromise = null;
        }, 30000);
      } else {
        sharedWakePromise = null;
      }
    }
  })();

  return sharedWakePromise;
}

async function apiRequest(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  const { silent = false, ...fetchOptions } = options;
  const method = (fetchOptions.method || "GET").toUpperCase();
  const isRetryableGet = !IS_LOCAL_HOST && method === "GET";
  const maxAttempts = isRetryableGet ? 5 : 1;
  const retryDeadline = Date.now() + 38000;
  const requestTimeoutMs = IS_LOCAL_HOST ? 8000 : 20000;
  const config = {
    ...(method === "GET" ? { cache: "no-store" } : {}),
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
    for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
      try {
        response = await fetchWithTimeout(url, config, requestTimeoutMs);
        if (
          isRetryableGet &&
          TRANSIENT_HTTP_STATUS.has(response.status) &&
          attempt < maxAttempts &&
          Date.now() < retryDeadline
        ) {
          await sleep(Math.min(3000, Math.max(500, retryDeadline - Date.now())));
          continue;
        }
        break;
      } catch (networkError) {
        if (isRetryableGet && attempt < maxAttempts && Date.now() < retryDeadline) {
          await sleep(Math.min(3000, Math.max(500, retryDeadline - Date.now())));
          continue;
        }
        throw new Error(
          "Não foi possível conectar à API do Radar Laguna. Verifique se o servidor backend está em execução."
        );
      }
    }

    if (!response.ok) {
      const message = await parseErrorMessage(response);
      const err = new Error(message);
      err.status = response.status;
      throw err;
    }

    if (response.status === 204) {
      return null;
    }

    const rawText = await response.text();
    if (!rawText) {
      return null;
    }

    try {
      return JSON.parse(rawText);
    } catch {
      throw new Error("Resposta inválida recebida da API do Radar Laguna.");
    }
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
    return fetchWithTimeout(
      `${API_BASE_URL}/ping`,
      {
        method: "GET",
        headers: { Accept: "application/json" },
        cache: "no-store",
      },
      IS_LOCAL_HOST ? 5000 : 10000
    ).catch(() => null);
  },

  ensureAwake() {
    return ensureBackendAwake();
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
window.RadarHttpHelpers = {
  fetchWithTimeout,
  parseErrorMessage,
  sleep,
  isLocalHost: IS_LOCAL_HOST,
  transientStatuses: TRANSIENT_HTTP_STATUS,
};
window.API_BASE_URL = API_BASE_URL;
window.PRODUCTION_API_URL = PRODUCTION_API_URL;
