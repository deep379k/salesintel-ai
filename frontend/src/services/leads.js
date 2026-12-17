import { API, apiFetch } from './api';

async function request(path, options) {
  const response = await apiFetch(`${API}${path}`, options);
  if (!response.ok) {
    let message = 'Request failed. Please try again.';
    try { const body = await response.json(); if (typeof body.detail === 'string') message = body.detail; } catch { /* Keep the generic message. */ }
    throw new Error(message);
  }
  return response.status === 204 ? null : response.json();
}
export const listLeads = () => request('/api/leads');
export const saveLead = (lead, id) => request(`/api/leads${id ? `/${id}` : ''}`, { method: id ? 'PUT' : 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(lead) });
export const deleteLead = id => request(`/api/leads/${id}`, { method: 'DELETE' });
