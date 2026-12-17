import Icon from './Icon';

const nav = [
  ['dashboard', 'Overview', 'grid'], ['analytics', 'Sales analytics', 'chart'], ['leads', 'Lead management', 'users'], ['leadgeneration', 'Lead generation', 'users'],
  ['pipeline', 'Sales pipeline', 'funnel'], ['scoring', 'Lead scoring', 'chart'], ['forecasting', 'Forecasting & analysis', 'chart'], ['sentiment', 'Text analysis', 'file'], ['customers', 'Customers', 'briefcase'], ['finance', 'Sales & expenses', 'chart'], ['campaigns', 'Campaigns', 'briefcase'], ['followups', 'Follow-ups', 'calendar'], ['automation', 'Automation', 'calendar'], ['knowledge', 'Knowledge base', 'file'], ['reports', 'Reports', 'file'], ['import', 'Data import', 'file'], ['integrations', 'Integrations', 'briefcase']
];

export default function Sidebar({ activePage, onNavigate, open, user, onSignOut }) {
  return <aside className={`sidebar ${open ? 'open' : ''}`}>
    <div className="brand"><div className="brand-mark">S</div><span>SalesIntel AI</span></div>
    <div className="workspace-label">WORKSPACE</div>
    <nav>{nav.map(([id, label, icon]) => <button key={id} className={`nav-link ${activePage === id ? 'active' : ''}`} onClick={() => onNavigate(id)}><Icon name={icon}/><span>{label}</span></button>)}</nav>
    <div className="sidebar-bottom">
      <button className={`ai-card ${activePage === 'assistant' ? 'active' : ''}`} onClick={() => onNavigate('assistant')}><span className="ai-icon"><Icon name="sparkle" size={17}/></span><span><b>AI Assistant</b><small>Ask anything about sales</small></span><Icon name="chevron" size={15}/></button>
      <div className="user-card"><div className="avatar">{user ? user.username[0].toUpperCase() : 'G'}</div><div><b>{user ? user.username : 'Guest'}</b><small>{user?.role === 'admin' ? 'Administrator' : user ? 'Approved user' : 'Read-only access'}</small></div><button className="sidebar-signout" onClick={onSignOut}>{user ? 'Sign out' : 'Sign in'}</button></div>
    </div>
  </aside>;
}
