import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  CalendarPlus,
  CheckCircle2,
  ClipboardList,
  Clock,
  Inbox,
  RefreshCw,
  SearchCheck,
  SlidersHorizontal,
  Trash2,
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

export default function DepartmentPortal({ user }) {
  const isMentalHealthDept = user?.department_name === MENTAL_HEALTH_DEPT;

  const [complaints, setComplaints] = useState([]);
  const [slots, setSlots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedComplaint, setSelectedComplaint] = useState(null);

  const [slotForm, setSlotForm] = useState({
    counsellor_name: 'Dr. Ananya Sharma',
    slot_date: new Date(Date.now() + 86400000).toISOString().slice(0, 10),
    start_time: '10:00 AM',
    end_time: '10:45 AM',
    session_mode: 'In-Person',
  });
  const [slotSaving, setSlotSaving] = useState(false);
  const [slotError, setSlotError] = useState('');

  const loadComplaints = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getDepartmentComplaints();
      setComplaints(data);
      if (isMentalHealthDept) {
        const slotData = await api.getDepartmentCounsellingSlots();
        setSlots(slotData);
      }
      setSelectedComplaint((prev) =>
        prev ? data.find((c) => c.complaint_code === prev.complaint_code) || null : null
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [isMentalHealthDept]);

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

  async function handleAssignCounsellor(complaintCode, payload) {
    const updated = await api.assignCounsellor(complaintCode, payload);
    setComplaints((prev) =>
      prev.map((c) => (c.complaint_code === complaintCode ? updated : c))
    );
    setSelectedComplaint(updated);
  }

  async function handleCompleteSession(slotId, payload) {
    await api.completeCounsellingSession(slotId, payload);
    await loadComplaints();
  }

  async function handleCreateSlot(e) {
    e.preventDefault();
    setSlotError('');
    setSlotSaving(true);
    try {
      const created = await api.createCounsellingSlot(slotForm);
      setSlots((prev) => [...prev, created]);
    } catch (err) {
      setSlotError(err.message);
    } finally {
      setSlotSaving(false);
    }
  }

  async function handleDeleteSlot(slotId) {
    setSlotError('');
    try {
      await api.deleteCounsellingSlot(slotId);
      setSlots((prev) => prev.filter((s) => s.id !== slotId));
    } catch (err) {
      setSlotError(err.message);
    }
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
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginBottom: 4 }}>
                          <CategoryBadge category={item.problem_category} />
                          <PriorityBadge priority={item.priority} />
                          {item.assigned_counsellor && (
                            <span className="slot-mode-pill">{item.assigned_counsellor}</span>
                          )}
                          {item.followup_requested && (
                            <span className="followup-banner">Follow-up Requested</span>
                          )}
                        </div>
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

      {isMentalHealthDept && (
        <section className="panel-card">
          <div className="panel-header panel-header-wrap">
            <div>
              <h2 className="panel-title">Counselling Appointment Slots</h2>
              <p className="panel-subtitle">
                Publish available counselling timeslots for students and manage booked sessions.
              </p>
            </div>
          </div>

          <form onSubmit={handleCreateSlot} className="action-panel" style={{ marginBottom: 18 }}>
            <h4 className="action-panel-title">Add Available Counselling Slot</h4>
            <div className="slot-form-grid">
              <div className="field-group">
                <label htmlFor="slot-counsellor">Counsellor</label>
                <input
                  id="slot-counsellor"
                  type="text"
                  required
                  className="input-control"
                  value={slotForm.counsellor_name}
                  onChange={(e) =>
                    setSlotForm((prev) => ({ ...prev, counsellor_name: e.target.value }))
                  }
                />
              </div>
              <div className="field-group">
                <label htmlFor="slot-date">Date</label>
                <input
                  id="slot-date"
                  type="date"
                  required
                  className="input-control"
                  value={slotForm.slot_date}
                  onChange={(e) =>
                    setSlotForm((prev) => ({ ...prev, slot_date: e.target.value }))
                  }
                />
              </div>
              <div className="field-group">
                <label htmlFor="slot-start">Start Time</label>
                <input
                  id="slot-start"
                  type="text"
                  required
                  placeholder="10:00 AM"
                  className="input-control"
                  value={slotForm.start_time}
                  onChange={(e) =>
                    setSlotForm((prev) => ({ ...prev, start_time: e.target.value }))
                  }
                />
              </div>
              <div className="field-group">
                <label htmlFor="slot-end">End Time</label>
                <input
                  id="slot-end"
                  type="text"
                  required
                  placeholder="10:45 AM"
                  className="input-control"
                  value={slotForm.end_time}
                  onChange={(e) =>
                    setSlotForm((prev) => ({ ...prev, end_time: e.target.value }))
                  }
                />
              </div>
              <div className="field-group">
                <label htmlFor="slot-mode">Mode</label>
                <select
                  id="slot-mode"
                  className="input-control"
                  value={slotForm.session_mode}
                  onChange={(e) =>
                    setSlotForm((prev) => ({ ...prev, session_mode: e.target.value }))
                  }
                >
                  <option value="In-Person">In-Person</option>
                  <option value="Online Video">Online Video</option>
                </select>
              </div>
            </div>
            {slotError && <div className="alert-error">{slotError}</div>}
            <div className="action-panel-footer">
              <button type="submit" className="btn-teal" disabled={slotSaving}>
                <CalendarPlus size={15} />
                <span>{slotSaving ? 'Adding Slot...' : 'Publish Slot'}</span>
              </button>
            </div>
          </form>

          {slots.length === 0 ? (
            <div className="empty-state">No counselling slots configured yet.</div>
          ) : (
            <div className="slot-grid">
              {slots.map((slot) => (
                <div key={slot.id} className="slot-card">
                  <div className="slot-card-top">
                    <span className="slot-counsellor">{slot.counsellor_name}</span>
                    <span className="slot-mode-pill">{slot.status}</span>
                  </div>
                  <div className="slot-datetime">
                    <Clock size={13} />
                    <span>
                      {slot.slot_date} · {slot.start_time} – {slot.end_time} ({slot.session_mode})
                    </span>
                  </div>
                  {slot.complaint_code && (
                    <div className="detail-subhint">
                      Case: <strong className="mono-id">{slot.complaint_code}</strong>{' '}
                      {slot.student_name ? `(${slot.student_name})` : ''}
                    </div>
                  )}
                  {slot.session_notes && (
                    <div className="slot-session-notes">
                      <strong>Notes:</strong> {slot.session_notes}
                    </div>
                  )}
                  {slot.status === 'Available' && (
                    <button
                      type="button"
                      className="btn-danger-sm"
                      onClick={() => handleDeleteSlot(slot.id)}
                    >
                      <Trash2 size={13} />
                      <span>Remove Slot</span>
                    </button>
                  )}
                  {slot.status === 'Booked' && slot.complaint_code && (
                    <button
                      type="button"
                      className="btn-outline-sm"
                      onClick={() => {
                        const match = complaints.find(
                          (c) => c.complaint_code === slot.complaint_code
                        );
                        if (match) setSelectedComplaint(match);
                      }}
                    >
                      <SlidersHorizontal size={13} />
                      <span>Open Case to Complete</span>
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      <ComplaintModal
        complaint={selectedComplaint}
        mode="department"
        onClose={() => setSelectedComplaint(null)}
        onUpdateStatus={handleUpdateStatus}
        onAssignCounsellor={handleAssignCounsellor}
        onCompleteSession={handleCompleteSession}
      />
    </div>
  );
}
