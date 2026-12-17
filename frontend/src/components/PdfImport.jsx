import { useState } from 'react';
import { API, apiFetch } from '../services/api';

export default function PdfImport({ onExtract }) {
  const [error, setError] = useState(''), [busy, setBusy] = useState(false);
  async function upload(event) {
    const file = event.target.files?.[0]; event.target.value = '';
    if (!file) return;
    setError('');
    if (!/\.pdf$/i.test(file.name) || file.size > 5000000) { setError('Choose a PDF smaller than 5 MB.'); return; }
    setBusy(true);
    try {
      const response = await apiFetch(`${API}/api/knowledge/extract-pdf`, { method: 'POST', headers: { 'Content-Type': 'application/pdf' }, body: file });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Unable to read PDF.');
      onExtract({ title: file.name.replace(/\.pdf$/i, '').slice(0, 200), content: data.content });
    } catch (err) { setError(err.message || 'Unable to read PDF.'); }
    finally { setBusy(false); }
  }
  return <div><label>Import PDF text (up to 5 MB, 100 pages)<input type="file" accept=".pdf,application/pdf" disabled={busy} onChange={upload}/></label>{busy && <p>Extracting text…</p>}{error && <p className="error-message" role="alert">{error}</p>}</div>;
}
