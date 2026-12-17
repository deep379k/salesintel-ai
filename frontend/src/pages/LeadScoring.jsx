import { useCallback, useEffect, useState } from 'react';
import { listLeadScores } from '../services/leadScoring';

export default function LeadScoring({ onNavigate }) {
  const [scores, setScores] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const load = useCallback(async () => {
    setLoading(true); setError('');
    try { setScores(await listLeadScores()); }
    catch (err) { setError(err.message || 'Could not load lead scores.'); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  return <div className="page">
    <section className="page-title"><div><p className="eyebrow">WORKSPACE</p><h1>Lead scoring</h1><p className="subtext">Review the readiness of your open leads.</p></div><button className="primary-button" onClick={() => onNavigate('leads')}>Manage leads</button></section>
    <section className="panel assistant-panel"><h3>How scores work</h3><p className="metric-note">This is a simple rule-based readiness score, not a prediction of conversion. Stage: New 20, Contacted 40, Qualified 60 points; email 20, company 10, linked customer 10. Maximum 100. Won and Lost leads are excluded.</p></section>
    <section className="panel lead-workspace workspace-summary">
      {loading ? <p className="state-message">Loading lead scores…</p> : error ? <p className="state-message error-message" role="alert">{error} <button onClick={load}>Retry</button></p> : !scores.length ? <div className="overview-empty"><h2>No open leads to score</h2><p>Add a lead or update its stage to see a readiness score.</p><button className="primary-button" onClick={() => onNavigate('leads')}>Go to lead management</button></div> : <div className="table-scroll"><table><thead><tr><th>Lead</th><th>Company</th><th>Stage</th><th>Score</th><th>Score details</th></tr></thead><tbody>{scores.map(lead => <tr key={lead.id}><td><strong>{lead.name}</strong></td><td>{lead.company || '—'}</td><td><span className="status-pill">{lead.status}</span></td><td><strong>{lead.score} / 100</strong></td><td><details><summary>View factors</summary>{lead.factors.map(factor => <div key={factor.label}>{factor.label}: {factor.points} points</div>)}{lead.suggestions?.map(item => <div key={item}>• {item}</div>)}</details></td></tr>)}</tbody></table></div>}
    </section>
  </div>;
}
