import { useCallback, useEffect, useState } from 'react';
import { API, apiFetch } from '../services/api';
const format = value => value.toLocaleString(undefined, {minimumFractionDigits:2, maximumFractionDigits:2});
export default function FinanceSummary() {
  const [data,setData]=useState(null), [error,setError]=useState(false);
  const load=useCallback(async()=>{setData(null);try{const response=await apiFetch(`${API}/api/transactions`);if(!response.ok)throw new Error();setData(await response.json());setError(false);}catch{setError(true);}},[]);
  useEffect(()=>{load();},[load]);
  const total=kind=>data.filter(item=>item.kind===kind).reduce((sum,item)=>sum+item.amount,0);
  return <section className="finance-overview"><div className="panel-head"><div><h3>Recorded sales & expenses</h3><p>All-time transactions</p></div></div>{error?<p className="state-message error-message">Could not load transactions. <button onClick={load}>Retry</button></p>:!data?<p className="state-message">Loading transactions…</p>:<><div className="finance-grid"><article className="kpi-card"><p>Recorded sales</p><h2>{format(total('Sale'))}</h2></article><article className="kpi-card"><p>Recorded expenses</p><h2>{format(total('Expense'))}</h2></article><article className="kpi-card"><p>Net result</p><h2>{format(total('Sale')-total('Expense'))}</h2></article></div><p className="metric-note">Net result is recorded sales minus recorded expenses. Currency and accounting rules are not configured.</p></>}</section>;
}
