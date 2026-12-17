import { useCallback, useEffect, useState } from 'react';
import { listCustomers } from '../services/customers';
import { API, apiFetch } from '../services/api';
import FinanceSummary from '../components/FinanceSummary';

const stages = ['New', 'Contacted', 'Qualified', 'Won', 'Lost'];
const format = value => value.toLocaleString(undefined, { maximumFractionDigits: 2 });
export default function Reports({ leads, loading, error, refresh }) {
  const [customers, setCustomers] = useState([]);
  const [customerLoading, setCustomerLoading] = useState(true);
  const [customerError, setCustomerError] = useState(false);
  const [transactions, setTransactions] = useState(null);
  const [transactionError, setTransactionError] = useState(false);
  const loadCustomers = useCallback(async () => { setCustomerLoading(true); try { setCustomers(await listCustomers()); setCustomerError(false); } catch { setCustomerError(true); } finally { setCustomerLoading(false); } }, []);
  useEffect(() => { loadCustomers(); }, [loadCustomers]);
  const loadTransactions = useCallback(async () => { setTransactions(null); try { const response=await apiFetch(`${API}/api/transactions`); if(!response.ok)throw new Error(); setTransactions(await response.json()); setTransactionError(false); } catch { setTransactionError(true); } }, []);
  useEffect(() => { loadTransactions(); }, [loadTransactions]);
  const rows = stages.map(stage => { const items = leads.filter(lead => lead.status === stage); return { stage, count: items.length, value: items.reduce((sum, lead) => sum + lead.value, 0) }; });
  const closed = leads.filter(lead => ['Won', 'Lost'].includes(lead.status));
  const won = leads.filter(lead => lead.status === 'Won');
  const sales = transactions?.filter(item=>item.kind==='Sale').reduce((sum,item)=>sum+item.amount,0) ?? 0;
  const expenses = transactions?.filter(item=>item.kind==='Expense').reduce((sum,item)=>sum+item.amount,0) ?? 0;
  function download() {
    const data = [['SalesIntel AI summary'], ['Generated at', new Date().toISOString()], ['Customers', customers.length], ['Total leads', leads.length], ['Closed leads', closed.length], ['Win rate of closed leads', closed.length ? `${(won.length / closed.length * 100).toFixed(2)}%` : 'Not available'], [], ['All-time recorded sales', sales], ['All-time recorded expenses', expenses], ['Net result', sales-expenses], [], ['Stage', 'Lead count', 'Deal value'], ...rows.map(row => [row.stage, row.count, row.value]), [], ['Note', 'Recorded transactions and lead values are separate; currency and accounting rules are not configured.']];
    const csv = data.map(row => row.map(value => `"${String(value).replaceAll('"', '""')}"`).join(',')).join('\r\n');
    const url = URL.createObjectURL(new Blob(['\ufeff', csv], { type: 'text/csv;charset=utf-8' }));
    const link = document.createElement('a'); link.href = url; link.download = 'salesintel-summary.csv'; link.click(); URL.revokeObjectURL(url);
  }
  return <div className="page"><section className="page-title"><div><p className="eyebrow">WORKSPACE</p><h1>Reports</h1><p className="subtext">A current summary of your saved business data.</p></div><button className="primary-button" disabled={loading || customerLoading || error || customerError || transactions === null || transactionError} onClick={download}>Download CSV</button></section>
    {loading || customerLoading ? <div className="panel state-message">Loading report…</div> : error || customerError ? <div className="panel state-message error-message">Could not load report data. Check the backend and try again. <button onClick={() => { refresh(); loadCustomers(); }}>Retry</button></div> : <><section className="kpi-grid"><article className="kpi-card"><p>Total leads</p><h2>{leads.length}</h2></article><article className="kpi-card"><p>Customers</p><h2>{customers.length}</h2></article><article className="kpi-card"><p>Closed leads</p><h2>{closed.length}</h2></article><article className="kpi-card"><p>Win rate of closed leads</p><h2>{closed.length ? `${format(won.length / closed.length * 100)}%` : '—'}</h2></article></section><section className="panel report-panel"><div className="panel-head"><div><h3>Lead summary</h3><p>Current lead counts and entered deal values by stage</p></div></div><div className="table-scroll"><table><thead><tr><th>Stage</th><th>Lead count</th><th>Deal value</th></tr></thead><tbody>{rows.map(row => <tr key={row.stage}><td><strong>{row.stage}</strong></td><td>{row.count}</td><td>{format(row.value)}</td></tr>)}</tbody></table></div></section><p className="metric-note">Values are entered lead amounts; currency is not configured. Win rate is won leads divided by won and lost leads. This report reflects current records, not historical sales.</p></>}
    <FinanceSummary />
    {transactionError && <p className="error-message">Could not load transaction data for the CSV. <button onClick={loadTransactions}>Retry</button></p>}
  </div>;
}
