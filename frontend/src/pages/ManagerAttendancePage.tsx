import { useEffect, useMemo, useState } from "react";
import { listManagerAttendance, listUsers } from "../api";
import { useAuth } from "../auth";
import { BarChart } from "../components/BarChart";
import { AttendanceStatusBadge } from "../components/AttendanceStatusBadge";
import type { AttendanceDerivedStatus, AttendanceRosterRow, User } from "../types";

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

export function ManagerAttendancePage() {
  const { token } = useAuth();
  const [rows, setRows] = useState<AttendanceRosterRow[]>([]);
  const [todayRows, setTodayRows] = useState<AttendanceRosterRow[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({
    dateFrom: todayIso(),
    dateTo: todayIso(),
    instructorId: "",
    supervisorId: "",
    status: "",
  });

  useEffect(() => {
    if (!token) return;
    listUsers(token, { includeInactive: true })
      .then((data) => setUsers(data.filter((item) => item.is_active)))
      .catch((err: Error) => setError(err.message));
  }, [token]);

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    setError("");
    Promise.all([
      listManagerAttendance(token, {
        date_from: filters.dateFrom,
        date_to: filters.dateTo,
        instructor_id: filters.instructorId ? Number(filters.instructorId) : undefined,
        supervisor_id: filters.supervisorId ? Number(filters.supervisorId) : undefined,
        status: filters.status ? (filters.status as AttendanceDerivedStatus) : undefined,
      }),
      listManagerAttendance(token, { date_from: todayIso(), date_to: todayIso() }),
    ])
      .then(([attendanceRows, currentDayRows]) => {
        setRows(attendanceRows);
        setTodayRows(currentDayRows);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [filters, token]);

  const instructors = useMemo(() => users.filter((item) => item.role === "INSTRUCTOR"), [users]);
  const supervisors = useMemo(() => users.filter((item) => item.role === "SUPERVISOR"), [users]);

  const todaySummary = useMemo(() => {
    const counts = { PRESENT: 0, LATE: 0, ABSENT: 0, NOT_SCHEDULED: 0 };
    for (const row of todayRows) {
      counts[row.derived_status] += 1;
    }
    return counts;
  }, [todayRows]);

  const trendData = useMemo(() => {
    const grouped = new Map<string, number>();
    for (const row of rows) {
      const current = grouped.get(row.attendance_date) ?? 0;
      grouped.set(row.attendance_date, current + (row.derived_status === "PRESENT" ? 1 : 0));
    }
    return Array.from(grouped.entries())
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([day, value]) => ({
        label: new Date(`${day}T00:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" }),
        value,
        color: "#0f9b8e",
      }));
  }, [rows]);

  if (!token) return null;

  return (
    <div className="evaluations-page-stack">
      <div className="page-heading">
        <h1 className="page-title">Attendance Dashboard</h1>
        <p className="page-subtitle">Review supervisor-entered attendance, filter across dates, and monitor daily trends.</p>
      </div>

      <div className="stat-cards">
        <div className="stat-card">
          <div className="stat-card-value" style={{ color: "#0f9b8e" }}>{todaySummary.PRESENT}</div>
          <div className="stat-card-label">Present today</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-value" style={{ color: "#c2550a" }}>{todaySummary.LATE}</div>
          <div className="stat-card-label">Late today</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-value" style={{ color: "#b91c1c" }}>{todaySummary.ABSENT}</div>
          <div className="stat-card-label">Absent today</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-value" style={{ color: "#64748b" }}>{todaySummary.NOT_SCHEDULED}</div>
          <div className="stat-card-label">Not Scheduled today</div>
        </div>
      </div>

      <section className="card attendance-filters-card">
        <div className="attendance-section-header">
          <div>
            <p className="all-evaluations-section__eyebrow">Manager Filters</p>
            <h2>Attendance Filters</h2>
          </div>
        </div>

        <div className="attendance-filter-grid">
          <label>
            From
            <input
              type="date"
              value={filters.dateFrom}
              onChange={(e) => setFilters((prev) => ({ ...prev, dateFrom: e.target.value }))}
            />
          </label>
          <label>
            To
            <input
              type="date"
              value={filters.dateTo}
              onChange={(e) => setFilters((prev) => ({ ...prev, dateTo: e.target.value }))}
            />
          </label>
          <label>
            Instructor
            <select
              value={filters.instructorId}
              onChange={(e) => setFilters((prev) => ({ ...prev, instructorId: e.target.value }))}
            >
              <option value="">All instructors</option>
              {instructors.map((item) => (
                <option key={item.id} value={item.id}>{item.full_name}</option>
              ))}
            </select>
          </label>
          <label>
            Supervisor
            <select
              value={filters.supervisorId}
              onChange={(e) => setFilters((prev) => ({ ...prev, supervisorId: e.target.value }))}
            >
              <option value="">All supervisors</option>
              {supervisors.map((item) => (
                <option key={item.id} value={item.id}>{item.full_name}</option>
              ))}
            </select>
          </label>
          <label>
            Status
            <select
              value={filters.status}
              onChange={(e) => setFilters((prev) => ({ ...prev, status: e.target.value }))}
            >
              <option value="">All statuses</option>
              <option value="PRESENT">Present</option>
              <option value="LATE">Late</option>
              <option value="ABSENT">Absent</option>
              <option value="NOT_SCHEDULED">Not Scheduled</option>
            </select>
          </label>
        </div>
      </section>

      <div className="two-col">
        <section className="card">
          <h2>Present Trend</h2>
          {trendData.length > 0 ? (
            <BarChart data={trendData} labelWidth={74} />
          ) : (
            <p className="attendance-empty">No attendance trend data for the current filters.</p>
          )}
        </section>

        <section className="card">
          <h2>Current Filter Snapshot</h2>
          <div className="attendance-status-stack">
            {(["PRESENT", "LATE", "ABSENT", "NOT_SCHEDULED"] as AttendanceDerivedStatus[]).map((status) => {
              const count = rows.filter((row) => row.derived_status === status).length;
              return (
                <div key={status} className="attendance-status-row">
                  <AttendanceStatusBadge status={status} />
                  <strong>{count}</strong>
                </div>
              );
            })}
          </div>
        </section>
      </div>

      <section className="card all-evaluations-section">
        <div className="all-evaluations-section__header">
          <div className="all-evaluations-section__title-block">
            <p className="all-evaluations-section__eyebrow">Attendance Records</p>
            <h2>All Attendance</h2>
            <p className="all-evaluations-section__subtitle">
              Blank attendance remains not scheduled and is surfaced here as a derived status.
            </p>
          </div>
        </div>

        {error && <p className="error">{error}</p>}
        {loading ? (
          <p className="attendance-empty">Loading attendance data...</p>
        ) : rows.length === 0 ? (
          <p className="attendance-empty">No attendance rows match the current filters.</p>
        ) : (
          <div className="attendance-table-wrap">
            <table className="attendance-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Instructor</th>
                  <th>Supervisor</th>
                  <th>Status</th>
                  <th>Notes</th>
                  <th>Last Updated</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={`${row.attendance_date}-${row.instructor_id}`}>
                    <td>{new Date(`${row.attendance_date}T00:00:00`).toLocaleDateString()}</td>
                    <td>{row.instructor_name}</td>
                    <td>{row.supervisor_name ?? "Not Scheduled"}</td>
                    <td><AttendanceStatusBadge status={row.derived_status} /></td>
                    <td>{row.notes ?? "—"}</td>
                    <td>{row.updated_at ? new Date(row.updated_at).toLocaleString() : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
