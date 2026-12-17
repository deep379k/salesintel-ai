import { useEffect, useState } from 'react';
import { integrationStatus, hubspotContacts, importContacts, createGmailDraft, connectGmail, disconnectGmail } from '../services/integrations';

export default function Integrations({ refresh }) {
  const [status, setStatus] = useState(null), [contacts, setContacts] = useState(null), [selected, setSelected] = useState([]), [after, setAfter] = useState(null), [skipped, setSkipped] = useState(0);
  const [recipient, setRecipient] = useState(''), [subject, setSubject] = useState(''), [body, setBody] = useState('');
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [message, setMessage] = useState('');
  useEffect(() => { integrationStatus().then(setStatus).catch(e => setError(e.message)); }, []);
  useEffect(() => { const result = new URLSearchParams(window.location.search).get('gmail'); if (result) { setMessage(result === 'connected' ? 'Gmail connected for this backend session.' : 'Gmail connection was cancelled.'); window.history.replaceState({}, '', window.location.pathname); } }, []);
  async function beginGmail() {
    setBusy(true); setError('');
    try { const {url} = await connectGmail(); window.location.assign(url); }
    catch (e) { setError(e.message); setBusy(false); }
  }
  async function forgetGmail() {
    setBusy(true); setError('');
    try { await disconnectGmail(); setStatus(await integrationStatus()); setMessage('The temporary Gmail connection was removed from this backend session.'); }
    catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  async function preview(cursor = null) {
    setBusy(true); setError(''); setMessage('');
    try { const data = await hubspotContacts(cursor); setContacts(data.contacts); setAfter(data.after); setSkipped(data.skipped); setSelected([]); }
    catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  async function importSelected() {
    setBusy(true); setError(''); setMessage('');
    try { const result = await importContacts(contacts.filter(c => selected.includes(c.id)).map(({ name, email, company }) => ({ name, email, company }))); setMessage(`Imported ${result.imported} leads; skipped ${result.skipped} matching email addresses.`); setSelected([]); await refresh(); }
    catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  async function saveDraft(event) {
    event.preventDefault(); setBusy(true); setError(''); setMessage('');
    try { await createGmailDraft({ recipient, subject, body }); setMessage('Draft created in Gmail. Open Gmail to review it.'); setRecipient(''); setSubject(''); setBody(''); }
    catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  return <div className="page"><section className="page-title"><div><p className="eyebrow">WORKSPACE</p><h1>Integrations</h1><p className="subtext">Work with your HubSpot contacts and Gmail drafts.</p></div></section>
    <section className="panel assistant-panel"><h3>Account setup</h3><p>Configure your HubSpot token and Google OAuth client in the backend environment. See the README for setup. A configured token has not necessarily been verified.</p><p>HubSpot: {status ? (status.hubspot_configured ? 'Token configured' : 'Not configured') : 'Checking…'} · Gmail: {status ? (status.gmail_session_connected ? 'Connected for this backend session' : status.gmail_configured ? 'Credentials configured' : 'Not connected') : 'Checking…'}</p><p>Gmail connection is kept in memory until the backend stops or you sign out. Google will ask you to authorize access to drafts.</p><button className="secondary-button" disabled={busy || !status?.gmail_oauth_ready} onClick={beginGmail}>Connect Gmail</button> {status?.gmail_session_connected && <button className="secondary-button" disabled={busy} onClick={forgetGmail}>Disconnect session</button>}{!status?.gmail_oauth_ready && <p>Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to enable the connect button.</p>}</section>
    {error && <p className="panel error-message" role="alert">{error}</p>}{message && <p className="panel import-success" role="status">{message}</p>}
    <section className="panel assistant-panel"><h3>HubSpot contacts</h3><p>Preview one page of contacts, select the people you want, then import them as new leads. Existing email matches are skipped; contacts without email cannot be checked for duplicates. Contacts without a name or with fields too long for SalesIntel AI are omitted.</p><button className="secondary-button" disabled={busy || !status?.hubspot_configured} onClick={() => preview()}>Preview contacts</button>
      {contacts && <><p>{contacts.length} contacts available on this page · {skipped} omitted</p><div className="table-scroll"><table><thead><tr><th>Select</th><th>Name</th><th>Company</th><th>Email</th></tr></thead><tbody>{contacts.map(c => <tr key={c.id}><td><input type="checkbox" aria-label={`Select ${c.name}`} checked={selected.includes(c.id)} onChange={e => setSelected(e.target.checked ? [...selected, c.id] : selected.filter(id => id !== c.id))}/></td><td>{c.name}</td><td>{c.company || '—'}</td><td>{c.email || '—'}</td></tr>)}</tbody></table></div><p><button className="primary-button" disabled={busy || !selected.length} onClick={importSelected}>Import selected ({selected.length})</button> {after && <button className="secondary-button" disabled={busy} onClick={() => preview(after)}>Next page</button>}</p></>}
    </section>
    <section className="panel assistant-panel"><h3>Gmail draft</h3><p>Create a draft in your Gmail account. Review and send it from Gmail when you are ready.</p><form onSubmit={saveDraft} className="integration-form"><label>Recipient email<input type="email" required maxLength="254" value={recipient} onChange={e => setRecipient(e.target.value)} /></label><label>Subject<input required maxLength="200" value={subject} onChange={e => setSubject(e.target.value)} /></label><label>Message<textarea required maxLength="20000" rows="6" value={body} onChange={e => setBody(e.target.value)} /></label><button className="primary-button" disabled={busy || !status?.gmail_configured}>Create Gmail draft</button></form></section>
  </div>;
}
