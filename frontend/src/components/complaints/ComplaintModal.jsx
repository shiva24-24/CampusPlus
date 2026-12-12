import { useEffect, useState } from 'react';
import {
  ArrowRight,
  Calendar,
  CalendarCheck,
  CheckCircle2,
  Clock,
  FileText,
  History,
  Mail,
  Send,
  User,
  UserCheck,
  X,
} from 'lucide-react';
import { STATUS_LIST, formatDateTime } from '../../utils/formatters';
import {
  CategoryBadge,
  DepartmentBadge,
  PriorityBadge,
  StatusBadge,
} from '../common/Badges';

const MENTAL_HEALTH_DEPT = 'Mental Health Support Department';
const DEFAULT_COUNSELLORS = [
  'Dr. Ananya Sharma',
  'Dr. Vikram Nair',
  'Ms. Meera Iyer',
];

export default function ComplaintModal({
  complaint,
  onClose,
  mode = 'student',
  departments = [],
  availableSlots = [],
  onUpdateStatus,
  onReassignDepartment,
  onAssignCounsellor,
  onBookSlot,
  onCompleteSession,
  onRequestFollowUp,
}) {
  const [newStatus, setNewStatus] = useState(complaint?.status || 'Assigned');
  const [statusNote, setStatusNote] = useState('');
  const [targetDeptId, setTargetDeptId] = useState(complaint?.department_id || '');
  const [reassignNote, setReassignNote] = useState('');
  const [counsellorName, setCounsellorName] = useState(
    complaint?.assigned_counsellor || ''
  );
  const [sessionNotes, setSessionNotes] = useState('');
  const [markResolved, setMarkResolved] = useState(true);
  const [followupNote, setFollowupNote] = useState('');
  const [submittingStatus, setSubmittingStatus] = useState(false);
  const [submittingReassign, setSubmittingReassign] = useState(false);
  const [submittingCounsellor, setSubmittingCounsellor] = useState(false);
  const [bookingSlotId, setBookingSlotId] = useState(null);
  const [completingSession, setCompletingSession] = useState(false);
  const [requestingFollowup, setRequestingFollowup] = useState(false);
  const [actionError, setActionError] = useState('');

  useEffect(() => {
    if (complaint) {
      setNewStatus(complaint.status);
      setStatusNote('');
      setTargetDeptId(complaint.department_id);
      setReassignNote('');
      setCounsellorName(complaint.assigned_counsellor || '');
      setSessionNotes('');
      setMarkResolved(true);
      setFollowupNote('');
      setActionError('');
    }
  }, [complaint]);

  if (!complaint) return null;

  const isMentalHealth = complaint.department_name === MENTAL_HEALTH_DEPT;
  const canUpdateStatus = mode === 'department' || mode === 'admin';
  const canReassign = mode === 'admin';
  const wasReassigned =
    complaint.ai_identified_department !== complaint.department_name;
  const linkedSlots = complaint.counselling_slots || [];
  const activeBookedSlot = linkedSlots.find((s) => s.status === 'Booked') || null;
  const completedSlots = linkedSlots.filter((s) => s.status === 'Completed');

  async function handleStatusSubmit(e) {
    e.preventDefault();
    if (!onUpdateStatus) return;
    setActionError('');
    setSubmittingStatus(true);
    try {
      await onUpdateStatus(complaint.complaint_code, {
        status: newStatus,
        note: statusNote.trim() || null,
      });
      setStatusNote('');
    } catch (err) {
      setActionError(err.message);
    } finally {
      setSubmittingStatus(false);
    }
  }

  async function handleReassignSubmit(e) {
    e.preventDefault();
    if (!onReassignDepartment) return;
    setActionError('');
    setSubmittingReassign(true);
    try {
      await onReassignDepartment(complaint.complaint_code, {
        department_id: Number(targetDeptId),
        note: reassignNote.trim() || null,
      });
      setReassignNote('');
    } catch (err) {
      setActionError(err.message);
    } finally {
      setSubmittingReassign(false);
    }
  }

  async function handleAssignCounsellorSubmit(e) {
    e.preventDefault();
    if (!onAssignCounsellor || !counsellorName.trim()) return;
    setActionError('');
    setSubmittingCounsellor(true);
    try {
      await onAssignCounsellor(complaint.complaint_code, {
        counsellor_name: counsellorName.trim(),
      });
    } catch (err) {
      setActionError(err.message);
    } finally {
      setSubmittingCounsellor(false);
    }
  }

  async function handleBookSlotClick(slotId) {
    if (!onBookSlot) return;
    setActionError('');
    setBookingSlotId(slotId);
    try {
      await onBookSlot(complaint.complaint_code, slotId);
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBookingSlotId(null);
    }
  }

  async function handleCompleteSessionSubmit(e) {
    e.preventDefault();
    if (!onCompleteSession || !activeBookedSlot) return;
    setActionError('');
    setCompletingSession(true);
    try {
      await onCompleteSession(activeBookedSlot.id, {
        session_notes: sessionNotes.trim(),
        mark_resolved: markResolved,
      });
      setSessionNotes('');
    } catch (err) {
      setActionError(err.message);
    } finally {
      setCompletingSession(false);
    }
  }

  async function handleFollowUpSubmit(e) {
    e.preventDefault();
    if (!onRequestFollowUp) return;
    setActionError('');
    setRequestingFollowup(true);
    try {
      await onRequestFollowUp(
        complaint.complaint_code,
        followupNote.trim() || null
      );
      setFollowupNote('');
    } catch (err) {
      setActionError(err.message);
    } finally {
      setRequestingFollowup(false);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal-drawer"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-label={`Complaint ${complaint.complaint_code}`}
      >
        <div className="modal-header">
          <div>
            <div className="modal-kicker">Complaint Record</div>
            <div className="modal-title-row">
              <span className="complaint-code-lg">{complaint.complaint_code}</span>
              <StatusBadge status={complaint.status} />
            </div>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={onClose}
            aria-label="Close detail view"
          >
            <X size={20} />
          </button>
        </div>

        <div className="modal-body">
          <div className="detail-grid">
            <div className="detail-box">
              <span className="detail-label">Assigned Department</span>
              <div className="detail-val" style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                <DepartmentBadge departmentName={complaint.department_name} />
                <CategoryBadge category={complaint.problem_category} />
                <PriorityBadge priority={complaint.priority} />
              </div>
              {wasReassigned && (
                <p className="detail-subhint">
                  Initially assigned to{' '}
                  <strong>{complaint.ai_identified_department}</strong>
                </p>
              )}
              {isMentalHealth && complaint.assigned_counsellor && (
                <p className="detail-subhint">
                  Assigned Counsellor:{' '}
                  <strong>{complaint.assigned_counsellor}</strong>
                </p>
              )}
            </div>

            <div className="detail-box">
              <span className="detail-label">Submitted Timestamp</span>
              <div className="detail-val text-muted-row">
                <Calendar size={14} />
                <span>{formatDateTime(complaint.created_at)}</span>
              </div>
              <p className="detail-subhint">
                Last updated: {formatDateTime(complaint.updated_at)}
              </p>
              {complaint.followup_requested && (
                <div style={{ marginTop: 6 }}>
                  <span className="followup-banner">Follow-up Session Requested</span>
                </div>
              )}
            </div>
          </div>

          <div className="detail-card">
            <div className="detail-card-head">
              <User size={15} />
              <span>Student Information</span>
            </div>
            <div className="student-meta-row">
              <div>
                <strong>{complaint.student.full_name}</strong>
                {complaint.student.student_roll_no && (
                  <span className="roll-chip">
                    {complaint.student.student_roll_no}
                  </span>
                )}
              </div>
              <div className="text-muted-row">
                <Mail size={14} />
                <span>{complaint.student.email}</span>
              </div>
            </div>
          </div>

          <div className="detail-card ai-highlight-card">
            <div className="detail-card-head">
              <FileText size={16} />
              <span>Problem Description</span>
            </div>
            <p className="clear-desc-text">{complaint.clear_description}</p>
          </div>

          <div className="detail-card">
            <div className="detail-card-head">
              <FileText size={15} />
              <span>Original Request</span>
            </div>
            <p className="original-desc-text">{complaint.original_text}</p>
          </div>

          {isMentalHealth && (
            <div className="detail-card">
              <div className="detail-card-head">
                <CalendarCheck size={16} />
                <span>Counselling Appointments &amp; Progress</span>
              </div>

              {linkedSlots.length > 0 ? (
                linkedSlots.map((slot) => (
                  <div key={slot.id} className="slot-booked-card">
                    <div className="slot-card-top">
                      <span className="slot-counsellor">{slot.counsellor_name}</span>
                      <span className="slot-mode-pill">
                        {slot.status} · {slot.session_mode}
                      </span>
                    </div>
                    <div className="slot-datetime">
                      <Clock size={14} />
                      <span>
                        {slot.slot_date} · {slot.start_time} – {slot.end_time}
                      </span>
                    </div>
                    {slot.session_notes && (
                      <div className="slot-session-notes">
                        <strong>Counsellor Notes:</strong> {slot.session_notes}
                      </div>
                    )}
                  </div>
                ))
              ) : (
                <p className="detail-subhint">
                  No counselling appointment has been booked for this request yet.
                </p>
              )}

              {mode === 'student' && !activeBookedSlot && (
                <div style={{ marginTop: 14 }}>
                  <div className="detail-label" style={{ marginBottom: 6 }}>
                    Select an Available Appointment Slot
                  </div>
                  {availableSlots.length === 0 ? (
                    <p className="detail-subhint">
                      No open slots available right now. Please check back shortly or request a follow-up.
                    </p>
                  ) : (
                    <div className="slot-grid">
                      {availableSlots.map((slot) => (
                        <div key={slot.id} className="slot-card">
                          <div className="slot-card-top">
                            <span className="slot-counsellor">{slot.counsellor_name}</span>
                            <span className="slot-mode-pill">{slot.session_mode}</span>
                          </div>
                          <div className="slot-datetime">
                            <Clock size={13} />
                            <span>
                              {slot.slot_date} · {slot.start_time} – {slot.end_time}
                            </span>
                          </div>
                          <button
                            type="button"
                            className="btn-teal"
                            disabled={bookingSlotId === slot.id}
                            onClick={() => handleBookSlotClick(slot.id)}
                          >
                            <CalendarCheck size={14} />
                            <span>
                              {bookingSlotId === slot.id ? 'Booking...' : 'Book Slot'}
                            </span>
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {mode === 'student' && completedSlots.length > 0 && !activeBookedSlot && (
                <form
                  onSubmit={handleFollowUpSubmit}
                  className="action-panel"
                  style={{ marginTop: 14 }}
                >
                  <h4 className="action-panel-title">Need Additional Support?</h4>
                  <div className="field-group">
                    <label htmlFor="followup-note">Follow-up Request Note (optional)</label>
                    <input
                      id="followup-note"
                      type="text"
                      className="input-control"
                      placeholder="e.g., Would like another session before final exams..."
                      value={followupNote}
                      onChange={(e) => setFollowupNote(e.target.value)}
                    />
                  </div>
                  <div className="action-panel-footer" style={{ marginTop: 10 }}>
                    <button
                      type="submit"
                      className="btn-secondary"
                      disabled={requestingFollowup}
                    >
                      <Calendar size={14} />
                      <span>
                        {requestingFollowup
                          ? 'Sending Request...'
                          : 'Request Follow-Up Appointment'}
                      </span>
                    </button>
                  </div>
                </form>
              )}
            </div>
          )}

          {actionError && <div className="alert-error">{actionError}</div>}

          {mode === 'department' && isMentalHealth && onAssignCounsellor && (
            <form className="action-panel" onSubmit={handleAssignCounsellorSubmit}>
              <h4 className="action-panel-title">Assign Counsellor</h4>
              <div className="action-form-grid">
                <div className="field-group">
                  <label htmlFor="counsellor-name-input">Counsellor Name</label>
                  <input
                    id="counsellor-name-input"
                    list="counsellor-options"
                    type="text"
                    required
                    className="input-control"
                    placeholder="e.g., Dr. Ananya Sharma"
                    value={counsellorName}
                    onChange={(e) => setCounsellorName(e.target.value)}
                  />
                  <datalist id="counsellor-options">
                    {DEFAULT_COUNSELLORS.map((name) => (
                      <option key={name} value={name} />
                    ))}
                  </datalist>
                </div>
                <div className="action-panel-footer" style={{ alignItems: 'flex-end' }}>
                  <button
                    type="submit"
                    className="btn-teal"
                    disabled={submittingCounsellor || !counsellorName.trim()}
                  >
                    <UserCheck size={15} />
                    <span>
                      {submittingCounsellor ? 'Assigning...' : 'Assign Counsellor'}
                    </span>
                  </button>
                </div>
              </div>
            </form>
          )}

          {mode === 'department' &&
            isMentalHealth &&
            activeBookedSlot &&
            onCompleteSession && (
              <form className="action-panel" onSubmit={handleCompleteSessionSubmit}>
                <h4 className="action-panel-title">
                  Record Session Completion ({activeBookedSlot.slot_date},{' '}
                  {activeBookedSlot.start_time})
                </h4>
                <div className="field-group">
                  <label htmlFor="session-progress-notes">
                    Progress &amp; Follow-up Notes (visible to student)
                  </label>
                  <textarea
                    id="session-progress-notes"
                    rows={3}
                    required
                    minLength={5}
                    className="textarea-control"
                    placeholder="Record session completion summary and coping/follow-up recommendations..."
                    value={sessionNotes}
                    onChange={(e) => setSessionNotes(e.target.value)}
                  />
                </div>
                <div
                  className="action-panel-footer"
                  style={{ justifyContent: 'space-between', marginTop: 10 }}
                >
                  <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.85rem' }}>
                    <input
                      type="checkbox"
                      checked={markResolved}
                      onChange={(e) => setMarkResolved(e.target.checked)}
                    />
                    <span>Mark support request Resolved</span>
                  </label>
                  <button
                    type="submit"
                    className="btn-teal"
                    disabled={completingSession || sessionNotes.trim().length < 5}
                  >
                    <CheckCircle2 size={15} />
                    <span>
                      {completingSession ? 'Saving Notes...' : 'Complete Session'}
                    </span>
                  </button>
                </div>
              </form>
            )}

          {canUpdateStatus && (
            <form className="action-panel" onSubmit={handleStatusSubmit}>
              <h4 className="action-panel-title">Update Complaint Progress</h4>
              <div className="action-form-grid">
                <div className="field-group">
                  <label htmlFor="modal-status-select">Status</label>
                  <select
                    id="modal-status-select"
                    value={newStatus}
                    onChange={(e) => setNewStatus(e.target.value)}
                    className="input-control"
                  >
                    {STATUS_LIST.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field-group">
                  <label htmlFor="modal-status-note">
                    Progress Note (visible to student)
                  </label>
                  <input
                    id="modal-status-note"
                    type="text"
                    className="input-control"
                    placeholder="e.g., Technician inspected router on 2nd floor..."
                    value={statusNote}
                    onChange={(e) => setStatusNote(e.target.value)}
                  />
                </div>
              </div>
              <div className="action-panel-footer">
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={submittingStatus}
                >
                  <Send size={15} />
                  <span>
                    {submittingStatus ? 'Saving Update...' : 'Save Status Update'}
                  </span>
                </button>
              </div>
            </form>
          )}

          {canReassign && (
            <form
              className="action-panel action-panel-reassign"
              onSubmit={handleReassignSubmit}
            >
              <h4 className="action-panel-title">
                Reassign to Another Department
              </h4>
              <div className="action-form-grid">
                <div className="field-group">
                  <label htmlFor="modal-dept-select">Target Department</label>
                  <select
                    id="modal-dept-select"
                    value={targetDeptId}
                    onChange={(e) => setTargetDeptId(e.target.value)}
                    className="input-control"
                  >
                    {departments.map((dept) => (
                      <option key={dept.id} value={dept.id}>
                        {dept.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field-group">
                  <label htmlFor="modal-reassign-note">
                    Reassignment Reason (optional)
                  </label>
                  <input
                    id="modal-reassign-note"
                    type="text"
                    className="input-control"
                    placeholder="e.g., Issue involves hostel billing rather than IT..."
                    value={reassignNote}
                    onChange={(e) => setReassignNote(e.target.value)}
                  />
                </div>
              </div>
              <div className="action-panel-footer">
                <button
                  type="submit"
                  className="btn-secondary"
                  disabled={
                    submittingReassign ||
                    Number(targetDeptId) === complaint.department_id
                  }
                >
                  <ArrowRight size={15} />
                  <span>
                    {submittingReassign
                      ? 'Reassigning...'
                      : 'Reassign Department'}
                  </span>
                </button>
              </div>
            </form>
          )}

          <div className="timeline-section">
            <div className="detail-card-head">
              <History size={16} />
              <span>Status &amp; Routing History</span>
            </div>
            <div className="timeline-list">
              {(complaint.status_history || []).map((item) => (
                <div key={item.id} className="timeline-item">
                  <div className="timeline-dot" />
                  <div className="timeline-content">
                    <div className="timeline-top">
                      <div className="timeline-badges">
                        {item.old_status && item.old_status !== item.new_status ? (
                          <span className="timeline-transition">
                            <span>{item.old_status}</span>
                            <ArrowRight size={12} />
                            <strong>{item.new_status}</strong>
                          </span>
                        ) : (
                          <strong>{item.new_status}</strong>
                        )}
                        {item.old_department_name && item.new_department_name && (
                          <span className="timeline-reassigned-tag">
                            {item.old_department_name} &rarr; {item.new_department_name}
                          </span>
                        )}
                      </div>
                      <span className="timeline-date">
                        {formatDateTime(item.created_at)}
                      </span>
                    </div>
                    {item.note && <p className="timeline-note">{item.note}</p>}
                    <div className="timeline-actor">
                      Updated by {item.updated_by_name} ({item.updated_by_role})
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
