import { API, apiFetch } from './api';

async function request(path, options) {
  const response = await apiFetch(`${API}${path}`, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed. Please check your input and try again.');
  return data;
}
const post = data => ({ method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data) });
export const integrationStatus = () => request('/api/integrations/status');
export const hubspotContacts = after => request(`/api/integrations/hubspot/contacts${after ? `?after=${encodeURIComponent(after)}` : ''}`);
export const importContacts = leads => request('/api/leads/import', post({leads}));
export const createGmailDraft = data => request('/api/integrations/gmail/drafts', post(data));
export const connectGmail = () => request('/api/integrations/gmail/connect', post({}));
export const disconnectGmail = () => request('/api/integrations/gmail/disconnect', post({}));
