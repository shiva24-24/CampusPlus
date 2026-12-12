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
  Users,
  Wrench,
} from 'lucide-react';
import { api } from '../api/client';
import { STATUS_LIST, formatDateTime } from '../utils/formatters';
import {
  CategoryBadge,
  DepartmentBadge,
  PriorityBadge,
  StatusBadge,
} from '../components/common/Badges';
import KpiCard from '../components/common/KpiCard';
import ComplaintModal from '../components/complaints/ComplaintModal';

export default function AdminPortal() {
  const [stats, setStats] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [complaints, setComplaints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [deptFilter, setDeptFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedComplaint, setSelectedComplaint] = useState(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [statsRes, deptRes, compRes] = await Promise.all([
        api.getAdminStats(),
        api.getDepartments(),
        api.getAdminComplaints(),
      ]);
      setStats(statsRes);
      setDepartments(deptRes);
      setComplaints(compRes);
      setSelectedComplaint((prev) =>
        prev
          ? compRes.find((c) => c.complaint_code === prev.complaint_code) || null
          : null
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const filteredComplaints = useMemo(() => {
    return complaints.filter((c) => {
      if (deptFilter && String(c.department_id) !== String(deptFilter)) return false;
      if (statusFilter && c.status !== statusFilter) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.trim().toLowerCase();
        return (
          c.complaint_code.toLowerCase().includes(q) ||
          c.clear_description.toLowerCase().includes(q) ||
          c.original_text.toLowerCase().includes(q) ||
          c.department_name.toLowerCase().includes(q) ||
          c.student.full_name.toLowerCase().includes(q) ||
          c.student.email.toLowerCase().includes(q) ||
          (c.student.student_roll_no || '').toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [complaints, deptFilter, statusFilter, searchQuery]);

  async function refreshAfterMutation(updated) {
    setComplaints((prev) =>
      prev.map((c) => (c.complaint_code === updated.complaint_code ? updated : c))
    );
    setSelectedComplaint(updated);
    try {
      setStats(await api.getAdminStats());
    } catch {
      // Keep UI responsive if background stats refresh fails
    }
  }

  async function handleUpdateStatus(complaintCode, payload) {
    await refreshAfterMutation(await api.adminUpdateStatus(complaintCode, payload));
  }

  async function handleReassign(complaintCode, payload) {
    await refreshAfterMutation(await api.reassignComplaint(complaintCode, payload));
  }

  return (
    <div className="portal-content">
      <section className="kpi-grid kpi-grid-6">
        <KpiCard icon={ClipboardList} toneClass="kpi-indigo" label="All Complaints" value={stats?.total_complaints ?? 0} />
        <KpiCard icon={Clock} toneClass="kpi-blue" label="Assigned" value={stats?.assigned ?? 0} />
        <KpiCard icon={SearchCheck} toneClass="kpi-amber" label="Under Review" value={stats?.under_review ?? 0} />
        <KpiCard icon={Wrench} toneClass="kpi-purple" label="In Progress" value={stats?.in_progress ?? 0} />
        <KpiCard icon={CheckCircle2} toneClass="kpi-emerald" label="Resolved" value={stats?.resolved ?? 0} />
        <KpiCard icon={Users} toneClass="kpi-slate" label="Students" value={stats?.total_students ?? 0} />
      </section>

      <section className="panel-card">
        <div className="panel-header panel-header-wrap">
          <div>
            <h2 className="panel-title">Department-Wise Complaint Statistics</h2>
            <p className="panel-subtitle">
              Click any department card to filter the centralized complaint table below.
            </p>
          </div>
          <button
            type="button"
            className="btn-ghost"
            onClick={loadAll}
            disabled={loading}
          >
            <RefreshCw size={15} className={loading ? 'spin' : ''} />
            <span>Refresh Data</span>
          </button>
        </div>

        <div className="dept-stats-grid">
          {(stats?.departments || []).map((dept) => {
            const isSelected = String(deptFilter) === String(dept.department_id);
            const resolutionPct = dept.total
              ? Math.round((dept.resolved / dept.total) * 100)
              : 0;
            return (
              <button
                key={dept.department_id}
                type="button"
                className={`dept-stat-card ${isSelected ? 'is-selected' : ''}`}
                onClick={() =>
                  setDeptFilter((prev) =>
                    String(prev) === String(dept.department_id)
                      ? ''
                      : String(dept.department_id)
                  )
                }
              >
                <div className="dept-stat-top">
                  <DepartmentBadge departmentName={dept.department_name} />
                  <span className="dept-stat-total">{dept.total} total</span>
                </div>

                <div className="stacked-bar" aria-hidden="true">
                  {dept.total > 0 ? (
                    <>
                      <span className="seg-assigned" style={{ width: `${(dept.assigned / dept.total) * 100}%` }} />
                      <span className="seg-review" style={{ width: `${(dept.under_review / dept.total) * 100}%` }} />
                      <span className="seg-progress" style={{ width: `${(dept.in_progress / dept.total) * 100}%` }} />
                      <span className="seg-resolved" style={{ width: `${(dept.resolved / dept.total) * 100}%` }} />
                    </>
                  ) : (
                    <span className="seg-empty" style={{ width: '100%' }} />
                  )}
                </div>

                <div className="dept-stat-breakdown">
                  <span>Assigned: {dept.assigned}</span>
                  <span>Review: {dept.under_review}</span>
                  <span>Progress: {dept.in_progress}</span>
                  <span>Resolved: {dept.resolved} ({resolutionPct}%)</span>
                </div>
              </button>
            );
          })}
        </div>
      </section>

      <section className="panel-card">
        <div className="panel-header panel-header-wrap">
          <div>
            <h2 className="panel-title">Centralized Complaint Monitor</h2>
            <p className="panel-subtitle">
              Inspect every student complaint, filter by department or status, and reassign departments when necessary.
            </p>
          </div>
          <span className="count-pill">
            Showing {filteredComplaints.length} of {complaints.length}
          </span>
        </div>

        <div className="admin-filters-row">
          <div className="select-filter">
            <label htmlFor="admin-dept-filter">Department</label>
            <select
              id="admin-dept-filter"
              className="input-control"
              value={deptFilter}
              onChange={(e) => setDeptFilter(e.target.value)}
            >
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </div>

          <div className="select-filter">
            <label htmlFor="admin-status-filter">Status</label>
            <select
              id="admin-status-filter"
              className="input-control"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All Statuses</option>
              {STATUS_LIST.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>

          <div className="search-box search-box-grow">
            <Search size={15} />
            <input
              type="text"
              placeholder="Search complaint ID, student, roll no, or issue..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          {(deptFilter || statusFilter || searchQuery) && (
            <button
              type="button"
              className="btn-ghost"
              onClick={() => {
                setDeptFilter('');
                setStatusFilter('');
                setSearchQuery('');
              }}
            >
              Clear Filters
            </button>
          )}
        </div>

        {error && <div className="alert-error">{error}</div>}

        {loading ? (
          <div className="empty-state">Loading centralized complaint feed...</div>
        ) : filteredComplaints.length === 0 ? (
          <div className="empty-state">
            <Inbox size={30} />
            <p>No complaints match your current selection.</p>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Complaint ID</th>
                  <th>Student</th>
                  <th>Department</th>
                  <th>Problem Statement</th>
                  <th>Status</th>
                  <th>Updated</th>
                  <th className="text-right">Manage</th>
                </tr>
              </thead>
              <tbody>
                {filteredComplaints.map((item) => {
                  const reassigned =
                    item.ai_identified_department !== item.department_name;
                  return (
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
                        <div className="table-dept-cell">
                          <DepartmentBadge departmentName={item.department_name} />
                          {reassigned && (
                            <span className="reassigned-micro">
                              Initial: {item.ai_identified_department}
                            </span>
                          )}
                        </div>
                      </td>
                      <td>
                        <div className="table-desc-cell">
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginBottom: 4 }}>
                            <CategoryBadge category={item.problem_category} />
                            <PriorityBadge priority={item.priority} />
                            {item.followup_requested && (
                              <span className="followup-banner">Follow-up Requested</span>
                            )}
                          </div>
                          <p>{item.clear_description}</p>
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
                          <span>Inspect / Reassign</span>
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <ComplaintModal
        complaint={selectedComplaint}
        mode="admin"
        departments={departments}
        onClose={() => setSelectedComplaint(null)}
        onUpdateStatus={handleUpdateStatus}
        onReassignDepartment={handleReassign}
      />
    </div>
  );
}
