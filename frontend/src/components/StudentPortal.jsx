import { useEffect, useMemo, useState } from 'react';
import {
  CheckCircle2,
  Clock,
  FilePlus2,
  History,
  RefreshCw,
  Search,
  Send,
  Wrench,
} from 'lucide-react';
import { STATUS_LIST, api } from '../api/client';
import { DepartmentBadge, StatusBadge, formatDateTime } from './Badges';
import ComplaintModal from './ComplaintModal';

export default function StudentPortal() {
  const [complaints, setComplaints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [complaintText, setComplaintText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [latestCreated, setLatestCreated] = useState(null);

  const [statusFilter, setStatusFilter] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedComplaint, setSelectedComplaint] = useState(null);

  async function loadComplaints() {
    setLoading(true);
    setError('');
    try {
      const data = await api.getStudentComplaints();
      setComplaints(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadComplaints();
  }, []);

  async function handleSubmitComplaint(e) {
    e.preventDefault();
    setSubmitError('');
    setSubmitting(true);
    try {
      const created = await api.submitComplaint(complaintText);
      setLatestCreated(created);
      setComplaintText('');
      setComplaints((prev) => [created, ...prev]);
    } catch (err) {
      setSubmitError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  const stats = useMemo(() => {
    const active = complaints.filter((c) => c.status !== 'Resolved').length;
    const resolved = complaints.filter((c) => c.status === 'Resolved').length;
    return {
      total: complaints.length,
      active,
      resolved,
    };
  }, [complaints]);

  const filteredComplaints = useMemo(() => {
    return complaints.filter((c) => {
      if (statusFilter !== 'All' && c.status !== statusFilter) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.trim().toLowerCase();
        return (
          c.complaint_code.toLowerCase().includes(q) ||
          c.clear_description.toLowerCase().includes(q) ||
          c.original_text.toLowerCase().includes(q) ||
          c.department_name.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [complaints, statusFilter, searchQuery]);

  return (
    <div className="portal-content">
      {/* KPI Row */}
      <section className="kpi-grid kpi-grid-3">
        <div className="kpi-card">
          <div className="kpi-icon kpi-indigo">
            <FilePlus2 size={20} />
          </div>
          <div>
            <span className="kpi-label">Total Complaints</span>
            <strong className="kpi-value">{stats.total}</strong>
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-icon kpi-amber">
            <Clock size={20} />
          </div>
          <div>
            <span className="kpi-label">Active &amp; In Progress</span>
            <strong className="kpi-value">{stats.active}</strong>
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-icon kpi-emerald">
            <CheckCircle2 size={20} />
          </div>
          <div>
            <span className="kpi-label">Resolved Issues</span>
            <strong className="kpi-value">{stats.resolved}</strong>
          </div>
        </div>
      </section>

      {/* Submit Complaint Card */}
      <section className="panel-card">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">Submit a Complaint</h2>
            <p className="panel-subtitle">
              Describe your campus issue and it will be assigned to the
              appropriate department.
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmitComplaint} className="complaint-form">
          <textarea
            className="textarea-control"
            rows={4}
            required
            minLength={10}
            maxLength={4000}
            placeholder="Describe your issue..."
            value={complaintText}
            onChange={(e) => setComplaintText(e.target.value)}
          />

          {submitError && <div className="alert-error">{submitError}</div>}

          <div className="form-actions-bar">
            <span className="char-counter">
              {complaintText.length} / 4000 characters
            </span>
            <button
              type="submit"
              className="btn-primary"
              disabled={submitting || complaintText.trim().length < 10}
            >
              <Send size={15} />
              <span>{submitting ? 'Submitting...' : 'Submit Complaint'}</span>
            </button>
          </div>
        </form>

        {/* Submission Confirmation Banner */}
        {latestCreated && (
          <div className="ai-result-banner">
            <div className="ai-banner-top">
              <div className="ai-banner-title">
                <CheckCircle2 size={18} />
                <span>
                  Complaint Registered:{' '}
                  <strong className="mono-id">{latestCreated.complaint_code}</strong>
                </span>
              </div>
              <button
                type="button"
                className="btn-link"
                onClick={() => setSelectedComplaint(latestCreated)}
              >
                View Details
              </button>
            </div>
            <div className="ai-banner-outputs">
              <div>
                <span className="ai-output-label">Assigned Department</span>
                <div>
                  <DepartmentBadge departmentName={latestCreated.department_name} />
                </div>
              </div>
              <div>
                <span className="ai-output-label">Problem Description</span>
                <p className="ai-output-text">
                  {latestCreated.clear_description}
                </p>
              </div>
            </div>
          </div>
        )}
      </section>

      {/* Previously Submitted Complaints */}
      <section className="panel-card">
        <div className="panel-header panel-header-wrap">
          <div>
            <h2 className="panel-title">My Complaints</h2>
            <p className="panel-subtitle">
              Track complaint status and department updates.
            </p>
          </div>
          <button
            type="button"
            className="btn-ghost"
            onClick={loadComplaints}
            disabled={loading}
          >
            <RefreshCw size={15} className={loading ? 'spin' : ''} />
            <span>Refresh</span>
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
              placeholder="Search ID, department, or issue..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
        </div>

        {error && <div className="alert-error">{error}</div>}

        {loading ? (
          <div className="empty-state">Loading your complaints...</div>
        ) : filteredComplaints.length === 0 ? (
          <div className="empty-state">
            <Wrench size={28} />
            <p>
              {complaints.length === 0
                ? 'You have not submitted any complaints yet.'
                : 'No complaints match your current filter.'}
            </p>
          </div>
        ) : (
          <div className="complaint-cards-list">
            {filteredComplaints.map((item) => {
              const staffUpdates = (item.status_history || []).filter(
                (h) => h.updated_by_role !== 'student'
              );
              const latestStaffUpdate =
                staffUpdates[staffUpdates.length - 1] || null;
              return (
                <article key={item.id} className="complaint-card">
                  <div className="complaint-card-top">
                    <div className="complaint-id-group">
                      <span className="complaint-code">{item.complaint_code}</span>
                      <DepartmentBadge departmentName={item.department_name} />
                    </div>
                    <StatusBadge status={item.status} />
                  </div>

                  <p className="complaint-clear-summary">
                    {item.clear_description}
                  </p>

                  {latestStaffUpdate?.note && (
                    <div className="latest-update-strip">
                      <strong>Department update:</strong>{' '}
                      {latestStaffUpdate.note}
                    </div>
                  )}

                  <div className="complaint-card-footer">
                    <span className="timestamp-text">
                      Submitted {formatDateTime(item.created_at)} · Updated{' '}
                      {formatDateTime(item.updated_at)}
                    </span>
                    <button
                      type="button"
                      className="btn-outline-sm"
                      onClick={() => setSelectedComplaint(item)}
                    >
                      <History size={14} />
                      <span>
                        Track Status ({item.status_history?.length || 1})
                      </span>
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>

      <ComplaintModal
        complaint={selectedComplaint}
        mode="student"
        onClose={() => setSelectedComplaint(null)}
      />
    </div>
  );
}
