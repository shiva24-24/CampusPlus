import { useState } from 'react';
import {
  Building2,
  GraduationCap,
  Hash,
  Lock,
  Mail,
  ShieldCheck,
  Sparkles,
  User,
} from 'lucide-react';
import { api } from '../api/client';

const PORTALS = [
  { id: 'student', label: 'Student', icon: GraduationCap },
  { id: 'department', label: 'Department', icon: Building2 },
  { id: 'admin', label: 'Admin', icon: ShieldCheck },
];

export default function AuthPortal({ onAuthSuccess }) {
  const [activePortal, setActivePortal] = useState('student');
  const [studentMode, setStudentMode] = useState('login');
  const [fullName, setFullName] = useState('');
  const [rollNo, setRollNo] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  function switchPortal(portalId) {
    setActivePortal(portalId);
    setError('');
    if (portalId !== 'student') {
      setStudentMode('login');
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      let result;
      if (activePortal === 'student' && studentMode === 'register') {
        result = await api.registerStudent({
          full_name: fullName,
          email,
          password,
          student_roll_no: rollNo.trim() || null,
        });
      } else {
        result = await api.login({ email, password }, activePortal);
      }
      onAuthSuccess(result.access_token, result.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const isRegister = activePortal === 'student' && studentMode === 'register';

  return (
    <div className="auth-page">
      <div className="auth-card auth-card-centered">
        <div className="auth-brand-header">
          <div className="brand-mark">
            <Sparkles size={20} />
          </div>
          <h1 className="auth-brand-title">CampusPulse</h1>
        </div>

        <div className="portal-tabs" role="tablist" aria-label="Portal selection">
          {PORTALS.map((portal) => {
            const Icon = portal.icon;
            const isActive = activePortal === portal.id;
            return (
              <button
                key={portal.id}
                type="button"
                role="tab"
                aria-selected={isActive}
                className={`portal-tab ${isActive ? 'is-active' : ''}`}
                onClick={() => switchPortal(portal.id)}
              >
                <Icon size={15} />
                <span>{portal.label}</span>
              </button>
            );
          })}
        </div>

        {activePortal === 'student' && (
          <div className="mode-toggle">
            <button
              type="button"
              className={studentMode === 'login' ? 'is-active' : ''}
              onClick={() => {
                setStudentMode('login');
                setError('');
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={studentMode === 'register' ? 'is-active' : ''}
              onClick={() => {
                setStudentMode('register');
                setError('');
              }}
            >
              Register
            </button>
          </div>
        )}

        {error && <div className="alert-error">{error}</div>}

        <form className="auth-form" onSubmit={handleSubmit}>
          {isRegister && (
            <>
              <div className="field-group">
                <label htmlFor="auth-fullname">Full Name</label>
                <div className="input-with-icon">
                  <User size={16} />
                  <input
                    id="auth-fullname"
                    type="text"
                    required
                    placeholder="Full name"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                  />
                </div>
              </div>

              <div className="field-group">
                <label htmlFor="auth-roll">Student ID</label>
                <div className="input-with-icon">
                  <Hash size={16} />
                  <input
                    id="auth-roll"
                    type="text"
                    placeholder="Optional"
                    value={rollNo}
                    onChange={(e) => setRollNo(e.target.value)}
                  />
                </div>
              </div>
            </>
          )}

          <div className="field-group">
            <label htmlFor="auth-email">Email</label>
            <div className="input-with-icon">
              <Mail size={16} />
              <input
                id="auth-email"
                type="email"
                required
                placeholder="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
          </div>

          <div className="field-group">
            <label htmlFor="auth-password">Password</label>
            <div className="input-with-icon">
              <Lock size={16} />
              <input
                id="auth-password"
                type="password"
                required
                minLength={6}
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
          </div>

          <button
            type="submit"
            className="btn-primary btn-full"
            disabled={loading}
          >
            {loading
              ? 'Please wait...'
              : isRegister
              ? 'Create Account'
              : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
}
