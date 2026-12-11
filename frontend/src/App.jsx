import { useEffect, useState } from 'react';
import { Sparkles } from 'lucide-react';
import {
  api,
  clearAuthSession,
  getStoredToken,
  getStoredUser,
  saveAuthSession,
} from './api/client';
import Navbar from './components/common/Navbar';
import AdminPortal from './portals/AdminPortal';
import AuthPortal from './portals/AuthPortal';
import DepartmentPortal from './portals/DepartmentPortal';
import StudentPortal from './portals/StudentPortal';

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

  return (
    <div className="app-shell">
      <Navbar user={user} onLogout={handleLogout} />
      <main className="main-container">
        {user.role === 'student' && <StudentPortal user={user} />}
        {user.role === 'department' && <DepartmentPortal user={user} />}
        {user.role === 'admin' && <AdminPortal user={user} />}
      </main>
    </div>
  );
}
