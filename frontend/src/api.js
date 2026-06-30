import axios from "axios";

const apiClient = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
  withCredentials: true, // send the refresh_token HTTP-only cookie on every request
});

// ─── Request interceptor — inject access token ────────────────────────────────
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ─── Token refresh state ──────────────────────────────────────────────────────
let _refreshing = false;
let _waitQueue = []; // requests that arrived while a refresh was in flight

function _resolveQueue(newToken) {
  _waitQueue.forEach(({ resolve }) => resolve(newToken));
  _waitQueue = [];
}

function _rejectQueue(err) {
  _waitQueue.forEach(({ reject }) => reject(err));
  _waitQueue = [];
}

async function _attemptRefresh() {
  const { data } = await axios.post(
    "/api/auth/refresh",
    {},
    { withCredentials: true },
  );
  return data.access_token;
}

// ─── Response interceptor — auto-refresh on 401 ───────────────────────────────
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;

    // Only attempt refresh on 401 responses that haven't been retried yet.
    // Skip the /auth/refresh call itself to avoid infinite loops.
    if (
      !error.response ||
      error.response.status !== 401 ||
      original._retry ||
      original.url?.includes("/auth/refresh")
    ) {
      return Promise.reject(error);
    }

    original._retry = true;

    if (_refreshing) {
      // A refresh is already in flight — queue this request until it resolves.
      return new Promise((resolve, reject) => {
        _waitQueue.push({ resolve, reject });
      }).then((newToken) => {
        original.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(original);
      });
    }

    _refreshing = true;
    try {
      const newToken = await _attemptRefresh();
      localStorage.setItem("token", newToken);
      apiClient.defaults.headers.common.Authorization = `Bearer ${newToken}`;
      original.headers.Authorization = `Bearer ${newToken}`;
      _resolveQueue(newToken);
      return apiClient(original);
    } catch {
      _rejectQueue(error);
      localStorage.removeItem("token");
      window.location.href = "/login";
      return Promise.reject(error);
    } finally {
      _refreshing = false;
    }
  },
);

export default apiClient;
