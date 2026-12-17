import { useState } from 'react';
import { API, apiFetch } from '../services/api';

const questionExamples = [
  'What are my recorded sales?', 'How much have I spent?', 'What is the net result?',
  'How many leads do I have?', 'How many qualified leads do I have?', 'How many customers do I have?',
  'What is my open pipeline value?', 'How many pending follow-ups do I have?',
  'How many completed follow-ups do I have?', 'How many active campaigns do I have?',
];

export default function WorkspaceTextQuestion({ onNavigate }) {
  const [question, setQuestion] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [recentQuestions, setRecentQuestions] = useState([]);

  function selectPeriod(period) {
    const now = new Date();
    const year = now.getUTCFullYear(), month = now.getUTCMonth();
    const iso = value => value.toISOString().slice(0, 10);
    let start = '', end = '';
    if (period === 'month') { start = iso(new Date(Date.UTC(year, month, 1))); end = iso(now); }
    if (period === 'lastMonth') { start = iso(new Date(Date.UTC(year, month - 1, 1))); end = iso(new Date(Date.UTC(year, month, 0))); }
    if (period === 'year') { start = iso(new Date(Date.UTC(year, 0, 1))); end = iso(now); }
    setStartDate(start); setEndDate(end); setResult(null); setError('');
  }

  async function submit(event) {
    event.preventDefault();
    if (!question.trim()) return;
    if ((startDate && !endDate) || (!startDate && endDate)) { setResult(null); setError('Choose both a start and end date.'); return; }
    if (startDate && startDate > endDate) { setResult(null); setError('The start date must not be after the end date.'); return; }
    setLoading(true); setError(''); setResult(null);
    try {
      const response = await apiFetch(`${API}/api/assistant/workspace-text-question`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: question.trim(), start_date: startDate || null, end_date: endDate || null }),
      });
      if (!response.ok) throw new Error('Could not load the answer. Check your session and backend.');
      const data = await response.json();
      setResult(data);
      if (data.supported) {
        const entry = { question: question.trim(), startDate, endDate };
        setRecentQuestions(previous => [entry, ...previous.filter(item => item.question !== entry.question || item.startDate !== entry.startDate || item.endDate !== entry.endDate)].slice(0, 5));
      }
    } catch (err) { setError(err.message || 'Could not connect to the backend.'); }
    finally { setLoading(false); }
  }

  return <section className="panel assistant-panel workspace-summary">
    <h3>Type a workspace question</h3>
    <p className="metric-note">Ask about saved data, such as “What is my open pipeline value?” Dates filter campaigns by start date, transactions by transaction date, leads, pipeline and customers by creation date, and follow-ups by due date (UTC). Statuses are current.</p>
    <details className="workspace-examples"><summary>See example questions</summary><p className="metric-note">Select an example to put it in the question box. Your selected dates stay in place.</p><div className="workspace-example-list">{questionExamples.map(example => <button type="button" key={example} disabled={loading} onClick={() => { setQuestion(example); setResult(null); setError(''); }}>{example}</button>)}</div></details>
    {recentQuestions.length > 0 && <details className="workspace-examples"><summary>Recent questions</summary><p className="metric-note">Available while you stay on this page. Select one to restore its question and dates.</p><div className="workspace-example-list">{recentQuestions.map(item => <button type="button" disabled={loading} key={JSON.stringify(item)} onClick={() => { setQuestion(item.question); setStartDate(item.startDate); setEndDate(item.endDate); setResult(null); setError(''); }}>{item.question} · {item.startDate ? `${item.startDate} to ${item.endDate}` : 'All time'}</button>)}</div></details>}
    <form className="assistant-search" onSubmit={submit}>
      <label className="sr-only" htmlFor="workspace-text-question">Your workspace question</label>
      <input id="workspace-text-question" value={question} maxLength={300} required disabled={loading} placeholder="Ask about your saved data..." onChange={event => { setQuestion(event.target.value); setResult(null); setError(''); }} />
      <button className="primary-button" disabled={loading}>{loading ? 'Loading…' : 'Ask'}</button>
    </form>
    <div className="workspace-periods" aria-label="Date shortcuts"><button type="button" disabled={loading} onClick={() => selectPeriod('all')}>All time</button><button type="button" disabled={loading} onClick={() => selectPeriod('month')}>Month to date</button><button type="button" disabled={loading} onClick={() => selectPeriod('lastMonth')}>Last month</button><button type="button" disabled={loading} onClick={() => selectPeriod('year')}>Year to date</button></div>
    <div className="workspace-date-filters"><label>From <input type="date" disabled={loading} value={startDate} onChange={event => { setStartDate(event.target.value); setResult(null); setError(''); }} /></label><label>To <input type="date" disabled={loading} value={endDate} onChange={event => { setEndDate(event.target.value); setResult(null); setError(''); }} /></label></div>
    <p className="metric-note">Shortcuts use today’s UTC date. Review or change the dates before asking.</p>
    {loading && <p className="metric-note" role="status">Loading your answer…</p>}
    {error && <p className="error-message" role="alert">{error}</p>}
    {result && <div className="summary-values" aria-live="polite">{result.supported ? <>
      <p>{result.answer.label}: <b>{result.answer.value_type === 'count' ? result.answer.value : Number(result.answer.value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</b></p>
      <small>{result.answer.explanation} {result.answer.period}.{result.answer.value_type === 'amount' ? ' Currency is not configured.' : ''}</small>
      <p><button type="button" className="text-button" onClick={() => onNavigate(result.metric === 'sales' || result.metric === 'expenses' || result.metric === 'net' ? 'finance' : result.metric === 'customers' ? 'customers' : result.metric.includes('followups') ? 'followups' : result.metric.includes('campaigns') ? 'campaigns' : result.metric === 'pipeline' ? 'pipeline' : 'leads')}>View related records →</button></p>
    </> : <p>{result.message}</p>}</div>}
  </section>;
}
