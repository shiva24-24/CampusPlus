import { useEffect, useMemo, useState } from 'react';
import {
  CalendarCheck,
  CheckCircle2,
  Clock,
  FilePlus2,
  HeartHandshake,
  History,
  RefreshCw,
  Send,
  Sparkles,
  Wrench,
} from 'lucide-react';
import { api } from '../api/client';
import { formatDateTime } from '../utils/formatters';
import {
  CategoryBadge,
  DepartmentBadge,
  PriorityBadge,
  StatusBadge,
} from '../components/common/Badges';
import ComplaintFilters from '../components/common/ComplaintFilters';
import KpiCard from '../components/common/KpiCard';
import ComplaintModal from '../components/complaints/ComplaintModal';

const MENTAL_HEALTH_DEPT = 'Mental Health Support Department';

export default function StudentPortal() {
  const [complaints, setComplaints] = useState([]);
  const [availableSlots, setAvailableSlots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [preferredDepartment, setPreferredDepartment] = useState('');
  const [complaintText, setComplaintText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const [latestCreated, setLatestCreated] = useState(null);

  const [statusFilter, setStatusFilter] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedComplaint, setSelectedComplaint] = useState(null);

  async function loadData() {
    setLoading(true);
    setError('');
    try {
      const [compData, slotData] = await Promise.all([
        api.getStudentComplaints(),
        api.getAvailableCounsellingSlots(),
      ]);
      setComplaints(compData);
      setAvailableSlots(slotData);
      setSelectedComplaint((prev) =>
        prev
          ? compData.find((c) => c.complaint_code === prev.complaint_code) || null
          : null
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  async function handleSubmitComplaint(e) {
    e.preventDefault();
    setSubmitError('');
    setSubmitting(true);
    try {
      const created = await api.submitComplaint(
        complaintText,
        preferredDepartment || null
      );
      setLatestCreated(created);
      setComplaintText('');
      setComplaints((prev) => [created, ...prev]);
    } catch (err) {
      setSubmitError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleBookSlot(complaintCode, slotId) {
    const updated = await api.bookCounsellingSlot(complaintCode, slotId);
    setComplaints((prev) =>
      prev.map((c) => (c.complaint_code === complaintCode ? updated : c))
    );
    setSelectedComplaint(updated);
    if (latestCreated?.complaint_code === complaintCode) {
      setLatestCreated(updated);
    }
    try {
      setAvailableSlots(await api.getAvailableCounsellingSlots());
    } catch {
      setAvailableSlots((prev) => prev.filter((s) => s.id !== slotId));
    }
  }

  async function handleRequestFollowUp(complaintCode, note) {
    const updated = await api.requestFollowUp(complaintCode, note);
    setComplaints((prev) =>
      prev.map((c) => (c.complaint_code === complaintCode ? updated : c))
    );
    setSelectedComplaint(updated);
  }

  const stats = useMemo(() => {
    const active = complaints.filter((c) => c.status !== 'Resolved').length;
    const resolved = complaints.filter((c) => c.status === 'Resolved').length;
    return { total: complaints.length, active, resolved };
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
      <section className="kpi-grid kpi-grid-3">
        <KpiCard icon={FilePlus2} toneClass="kpi-indigo" label="Total Complaints" value={stats.total} />
        <KpiCard icon={Clock} toneClass="kpi-amber" label="Active & In Progress" value={stats.active} />
        <KpiCard icon={CheckCircle2} toneClass="kpi-emerald" label="Resolved Issues" value={stats.resolved} />
      </section>

      <section className="panel-card">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">Submit a Request or Concern</h2>
            <p className="panel-subtitle">
              Choose General Support for automatic routing or select Mental Health Support to speak with a campus counsellor.
            </p>
          </div>
        </div>

        <div className="support-mode-row" role="group" aria-label="Support Category">
          <button
            type="button"
            className={`support-mode-btn ${preferredDepartment === '' ? 'is-active' : ''}`}
            onClick={() => setPreferredDepartment('')}
          >
            <Sparkles size={15} />
            <span>General Campus Support</span>
          </button>
          <button
            type="button"
            className={`support-mode-btn is-mental ${
              preferredDepartment === MENTAL_HEALTH_DEPT ? 'is-active' : ''
            }`}
            onClick={() => setPreferredDepartment(MENTAL_HEALTH_DEPT)}
          >
            <HeartHandshake size={15} />
            <span>Mental Health Support</span>
          </button>
        </div>

        <form onSubmit={handleSubmitComplaint} className="complaint-form">
          <textarea
            className="textarea-control"
            rows={4}
            required
            minLength={10}
            maxLength={4000}
            placeholder={
              preferredDepartment === MENTAL_HEALTH_DEPT
                ? 'Share what you are experiencing (stress, academic pressure, anxiety, sleep difficulties, or request to speak with a counsellor)...'
                : 'Describe your campus issue or concern...'
            }
            value={complaintText}
            onChange={(e) => setComplaintText(e.target.value)}
          />

          {submitError && <div className="alert-error">{submitError}</div>}

          <div className="form-actions-bar">
            <span className="char-counter">{complaintText.length} / 4000 characters</span>
            <button
              type="submit"
              className={
                preferredDepartment === MENTAL_HEALTH_DEPT ? 'btn-teal' : 'btn-primary'
              }
              disabled={submitting || complaintText.trim().length < 10}
            >
              <Send size={15} />
              <span>
                {submitting
                  ? 'Submitting...'
                  : preferredDepartment === MENTAL_HEALTH_DEPT
                  ? 'Submit Support Request'
                  : 'Submit Request'}
              </span>
            </button>
          </div>
        </form>

        {latestCreated && (
          <div className="ai-result-banner">
            <div className="ai-banner-top">
              <div className="ai-banner-title">
                <CheckCircle2 size={18} />
                <span>
                  Request Registered:{' '}
                  <strong className="mono-id">{latestCreated.complaint_code}</strong>
                </span>
              </div>
              <button
                type="button"
                className="btn-link"
                onClick={() => setSelectedComplaint(latestCreated)}
              >
                {latestCreated.department_name === MENTAL_HEALTH_DEPT
                  ? 'Schedule Counselling Slot'
                  : 'View Details'}
              </button>
            </div>
            <div className="ai-banner-outputs">
              <div>
                <span className="ai-output-label">Assigned Department</span>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '4px' }}>
                  <DepartmentBadge departmentName={latestCreated.department_name} />
                  <CategoryBadge category={latestCreated.problem_category} />
                  <PriorityBadge priority={latestCreated.priority} />
                </div>
              </div>
              <div>
                <span className="ai-output-label">Problem Summary</span>
                <p className="ai-output-text">{latestCreated.clear_description}</p>
              </div>
            </div>
          </div>
        )}
      </section>

      <section className="panel-card">
        <div className="panel-header panel-header-wrap">
          <div>
            <h2 className="panel-title">My Requests &amp; Support History</h2>
            <p className="panel-subtitle">
              Track department updates, counselling appointments, and follow-up sessions.
            </p>
          </div>
          <button
            type="button"
            className="btn-ghost"
            onClick={loadData}
            disabled={loading}
          >
            <RefreshCw size={15} className={loading ? 'spin' : ''} />
            <span>Refresh</span>
          </button>
        </div>

        <ComplaintFilters
          statusFilter={statusFilter}
          onStatusChange={setStatusFilter}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
        />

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
              const latestStaffUpdate = staffUpdates[staffUpdates.length - 1] || null;
              const activeSlot = (item.counselling_slots || []).find(
                (s) => s.status === 'Booked' || s.status === 'Completed'
              );
              const isMentalHealth = item.department_name === MENTAL_HEALTH_DEPT;
              return (
                <article key={item.id} className="complaint-card">
                  <div className="complaint-card-top">
                    <div className="complaint-id-group">
                      <span className="complaint-code">{item.complaint_code}</span>
                      <DepartmentBadge departmentName={item.department_name} />
                      <CategoryBadge category={item.problem_category} />
                      <PriorityBadge priority={item.priority} />
                    </div>
                    <StatusBadge status={item.status} />
                  </div>

                  <p className="complaint-clear-summary">{item.clear_description}</p>

                  {activeSlot && (
                    <div className="latest-update-strip">
                      <CalendarCheck size={14} style={{ verticalAlign: 'text-bottom', marginRight: 5 }} />
                      <strong>Counselling Appointment ({activeSlot.status}):</strong>{' '}
                      {activeSlot.counsellor_name} · {activeSlot.slot_date} ({activeSlot.start_time} -{' '}
                      {activeSlot.end_time}, {activeSlot.session_mode})
                    </div>
                  )}

                  {latestStaffUpdate?.note && (
                    <div className="latest-update-strip">
                      <strong>Department update:</strong> {latestStaffUpdate.note}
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
                        {isMentalHealth && !activeSlot
                          ? 'Schedule / Track'
                          : `Track Status (${item.status_history?.length || 1})`}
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
        availableSlots={availableSlots}
        onBookSlot={handleBookSlot}
        onRequestFollowUp={handleRequestFollowUp}
        onClose={() => setSelectedComplaint(null)}
      />
    </div>
  );
}
