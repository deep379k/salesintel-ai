import { useEffect, useState } from 'react';
import { fetchAnalytics } from '../services/aiAnalysis';

export default function Forecasting() {
  const [data, setData] = useState(null), [error, setError] = useState('');
  async function load() { setError(''); setData(null); try { setData(await fetchAnalytics()); } catch (err) { setError(err.message); } }
  useEffect(() => { load(); }, []);
  return <div className="page"><section className="page-title"><div><p className="eyebrow">INSIGHTS</p><h1>Forecasting &amp; analysis</h1><p className="subtext">Simple baselines based on your saved records.</p></div><button className="secondary-button" onClick={load}>Refresh</button></section>
    {error ? <p className="panel state-message error-message" role="alert">{error} <button onClick={load}>Retry</button></p> : !data ? <p className="panel state-message">Loading analysis…</p> : <>
      <section className="panel assistant-panel"><h3>Monthly sales baseline</h3>{data.forecast.available ? <><p>Estimate for {data.forecast.target_month}: <strong>{Number(data.forecast.forecast).toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</strong></p><p>Recent monthly range: {Number(data.forecast.recent_min).toLocaleString()}–{Number(data.forecast.recent_max).toLocaleString()} (historical range, not a prediction interval).</p><p className="metric-note">{data.forecast.method} Currency is not configured.</p><ul>{data.forecast.months.map(item => <li key={item.month}>{item.month}: {item.sales.toLocaleString()}</li>)}</ul></> : <p className="metric-note">{data.forecast.message}</p>}</section>
      <section className="panel assistant-panel workspace-summary"><h3>Lead stages</h3><p className="metric-note">Current lead counts by stage; this is a descriptive grouping.</p><p>{data.segments.map(item => `${item.stage}: ${item.count}`).join(' · ')}</p></section>
      <section className="panel assistant-panel workspace-summary"><h3>Unusual transaction amounts</h3>{data.anomalies.available ? <><p>{data.anomalies.outlier_count} amounts flagged outside {data.anomalies.lower_bound.toFixed(2)}–{data.anomalies.upper_bound.toFixed(2)}.</p><p className="metric-note">{data.anomalies.method}</p></> : <p className="metric-note">{data.anomalies.message}</p>}</section>
      <section className="panel assistant-panel workspace-summary"><h3>Customer churn</h3><p className="metric-note">{data.churn.message}</p></section>
    </>}
  </div>;
}
