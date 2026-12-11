import {
  Building2,
  GraduationCap,
  LogOut,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';

const ROLE_META = {
  student: { label: 'Student Portal', icon: GraduationCap, badgeCls: 'role-student' },
  department: { label: 'Department Portal', icon: Building2, badgeCls: 'role-dept' },
  admin: { label: 'Admin Portal', icon: ShieldCheck, badgeCls: 'role-admin' },
};

export default function Navbar({ user, onLogout }) {
  const roleInfo = ROLE_META[user.role] || ROLE_META.student;
  const RoleIcon = roleInfo.icon;

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <div className="topbar-left">
          <div className="brand-mark brand-mark-sm">
            <Sparkles size={18} />
          </div>
          <span className="topbar-brand">CampusPulse</span>
          <span className={`role-pill ${roleInfo.badgeCls}`}>
            <RoleIcon size={13} />
            <span>{roleInfo.label}</span>
          </span>
        </div>

        <div className="topbar-right">
          <div className="user-chip">
            <div className="user-avatar">
              {user.full_name?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div className="user-chip-text">
              <strong>{user.full_name}</strong>
              <span>
                {user.department_name || user.student_roll_no || user.email}
              </span>
            </div>
          </div>

          <button type="button" className="btn-logout" onClick={onLogout}>
            <LogOut size={15} />
            <span>Sign Out</span>
          </button>
        </div>
      </div>
    </header>
  );
}
