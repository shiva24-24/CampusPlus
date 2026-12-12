import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  Clock,
  Cpu,
  HeartHandshake,
  Landmark,
  SearchCheck,
  Sparkles,
  Wrench,
} from 'lucide-react';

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
    'Mental Health Support Department': { cls: 'dept-mental', icon: HeartHandshake },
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

export function PriorityBadge({ priority = 'Normal' }) {
  const map = {
    Normal: { cls: 'priority-normal' },
    High: { cls: 'priority-high' },
    Urgent: { cls: 'priority-urgent' },
  };
  const cfg = map[priority] || map.Normal;
  return (
    <span className={`priority-badge ${cfg.cls}`}>
      {priority !== 'Normal' && <AlertTriangle size={12} strokeWidth={2.2} />}
      <span>{priority} Priority</span>
    </span>
  );
}

export function CategoryBadge({ category }) {
  if (!category) return null;
  return <span className="category-chip">{category}</span>;
}
