import { API, apiFetch } from './api';

export async function listLeadScores() {
  const response = await apiFetch(`${API}/api/lead-scores`);
  if (!response.ok) throw new Error('Could not load lead scores. Check your session and backend.');
  return response.json();
}
