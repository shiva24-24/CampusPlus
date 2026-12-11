import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  CheckCircle2,
  ClipboardList,
  Clock,
  Inbox,
  RefreshCw,
  Search,
  SearchCheck,
  SlidersHorizontal,
  Wrench,
} from 'lucide-react';
import { STATUS_LIST, api } from '../api/client';
import { DepartmentBadge, StatusBadge, formatDateTime } from './Badges';
import ComplaintModal from './ComplaintModal';

export default function DepartmentPortal({ user }) {
  const [complaints, setComplaints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedComplaint, setSelectedComplaint] = useState(null);

  const loadComplaints = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getDepartmentComplaints();
      setComplaints(data);
      setSelectedComplaint((prev) =>
        prev ? data.find((c) => c.complaint_code === prev.complaint_code) || null : null
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadComplaints();
  }, [loadComplaints]);

  const counts = useMemo(() => {
    return {
      total: complaints.length,
      assigned: complaints.filter((c) => c.status === 'Assigned').length,
      review: complaints.filter((c) => c.status === 'Under Review').length,
      progress: complaints.filter((c) => c.status === 'In Progress').length,
      resolved: complaints.filter((c) => c.status === 'Resolved').length,
    };
  }, [complaints]);

  const visibleComplaints = useMemo(() => {
    return complaints.filter((c) => {
      if (statusFilter !== 'All' && c.status !== statusFilter) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.trim().toLowerCase();
        return (
          c.complaint_code.toLowerCase().includes(q) ||
          c.clear_description.toLowerCase().includes(q) ||
          c.original_text.toLowerCase().includes(q) ||
          c.student.full_name.toLowerCase().includes(q) ||
          c.student.email.toLowerCase().includes(q) ||
          (c.student.student_roll_no || '').toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [complaints, statusFilter, searchQuery]);

  async function handleUpdateStatus(complaintCode, payload) {
    const updated = await api.updateDepartmentStatus(complaintCode, payload);
    setComplaints((prev) =>
      prev.map((c) => (c.complaint_code === complaintCode ? updated : c))
    );
    setSelectedComplaint(updated);
  }

  return (
    <div className="portal-content">
      {/* Department Banner */}
      <section className="dept-hero-banner">
        <div>
          <span className="dept-hero-kicker">Department Workspace</span>
          <h2 className="dept-hero-title">{user.department_name}</h2>
          <p className="dept-hero-sub">
            Review AI-routed student issues assigned exclusively to your
            department and keep resolution progress transparent.
          </p>
        </div>
        <DepartmentBadge departmentName={user.department_name} />
      </section>

      {/* KPI Strip */}
      <section className="kpi-grid kpi-grid-5">
        <div className="kpi-card">
          <div className="kpi-icon kpi-indigo">
            <ClipboardList size={19} />
          </div>
          <div>
            <span className="kpi-label">Total Assigned</span>
            <strong className="kpi-value">{counts.total}</strong>
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-icon kpi-blue">
            <Clock size={19} />
          </div>
          <div>
            <span className="kpi-label">Assigned</span>
            <strong className="kpi-value">{counts.assigned}</strong>
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-icon kpi-amber">
            <SearchCheck size={19} />
          </div>
          <div>
            <span className="kpi-label">Under Review</span>
            <strong className="kpi-value">{counts.review}</strong>
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-icon kpi-purple">
            <Wrench size={19} />
          </div>
          <div>
            <span className="kpi-label">In Progress</span>
            <strong className="kpi-value">{counts.progress}</strong>
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-icon kpi-emerald">
            <CheckCircle2 size={19} />
          </div>
          <div>
            <span className="kpi-label">Resolved</span>
            <strong className="kpi-value">{counts.resolved}</strong>
          </div>
        </div>
      </section>

      {/* Assigned Complaints Queue */}
      <section className="panel-card">
        <div className="panel-header panel-header-wrap">
          <div>
            <h2 className="panel-title">Department Complaint Queue</h2>
            <p className="panel-subtitle">
              Click any complaint to inspect student details, original text, AI
              summary, and update its status.
            </p>
          </div>
          <button
            type="button"
            className="btn-ghost"
            onClick={loadComplaints}
            disabled={loading}
          >
            <RefreshCw size={15} className={loading ? 'spin' : ''} />
            <span>Refresh Queue</span>
          </button>
        </div>

        <div className="filter-toolbar">
          <div className="status-pills">
            {['All', ...STATUS_LIST].map((st) => (
              <button
                key={st}
                type="button"
                className={`filter-pill ${
                  statusFilter === st ? 'is-active' : ''
                }`}
                onClick={() => setStatusFilter(st)}
              >
                {st}
              </button>
            ))}
          </div>
          <div className="search-box">
            <Search size={15} />
            <input
              type="text"
              placeholder="Search ID, student name, roll no, issue..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
        </div>

        {error && <div className="alert-error">{error}</div>}

        {loading ? (
          <div className="empty-state">Loading department complaints...</div>
        ) : visibleComplaints.length === 0 ? (
          <div className="empty-state">
            <Inbox size={30} />
            <p>
              {complaints.length === 0
                ? 'No complaints are currently assigned to your department.'
                : 'No complaints match the active filters.'}
            </p>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Complaint ID</th>
                  <th>Student</th>
                  <th>AI Clear Problem Description</th>
                  <th>Status</th>
                  <th>Updated</th>
                  <th className="text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                {visibleComplaints.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <span className="complaint-code">{item.complaint_code}</span>
                    </td>
                    <td>
                      <div className="table-student-cell">
                        <strong>{item.student.full_name}</strong>
                        <span>
                          {item.student.student_roll_no
                            ? `${item.student.student_roll_no} · `
                            : ''}
                          {item.student.email}
                        </span>
                      </div>
                    </td>
                    <td>
                      <div className="table-desc-cell">
                        <p>{item.clear_description}</p>
                        <small title={item.original_text}>
                          Original: {item.original_text}
                        </small>
                      </div>
                    </td>
                    <td>
                      <StatusBadge status={item.status} />
                    </td>
                    <td className="timestamp-cell">
                      {formatDateTime(item.updated_at)}
                    </td>
                    <td className="text-right">
                      <button
                        type="button"
                        className="btn-outline-sm"
                        onClick={() => setSelectedComplaint(item)}
                      >
                        <SlidersHorizontal size={14} />
                        <span>Manage</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <ComplaintModal
        complaint={selectedComplaint}
        mode="department"
        onClose={() => setSelectedComplaint(null)}
        onUpdateStatus={handleUpdateStatus}
      />
    </div>
  );
}
