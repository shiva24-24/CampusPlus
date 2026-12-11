import { useEffect, useState } from 'react';
import {
  ArrowRight,
  Calendar,
  FileText,
  History,
  Mail,
  Send,
  User,
  X,
} from 'lucide-react';
import { STATUS_LIST } from '../api/client';
import { DepartmentBadge, StatusBadge, formatDateTime } from './Badges';

export default function ComplaintModal({
  complaint,
  onClose,
  mode = 'student', // 'student' | 'department' | 'admin'
  departments = [],
  onUpdateStatus,
  onReassignDepartment,
}) {
  const [newStatus, setNewStatus] = useState(complaint?.status || 'Assigned');
  const [statusNote, setStatusNote] = useState('');
  const [targetDeptId, setTargetDeptId] = useState(complaint?.department_id || '');
  const [reassignNote, setReassignNote] = useState('');
  const [submittingStatus, setSubmittingStatus] = useState(false);
  const [submittingReassign, setSubmittingReassign] = useState(false);
  const [actionError, setActionError] = useState('');

  useEffect(() => {
    if (complaint) {
      setNewStatus(complaint.status);
      setStatusNote('');
      setTargetDeptId(complaint.department_id);
      setReassignNote('');
      setActionError('');
    }
  }, [complaint]);

  if (!complaint) return null;

  const canUpdateStatus = mode === 'department' || mode === 'admin';
  const canReassign = mode === 'admin';
  const wasReassigned =
    complaint.ai_identified_department !== complaint.department_name;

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
          {/* Department & AI Info */}
          <div className="detail-grid">
            <div className="detail-box">
              <span className="detail-label">Assigned Department</span>
              <div className="detail-val">
                <DepartmentBadge departmentName={complaint.department_name} />
              </div>
              {wasReassigned && (
                <p className="detail-subhint">
                  Originally classified by AI as{' '}
                  <strong>{complaint.ai_identified_department}</strong>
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
            </div>
          </div>

          {/* Student Info (shown to Dept & Admin, or compact on Student) */}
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

          {/* Clear Problem Description */}
          <div className="detail-card ai-highlight-card">
            <div className="detail-card-head">
              <FileText size={16} />
              <span>Problem Description</span>
            </div>
            <p className="clear-desc-text">{complaint.clear_description}</p>
          </div>

          {/* Original Student Complaint */}
          <div className="detail-card">
            <div className="detail-card-head">
              <FileText size={15} />
              <span>Original Complaint</span>
            </div>
            <p className="original-desc-text">{complaint.original_text}</p>
          </div>

          {actionError && <div className="alert-error">{actionError}</div>}

          {/* Department / Admin Status Update Action */}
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

          {/* Admin Department Reassignment Action */}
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

          {/* Status History Timeline */}
          <div className="timeline-section">
            <div className="detail-card-head">
              <History size={16} />
              <span>Status & Routing History</span>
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
                            {item.old_department_name} → {item.new_department_name}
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
