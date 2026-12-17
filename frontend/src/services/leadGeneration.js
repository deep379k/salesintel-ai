import { API, apiFetch } from './api';

async function request(path, options) {
  const response = await apiFetch(`${API}${path}`, options);
  if (!response.ok) {
    let message = 'Could not complete the request. Check your session and backend.';
    try { const data = await response.json(); if (typeof data.detail === 'string') message = data.detail; } catch { /* Keep the fallback. */ }
    throw new Error(message);
  }
  return response.json();
}
export const listCandidates = () => request('/api/lead-generation/candidates');
export const createCustomerLead = id => request(`/api/lead-generation/customers/${id}`, {method:'POST'});
