import { useEffect, useState } from 'react';
import { API, apiFetch } from '../services/api';
export default function RegistrationRequests() {
 const [items,setItems]=useState([]),[error,setError]=useState('');
 async function load(){ try { const response=await apiFetch(`${API}/api/auth/admin/requests`); if(!response.ok)throw new Error('Could not load requests.'); setItems(await response.json()); setError(''); }catch(e){setError(e.message);} }
 useEffect(()=>{load();},[]);
 async function decide(id,approve){try{const response=await apiFetch(`${API}/api/auth/admin/requests/${id}${approve?'/approve':''}`,{method:approve?'POST':'DELETE'});if(!response.ok)throw new Error('Could not update request.');await load();}catch(e){setError(e.message);}}
 return <section className="panel assistant-panel workspace-summary"><h3>Registration requests</h3><p className="metric-note">Approved users can add, edit and delete workspace data. Only administrators manage accounts and integrations.</p>{error&&<p className="error-message">{error}</p>}{!items.length?<p>No pending requests.</p>:items.map(item=><p key={item.id}><strong>{item.username}</strong> <button className="text-button" onClick={()=>decide(item.id,true)}>Approve</button> · <button className="text-button" onClick={()=>decide(item.id,false)}>Decline</button></p>)}</section>;
}
