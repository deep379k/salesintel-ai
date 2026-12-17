import { API, apiFetch } from './api';

export async function getFollowupQueue() {
  const response = await apiFetch(`${API}/api/automation/followup-queue`);
  if (!response.ok) throw new Error('Could not load the follow-up queue. Check your session and backend.');
  return response.json();
}

async function reminderRequest(path, options) {
  const response = await apiFetch(`${API}${path}`, options);
  if (response.status === 401) throw new Error('Your session has expired. Refresh the page and sign in again.');
  if (!response.ok) throw new Error('Could not update reminders. Check your session and backend.');
  return response.json();
}
export const getReminders = () => reminderRequest('/api/automation/reminders');
export const setRemindersEnabled = enabled => reminderRequest('/api/automation/reminders/settings', {method:'PUT', headers:{'Content-Type':'application/json'}, body:JSON.stringify({enabled})});
export const dismissReminder = id => reminderRequest(`/api/automation/reminders/${id}/dismiss`, {method:'POST'});
