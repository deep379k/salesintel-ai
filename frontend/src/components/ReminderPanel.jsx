import { useCallback, useEffect, useState } from 'react';
import { dismissReminder, getReminders, setRemindersEnabled } from '../services/automation';

export default function ReminderPanel() {
  const [data, setData] = useState(null), [error, setError] = useState(''), [busy, setBusy] = useState(false);
  const refresh = useCallback(async () => { try { setData(await getReminders()); setError(''); } catch (err) { setError(err.message); } }, []);
  useEffect(() => { refresh(); const timer = window.setInterval(refresh, 15000); return () => window.clearInterval(timer); }, [refresh]);
  async function toggle() {
    setBusy(true); setError('');
    try { await setRemindersEnabled(!data.enabled); await refresh(); } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  async function dismiss(id) {
    setBusy(true); setError('');
    try { await dismissReminder(id); await refresh(); } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  return <section className="panel assistant-panel"><h3>In-app follow-up reminders</h3><p>When enabled, the running backend checks pending follow-ups approximately every 30 seconds and adds a reminder here when one is due. It does not send emails or notifications. The backend must be running; missed checks are caught up after it restarts.</p>
    {error && <p className="error-message" role="alert">{error}</p>}
    {!data ? (error ? <button className="secondary-button" onClick={refresh}>Retry</button> : <p>Loading reminder settings…</p>) : <><p><strong>{data.enabled ? 'Enabled' : 'Disabled'}</strong>{data.last_checked_at && <> · Last checked {new Date(data.last_checked_at).toLocaleString()}</>}</p><button className="secondary-button" disabled={busy} onClick={toggle}>{data.enabled ? 'Disable reminders' : 'Enable reminders'}</button><p>Existing reminders stay visible when checks are disabled. Completed, deleted, or rescheduled follow-ups disappear from this list.</p>
      {data.reminders.length === 0 ? <p>No active reminders.</p> : <div className="table-scroll"><table><thead><tr><th>Lead</th><th>Due (local time)</th><th>Note</th><th>Action</th></tr></thead><tbody>{data.reminders.map(item => <tr key={item.id}><td>{item.lead_name}</td><td>{new Date(item.due_at).toLocaleString()}</td><td>{item.note || '—'}</td><td><button className="text-button" disabled={busy} onClick={() => dismiss(item.id)}>Dismiss</button></td></tr>)}</tbody></table></div>}</>}
  </section>;
}
