import { API, apiFetch } from './api';

async function request(path, options) {
  const response = await apiFetch(`${API}${path}`, options);
  if (!response.ok) throw new Error('Could not complete the request. Check your session and backend.');
  return response.json();
}
export const fetchAnalytics = () => request('/api/ai/analytics');
export const analyzeText = text => request('/api/ai/text-analysis', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({text})});
