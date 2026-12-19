import axios from 'axios';

// The backend runs on port 8000
const backendBase = process.env.NEXT_PUBLIC_API_URL ?? 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: `${backendBase}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Automatically attach the JWT token to every request if it exists
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default api;

export function apiErrorMessage(
  err: unknown,
  fallback = "An error occurred.",
): string {
  if (typeof err === "object" && err !== null) {
    const e = err as { response?: { data?: { detail?: unknown } } };
    const detail = e.response?.data?.detail;
    if (typeof detail === "string") return detail;
  }
  return fallback;
}