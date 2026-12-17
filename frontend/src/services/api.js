export const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';
export async function apiFetch(url, options = {}) { const response = await fetch(url, { ...options, credentials: 'include' }); if (response.status === 401 && options.method && !['GET', 'HEAD'].includes(options.method.toUpperCase())) window.dispatchEvent(new Event('salesintel-signin-required')); return response; }
