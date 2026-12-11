import {
  Building2,
  CheckCircle2,
  Clock,
  Cpu,
  Landmark,
  SearchCheck,
  Sparkles,
  Wrench,
} from 'lucide-react';

export function formatDateTime(value) {
  if (!value) return '—';
  try {
    return new Intl.DateTimeFormat('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    }).format(new Date(value));
  } catch {
    return value;
  }
}

export function StatusBadge({ status }) {
  const map = {
    Assigned: { cls: 'badge-assigned', icon: Clock },
    'Under Review': { cls: 'badge-review', icon: SearchCheck },
    'In Progress': { cls: 'badge-progress', icon: Wrench },
    Resolved: { cls: 'badge-resolved', icon: CheckCircle2 },
  };
  const cfg = map[status] || map.Assigned;
  const Icon = cfg.icon;
  return (
    <span className={`status-badge ${cfg.cls}`}>
      <Icon size={13} strokeWidth={2.2} />
      <span>{status}</span>
    </span>
  );
}

export function DepartmentBadge({ departmentName }) {
  const map = {
    'Finance Department': { cls: 'dept-finance', icon: Landmark },
    'Technical Support Department': { cls: 'dept-tech', icon: Cpu },
    'Hostel Administration Department': { cls: 'dept-hostel', icon: Building2 },
  };
  const cfg = map[departmentName] || { cls: 'dept-tech', icon: Sparkles };
  const Icon = cfg.icon;
  return (
    <span className={`dept-badge ${cfg.cls}`}>
      <Icon size={13} strokeWidth={2.1} />
      <span>{departmentName}</span>
    </span>
  );
}
