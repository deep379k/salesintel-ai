import { useCallback, useEffect, useState } from 'react';
import { listCustomers, saveCustomer, deleteCustomer } from '../services/customers';

const blank = { name: '', company: '', email: '', phone: '' };
export default function Customers() {
  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  const [form, setForm] = useState(null);
  const [editing, setEditing] = useState(null);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');
  const refresh = useCallback(async () => { setLoading(true); try { setCustomers(await listCustomers()); setError(''); } catch { setError('Could not connect to the backend. Start the backend server and try again.'); } finally { setLoading(false); } }, []);
  useEffect(() => { refresh(); }, [refresh]);
  const visible = customers.filter(customer => [customer.name, customer.company, customer.email, customer.phone].some(value => value.toLowerCase().includes(query.toLowerCase())));
  function open(customer) { setEditing(customer?.id || null); setForm(customer ? { name: customer.name, company: customer.company, email: customer.email, phone: customer.phone } : { ...blank }); setFormError(''); }
  async function submit(event) { event.preventDefault(); setSaving(true); setFormError(''); try { await saveCustomer(form, editing); setForm(null); await refresh(); } catch (err) { setFormError(err.message || 'Could not save customer.'); } finally { setSaving(false); } }
  async function remove(customer) { if (!window.confirm(`Delete ${customer.name}? This cannot be undone.`)) return; try { await deleteCustomer(customer.id); await refresh(); } catch (err) { window.alert(err.message || 'Could not delete customer.'); } }
  return <div className="page"><section className="page-title"><div><p className="eyebrow">WORKSPACE</p><h1>Customers</h1><p className="subtext">Keep your customer contacts organized.</p></div><button className="primary-button" onClick={() => open(null)}>+ Add customer</button></section><section className="panel lead-workspace"><div className="lead-toolbar"><input aria-label="Search customers" placeholder="Search customers..." value={query} onChange={e => setQuery(e.target.value)}/></div>{loading ? <p className="state-message">Loading customers…</p> : error ? <p className="state-message error-message">{error} <button onClick={refresh}>Retry</button></p> : !visible.length ? <p className="state-message">{customers.length ? 'No customers match your search.' : 'No customers yet. Add your first customer to get started.'}</p> : <div className="table-scroll"><table><thead><tr><th>Name</th><th>Company</th><th>Email</th><th>Phone</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>{visible.map(customer => <tr key={customer.id}><td><strong>{customer.name}</strong></td><td>{customer.company || '—'}</td><td>{customer.email || '—'}</td><td>{customer.phone || '—'}</td><td className="row-actions"><button onClick={() => open(customer)}>Edit</button><button onClick={() => remove(customer)}>Delete</button></td></tr>)}</tbody></table></div>}</section>
    {form && <div className="modal-backdrop" onMouseDown={e => { if (e.target === e.currentTarget && !saving) setForm(null); }}><section className="lead-modal" role="dialog" aria-modal="true" aria-labelledby="customer-form-title"><div className="panel-head"><div><h3 id="customer-form-title">{editing ? 'Edit customer' : 'Add a customer'}</h3><p>Only a name is required.</p></div><button className="close-button" aria-label="Close" onClick={() => setForm(null)}>×</button></div><form onSubmit={submit}><label>Name<input autoFocus required maxLength={120} value={form.name} onChange={e => setForm({...form, name:e.target.value})}/></label><label>Company<input maxLength={120} value={form.company} onChange={e => setForm({...form, company:e.target.value})}/></label><label>Email<input type="email" maxLength={254} value={form.email} onChange={e => setForm({...form, email:e.target.value})}/></label><label>Phone<input type="tel" maxLength={40} value={form.phone} onChange={e => setForm({...form, phone:e.target.value})}/></label>{formError && <p className="error-message" role="alert">{formError}</p>}<div className="form-actions"><button type="button" className="secondary-button" onClick={() => setForm(null)}>Cancel</button><button className="primary-button" disabled={saving}>{saving ? 'Saving…' : 'Save customer'}</button></div></form></section></div>}
  </div>;
}
