import { useEffect, useState } from 'react';
import {
  Building2,
  GraduationCap,
  LogOut,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import {
  api,
  clearAuthSession,
  getStoredToken,
  getStoredUser,
  saveAuthSession,
} from './api/client';
import AdminPortal from './components/AdminPortal';
import AuthPortal from './components/AuthPortal';
import DepartmentPortal from './components/DepartmentPortal';
import StudentPortal from './components/StudentPortal';

const ROLE_META = {
  student: { label: 'Student Portal', icon: GraduationCap, badgeCls: 'role-student' },
  department: { label: 'Department Portal', icon: Building2, badgeCls: 'role-dept' },
  admin: { label: 'Admin Portal', icon: ShieldCheck, badgeCls: 'role-admin' },
};

export default function App() {
  const [user, setUser] = useState(() => getStoredUser());
  const [verifying, setVerifying] = useState(() => Boolean(getStoredToken()));

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setVerifying(false);
      return;
    }

    let cancelled = false;
    api
      .getMe()
      .then((freshUser) => {
        if (!cancelled) {
          saveAuthSession(token, freshUser);
          setUser(freshUser);
        }
      })
      .catch(() => {
        if (!cancelled) {
          clearAuthSession();
          setUser(null);
        }
      })
      .finally(() => {
        if (!cancelled) setVerifying(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  function handleAuthSuccess(token, loggedInUser) {
    saveAuthSession(token, loggedInUser);
    setUser(loggedInUser);
  }

  function handleLogout() {
    clearAuthSession();
    setUser(null);
  }

  if (verifying) {
    return (
      <div className="boot-screen">
        <div className="brand-mark">
          <Sparkles size={22} />
        </div>
        <p>Loading CampusPulse...</p>
      </div>
    );
  }

  if (!user) {
    return <AuthPortal onAuthSuccess={handleAuthSuccess} />;
  }

  const roleInfo = ROLE_META[user.role] || ROLE_META.student;
  const RoleIcon = roleInfo.icon;

  return (
    <div className="app-shell">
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
                  {user.department_name ||
                    user.student_roll_no ||
                    user.email}
                </span>
              </div>
            </div>

            <button
              type="button"
              className="btn-logout"
              onClick={handleLogout}
            >
              <LogOut size={15} />
              <span>Sign Out</span>
            </button>
          </div>
        </div>
      </header>

      <main className="main-container">
        {user.role === 'student' && <StudentPortal user={user} />}
        {user.role === 'department' && <DepartmentPortal user={user} />}
        {user.role === 'admin' && <AdminPortal user={user} />}
      </main>
    </div>
  );
}
