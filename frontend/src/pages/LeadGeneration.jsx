import { useCallback, useEffect, useState } from 'react';
import { listCandidates, createCustomerLead } from '../services/leadGeneration';

export default function LeadGeneration({ refresh, onNavigate }) {
  const [items, setItems] = useState([]), [loading, setLoading] = useState(true), [error, setError] = useState(''), [saving, setSaving] = useState(null), [message, setMessage] = useState('');
  const load = useCallback(async () => { setLoading(true); setError(''); try { setItems(await listCandidates()); } catch (err) { setError(err.message); } finally { setLoading(false); } }, []);
  useEffect(() => { load(); }, [load]);
  async function create(customer) {
    setSaving(customer.id); setError(''); setMessage('');
    try { await createCustomerLead(customer.id); await refresh(); await load(); setMessage(`Lead created for ${customer.name}.`); }
    catch (err) { setError(err.message); }
    finally { setSaving(null); }
  }
  return <div className="page"><section className="page-title"><div><p className="eyebrow">WORKSPACE</p><h1>Lead generation</h1><p className="subtext">Find potential leads from your existing customer records.</p></div><button className="secondary-button" onClick={() => onNavigate('customers')}>View customers</button></section>
    <section className="panel assistant-panel"><h3>Customers without a lead</h3><p className="metric-note">This list uses only your saved customers. Customers are excluded when a lead is already linked or has the same email. Creating a lead copies the customer details and sets its status to New with a value of zero.</p></section>
    <section className="panel lead-workspace workspace-summary">{message && <p role="status">{message} <button className="text-button" onClick={() => onNavigate('leads')}>View leads →</button></p>}{error && <p className="error-message" role="alert">{error} <button onClick={load}>Refresh</button></p>}{loading ? <p className="state-message">Loading customers…</p> : !items.length ? <p className="state-message">No eligible customers found. Add customers or check your existing leads.</p> : <div className="table-scroll"><table><thead><tr><th>Customer</th><th>Company</th><th>Email</th><th>Action</th></tr></thead><tbody>{items.map(customer => <tr key={customer.id}><td><strong>{customer.name}</strong></td><td>{customer.company || '—'}</td><td>{customer.email || '—'}</td><td><button className="secondary-button" disabled={saving !== null} onClick={() => create(customer)}>{saving === customer.id ? 'Creating…' : 'Create lead'}</button></td></tr>)}</tbody></table></div>}</section>
  </div>;
}
