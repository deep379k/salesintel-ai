import { useCallback, useEffect, useState } from 'react';
import Sidebar from './components/Sidebar';
import Navbar from './components/Navbar';
import Dashboard from './pages/Dashboard';
import PlaceholderPage from './pages/PlaceholderPage';
import LeadManagement from './pages/LeadManagement';
import SalesPipeline from './pages/SalesPipeline';
import SalesAnalytics from './pages/SalesAnalytics';
import Customers from './pages/Customers';
import Reports from './pages/Reports';
import DataImport from './pages/DataImport';
import FollowUps from './pages/FollowUps';
import { listLeads } from './services/leads';
import { API, apiFetch } from './services/api';
import Login from './pages/Login';
import ProfitLoss from './pages/ProfitLoss';
import Campaigns from './pages/Campaigns';
import KnowledgeBase from './pages/KnowledgeBase';
import AIAssistant from './pages/AIAssistant';
import WorkspaceTextQuestion from './components/WorkspaceTextQuestion';
import LeadScoring from './pages/LeadScoring';
import Forecasting from './pages/Forecasting';
import SentimentAnalysis from './pages/SentimentAnalysis';
import LeadGeneration from './pages/LeadGeneration';
import Automation from './pages/Automation';
import Integrations from './pages/Integrations';
import Registration from './components/Registration';
import RegistrationRequests from './components/RegistrationRequests';

const pageMeta = {
  analytics: ['Sales analytics', 'Track performance, revenue, and team activity.'],
  leads: ['Lead management', 'Organize every opportunity from first touch to close.'],
  leadgeneration: ['Lead generation', 'Find leads from customers.'],
  automation: ['Automation', 'Review follow-ups.'],
  integrations: ['Integrations', 'Connect your workspace.'],
  scoring: ['Lead scoring', 'Review lead readiness.'],
  forecasting: ['Forecasting & analysis', 'Explore saved data.'],
  sentiment: ['Text analysis', 'Analyze text locally.'],
  pipeline: ['Sales pipeline', 'See deals move through every stage.'],
  customers: ['Customers', 'Build a more complete picture of your customers.'],
  reports: ['Reports', 'Create focused reports for your business.'],
  import: ['Data import', 'Import leads from a CSV file.'],
  followups: ['Follow-ups', 'Track your scheduled outreach.'],
  finance: ['Sales & expenses', 'Track recorded transactions.'],
  campaigns: ['Campaigns', 'Plan and track campaigns.'],
  knowledge: ['Knowledge base', 'Store and search business notes.'],
  assistant: ['AI assistant', 'Ask for a concise answer from your sales data.'],
};

export default function App() {
  const [activePage, setActivePage] = useState(() => new URLSearchParams(window.location.search).has('gmail') ? 'integrations' : 'dashboard');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [leads, setLeads] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [auth, setAuth] = useState(null);
  const [authError, setAuthError] = useState(false);
  const [showLogin, setShowLogin] = useState(false);
  const [showRegistration, setShowRegistration] = useState(false);
  const checkAuth = useCallback(async () => { try { const response = await apiFetch(`${API}/api/auth/status`); if (!response.ok) throw new Error(); setAuth(await response.json()); setAuthError(false); } catch { setAuthError(true); } }, []);
  useEffect(() => { checkAuth(); }, [checkAuth]);
  const refresh = useCallback(async () => {
    setLoading(true);
    try { setLeads(await listLeads()); setError(false); }
    catch { setError(true); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { if (auth) refresh(); }, [!!auth, refresh]);
  useEffect(() => { const prompt = () => setShowLogin(true); window.addEventListener('salesintel-signin-required', prompt); return () => window.removeEventListener('salesintel-signin-required', prompt); }, []);
  async function signOut() { try { const response = await apiFetch(`${API}/api/auth/logout`, {method:'POST'}); if (!response.ok) throw new Error(); setActivePage('dashboard'); setAuth({...auth,user:null}); await refresh(); } catch { alert('Could not sign out. Check your connection and try again.'); } }
  if (authError) return <div className="login-screen"><section className="panel state-message">Cannot connect to the backend. <button onClick={checkAuth}>Retry</button></section></div>;
  if (!auth) return <div className="login-screen">Loading workspace…</div>;
  if (showRegistration) return <Registration onBack={() => setShowRegistration(false)} />;
  if (showLogin) return <><Login configured={auth.configured} onSuccess={user => { setAuth({configured:true,user}); setShowLogin(false); refresh(); }} /><div className="guest-return"><button onClick={() => setShowLogin(false)}>Continue as guest</button>{auth.configured && <button onClick={() => setShowRegistration(true)}>Request an account</button>}</div></>;
  const page = activePage === 'dashboard'
    ? <Dashboard leads={leads} loading={loading} error={error} onNavigate={setActivePage} onRetry={refresh} />
    : activePage === 'leads' ? <LeadManagement leads={leads} loading={loading} error={error} refresh={refresh} />
    : activePage === 'leadgeneration' ? <LeadGeneration refresh={refresh} onNavigate={setActivePage} />
    : activePage === 'automation' ? <Automation onNavigate={setActivePage} />
    : activePage === 'integrations' ? <Integrations refresh={refresh} />
    : activePage === 'scoring' ? <LeadScoring onNavigate={setActivePage} />
    : activePage === 'forecasting' ? <Forecasting />
    : activePage === 'sentiment' ? <SentimentAnalysis />
    : activePage === 'pipeline' ? <SalesPipeline leads={leads} loading={loading} error={error} refresh={refresh} onNavigate={setActivePage} />
    : activePage === 'analytics' ? <SalesAnalytics leads={leads} loading={loading} error={error} refresh={refresh} onNavigate={setActivePage} />
    : activePage === 'customers' ? <Customers />
    : activePage === 'reports' ? <Reports leads={leads} loading={loading} error={error} refresh={refresh} />
    : activePage === 'import' ? <DataImport refresh={refresh} />
    : activePage === 'followups' ? <FollowUps leads={leads} leadsLoading={loading} leadsError={error} onNavigate={setActivePage} />
    : activePage === 'finance' ? <ProfitLoss />
    : activePage === 'campaigns' ? <Campaigns />
    : activePage === 'knowledge' ? <KnowledgeBase />
    : activePage === 'assistant' ? <><AIAssistant onNavigate={setActivePage} /><WorkspaceTextQuestion onNavigate={setActivePage} /></>
    : <PlaceholderPage title={pageMeta[activePage]?.[0] || 'Coming soon'} description={pageMeta[activePage]?.[1]} />;

  return <div className="app-shell">
    <Sidebar activePage={activePage} onNavigate={(pageName) => { setActivePage(pageName); setSidebarOpen(false); }} open={sidebarOpen} user={auth.user} onSignOut={auth.user ? signOut : () => setShowLogin(true)} />
    <div className="content-shell">
      <Navbar onMenu={() => setSidebarOpen(true)} title={activePage === 'dashboard' ? 'Overview' : pageMeta[activePage]?.[0]} />
      {!auth.user && <div className="guest-banner">You're viewing this workspace in read-only mode. <button onClick={() => setShowLogin(true)}>{auth.configured ? 'Sign in or request an account to make changes' : 'Set up administrator'}</button></div>}<main>{page}{activePage === 'dashboard' && auth.user?.role === 'admin' && <div className="page"><RegistrationRequests /></div>}</main>
      <footer className="site-credit">Designed &amp; managed by Deepanshu</footer>
    </div>
  </div>;
}
