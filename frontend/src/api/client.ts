import axios from "axios";

export const apiClient = axios.create({
  baseURL: "/api",
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 15000,
});

// Request interceptor: inject JWT bearer token
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("mann_saathi_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor: handle 401 Unauthorized
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      // Clear token and session
      localStorage.removeItem("mann_saathi_token");
      localStorage.removeItem("mann_saathi_user");
      // If not already on welcome page, redirect
      if (window.location.pathname !== "/welcome" && window.location.pathname !== "/") {
        window.location.href = "/welcome";
      }
    }
    return Promise.reject(error);
  }
);

