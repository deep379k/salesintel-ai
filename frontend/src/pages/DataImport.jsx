import { useState } from 'react';
import { apiFetch } from '../services/api';

const statuses = ['New', 'Contacted', 'Qualified', 'Won', 'Lost'];
function parseCSV(text) {
  const rows = []; let row = [], field = '', quoted = false, closed = false;
  text = text.replace(/^\uFEFF/, '');
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) { if (c === '"' && text[i + 1] === '"') { field += '"'; i++; } else if (c === '"') { quoted = false; closed = true; } else field += c; }
    else if (c === '"' && field === '' && !closed) quoted = true;
    else if (c === ',') { row.push(field); field = ''; closed = false; }
    else if (c === '\n' || c === '\r') { if (c === '\r' && text[i + 1] === '\n') i++; row.push(field); if (row.some(v => v.trim())) rows.push(row); row = []; field = ''; closed = false; }
    else { if (closed || c === '"') throw new Error('Invalid CSV quoting.'); field += c; }
  }
  if (quoted) throw new Error('Unclosed quoted field in CSV.');
  row.push(field); if (row.some(v => v.trim())) rows.push(row);
  return rows;
}
export default function DataImport({ refresh }) {
  const [records, setRecords] = useState([]), [reasons, setReasons] = useState([]), [checking, setChecking] = useState(false), [error, setError] = useState(''), [message, setMessage] = useState(''), [saving, setSaving] = useState(false), [filename, setFilename] = useState('');
  async function selectFile(event) {
    const file = event.target.files?.[0]; setRecords([]); setReasons([]); setError(''); setMessage(''); setFilename(file?.name || '');
    if (!file) return;
    if (file.size > 1024 * 1024) { setError('Choose a CSV file smaller than 1 MB.'); return; }
    try {
      const rows = parseCSV(await file.text());
      if (rows.length < 2) throw new Error('Add a header row and at least one lead.');
      const headers = rows[0].map(v => v.trim().toLowerCase());
      if (new Set(headers).size !== headers.length) throw new Error('Column names must be unique.');
      if (!headers.includes('name')) throw new Error('The CSV must contain a name column.');
      if (rows.length > 1001) throw new Error('Import up to 1,000 leads at a time.');
      const parsed = rows.slice(1).map((values, index) => {
        if (values.length !== headers.length) throw new Error(`Row ${index + 2}: column count does not match the header.`);
        const get = key => (values[headers.indexOf(key)] || '').trim();
        const name = get('name'), status = get('status') || 'New', rawValue = get('value'), value = rawValue ? Number(rawValue) : 0;
        if (!name || name.length > 120) throw new Error(`Row ${index + 2}: name is required and must be at most 120 characters.`);
        if (!statuses.includes(status)) throw new Error(`Row ${index + 2}: status must be New, Contacted, Qualified, Won, or Lost.`);
        if (!Number.isFinite(value) || value < 0) throw new Error(`Row ${index + 2}: value must be a non-negative number.`);
        if (get('company').length > 120 || get('email').length > 254) throw new Error(`Row ${index + 2}: company or email is too long.`);
        return { name, company: get('company'), email: get('email'), status, value };
      });
      setChecking(true);
      const response = await apiFetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/leads/import/preview`, {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({leads:parsed})});
      if (!response.ok) throw new Error('Could not check duplicates. Check your connection and try again.');
      const result = await response.json(); setRecords(parsed); setReasons(result.reasons);
    } catch (err) { setError(err.message || 'Could not read the CSV file.'); } finally { setChecking(false); }
  }
  async function submit() {
    setSaving(true); setError('');
    try {
      const response = await apiFetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/leads/import`, { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({leads:records}) });
      if (!response.ok) throw new Error('Import failed. Check the backend and try again.');
      const result = await response.json(); setMessage(`Imported ${result.imported} lead${result.imported === 1 ? '' : 's'}; skipped ${result.skipped} duplicate${result.skipped === 1 ? '' : 's'}.`); setRecords([]); setReasons([]); setFilename(''); document.getElementById('csv-file').value = ''; await refresh();
    } catch (err) { setError(err.message || 'Could not connect to the backend.'); } finally { setSaving(false); }
  }
  const ready = reasons.filter(reason => !reason).length;
  return <div className="page"><section className="page-title"><div><p className="eyebrow">WORKSPACE</p><h1>Data import</h1><p className="subtext">Bring your lead data into SalesIntel AI.</p></div></section><section className="panel import-panel"><h3>Import leads from CSV</h3><p>Use columns <b>name</b>, company, email, status, and value. Only name is required. Status defaults to New and value defaults to 0.</p><p>Supported statuses: {statuses.join(', ')}. Matching email addresses are skipped, ignoring case and surrounding spaces. Rows without an email cannot be checked for duplicates.</p><label className="import-file">Choose CSV file<input id="csv-file" type="file" accept=".csv,text/csv" onChange={selectFile} disabled={checking || saving}/></label>{filename && <span className="import-filename">{filename}</span>}{checking && <p>Checking duplicates…</p>}{error && <p className="error-message" role="alert">{error}</p>}{message && <p className="import-success" role="status">{message}</p>}{records.length > 0 && <><div className="import-preview-head"><h3>Preview</h3><span>{ready} ready · {records.length-ready} duplicates to skip</span></div><div className="table-scroll"><table><thead><tr><th>Name</th><th>Company</th><th>Email</th><th>Status</th><th>Value</th><th>Import result</th></tr></thead><tbody>{records.slice(0, 10).map((lead, i) => <tr key={i}><td>{lead.name}</td><td>{lead.company || '—'}</td><td>{lead.email || '—'}</td><td>{lead.status}</td><td>{lead.value}</td><td>{reasons[i] || (lead.email ? 'Ready' : 'Ready (no email)')}</td></tr>)}</tbody></table></div>{records.length > 10 && <p>Showing the first 10 rows.</p>}<p>Duplicates are checked again when you import, in case the workspace changes.</p><button className="primary-button" disabled={saving || !ready} onClick={submit}>{saving ? 'Importing…' : `Import ${ready} lead${ready === 1 ? '' : 's'}`}</button></>}</section></div>;
}
