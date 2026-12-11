import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  CheckCircle2,
  ClipboardList,
  Clock,
  Inbox,
  RefreshCw,
  SearchCheck,
  SlidersHorizontal,
  Wrench,
} from 'lucide-react';
import { api } from '../api/client';
import { formatDateTime } from '../utils/formatters';
import { DepartmentBadge, StatusBadge } from '../components/common/Badges';
import ComplaintFilters from '../components/common/ComplaintFilters';
import KpiCard from '../components/common/KpiCard';
import ComplaintModal from '../components/complaints/ComplaintModal';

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

  const counts = useMemo(() => ({
    total: complaints.length,
    assigned: complaints.filter((c) => c.status === 'Assigned').length,
    review: complaints.filter((c) => c.status === 'Under Review').length,
    progress: complaints.filter((c) => c.status === 'In Progress').length,
    resolved: complaints.filter((c) => c.status === 'Resolved').length,
  }), [complaints]);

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
      <section className="dept-hero-banner">
        <div>
          <span className="dept-hero-kicker">Department Workspace</span>
          <h2 className="dept-hero-title">{user.department_name}</h2>
          <p className="dept-hero-sub">
            Review student issues assigned exclusively to your department and keep resolution progress transparent.
          </p>
        </div>
        <DepartmentBadge departmentName={user.department_name} />
      </section>

      <section className="kpi-grid kpi-grid-5">
        <KpiCard icon={ClipboardList} toneClass="kpi-indigo" label="Total Assigned" value={counts.total} />
        <KpiCard icon={Clock} toneClass="kpi-blue" label="Assigned" value={counts.assigned} />
        <KpiCard icon={SearchCheck} toneClass="kpi-amber" label="Under Review" value={counts.review} />
        <KpiCard icon={Wrench} toneClass="kpi-purple" label="In Progress" value={counts.progress} />
        <KpiCard icon={CheckCircle2} toneClass="kpi-emerald" label="Resolved" value={counts.resolved} />
      </section>

      <section className="panel-card">
        <div className="panel-header panel-header-wrap">
          <div>
            <h2 className="panel-title">Department Complaint Queue</h2>
            <p className="panel-subtitle">
              Click any complaint to inspect student details, original text, summary, and update its status.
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

        <ComplaintFilters
          statusFilter={statusFilter}
          onStatusChange={setStatusFilter}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          searchPlaceholder="Search ID, student name, roll no, issue..."
        />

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
                  <th>Problem Description</th>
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
                    <td className="timestamp-cell">{formatDateTime(item.updated_at)}</td>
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
