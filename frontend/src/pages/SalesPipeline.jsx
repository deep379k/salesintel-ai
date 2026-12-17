import { useState } from 'react';
import { saveLead } from '../services/leads';

const stages = ['New', 'Contacted', 'Qualified', 'Won', 'Lost'];

export default function SalesPipeline({ leads, loading, error, refresh, onNavigate }) {
  const [savingId, setSavingId] = useState(null);
  const [message, setMessage] = useState('');
  async function changeStage(lead, status) {
    setSavingId(lead.id); setMessage('');
    try {
      await saveLead({ name: lead.name, company: lead.company, email: lead.email, status, value: lead.value, customer_id: lead.customer_id }, lead.id);
      await refresh();
    } catch {
      setMessage('Could not update the lead. Please check your connection and try again.');
    } finally { setSavingId(null); }
  }
  return <div className="page"><section className="page-title"><div><p className="eyebrow">WORKSPACE</p><h1>Sales pipeline</h1><p className="subtext">See your leads by stage and keep opportunities moving.</p></div><button className="primary-button" onClick={() => onNavigate('leads')}>Manage leads</button></section>
    {message && <p className="error-message" role="alert">{message}</p>}
    {loading ? <div className="panel state-message">Loading pipeline…</div> : error ? <div className="panel state-message error-message">Could not connect to the backend. <button onClick={refresh}>Retry</button></div> : !leads.length ? <div className="panel overview-empty"><div className="overview-empty-icon" aria-hidden="true">↗</div><h2>Your pipeline is empty</h2><p>Add a lead to start tracking your opportunities.</p><button className="primary-button" onClick={() => onNavigate('leads')}>Add a lead</button></div> : <><p className="metric-note">Values reflect deal amounts entered on leads. Currency is not yet configured.</p><div className="pipeline-board">{stages.map(stage => { const items = leads.filter(lead => lead.status === stage); return <section className="pipeline-column" key={stage}><div className="pipeline-heading"><div><h2>{stage} <span>{items.length}</span></h2><p>{items.reduce((sum, lead) => sum + lead.value, 0).toLocaleString(undefined, { maximumFractionDigits: 2 })} total</p></div></div><div className="pipeline-cards">{items.length ? items.map(lead => <article className="pipeline-card" key={lead.id}><strong>{lead.name}</strong><p>{lead.company || 'No company'}</p><b>{lead.value.toLocaleString(undefined, { maximumFractionDigits: 2 })}</b><label>Stage<select aria-label={`Stage for ${lead.name}`} value={lead.status} disabled={savingId !== null} onChange={event => changeStage(lead, event.target.value)}>{stages.map(option => <option key={option}>{option}</option>)}</select></label></article>) : <p className="pipeline-empty">No leads in this stage</p>}</div></section>; })}</div></>}
  </div>;
}
