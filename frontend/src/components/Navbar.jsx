import Icon from './Icon';

export default function Navbar({ onMenu, title }) { return <header className="navbar">
  <button className="menu-button" onClick={onMenu}><Icon name="menu" /></button>
  <div className="breadcrumb"><span>Workspace</span><span className="slash">/</span><b>{title}</b></div>
  <div className="nav-actions"><span className="workspace-badge"><span aria-hidden="true">✦</span> Your growth workspace</span></div>
</header>; }
