import Icon from './Icon';
export default function KPICard({ label, value, change, icon, tone = 'blue' }) { return <article className="kpi-card">
  <div className={`kpi-icon ${tone}`}><Icon name={icon} size={20}/></div><button className="kpi-more"><Icon name="dots" size={19}/></button>
  <p>{label}</p><h2>{value}</h2><div className="trend"><span><Icon name="arrowUp" size={13}/>{change}</span><em>vs last month</em></div>
</article>; }
