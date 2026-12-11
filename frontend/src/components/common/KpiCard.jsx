export default function KpiCard({ icon: Icon, toneClass, label, value }) {
  return (
    <div className="kpi-card">
      <div className={`kpi-icon ${toneClass}`}>
        <Icon size={19} />
      </div>
      <div>
        <span className="kpi-label">{label}</span>
        <strong className="kpi-value">{value}</strong>
      </div>
    </div>
  );
}
