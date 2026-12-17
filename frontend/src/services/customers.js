import { API, apiFetch } from './api';
async function request(path, options) {
  const response = await apiFetch(`${API}${path}`, options);
  if (!response.ok) {
    let message = 'Request failed. Please try again.';
    try { const body = await response.json(); if (typeof body.detail === 'string') message = body.detail; } catch { /* Use generic error. */ }
    throw new Error(message);
  }
  return response.status === 204 ? null : response.json();
}
export const listCustomers = () => request('/api/customers');
export const saveCustomer = (customer, id) => request(`/api/customers${id ? `/${id}` : ''}`, { method: id ? 'PUT' : 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(customer) });
export const deleteCustomer = id => request(`/api/customers/${id}`, { method: 'DELETE' });
