import { useEffect, useMemo, useState } from "react";
import { listSupervisorAttendance, saveSupervisorAttendance } from "../api";
import { useAuth } from "../auth";
import { AttendanceStatusBadge } from "../components/AttendanceStatusBadge";
import type { AttendanceRosterRow, AttendanceStatus } from "../types";

type DraftState = Record<number, { status: AttendanceStatus | null; notes: string }>;

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function statusLabel(status: AttendanceStatus) {
  return status === "PRESENT" ? "Present" : status === "LATE" ? "Late" : "Absent";
}

export function SupervisorAttendancePage() {
  const { token, user } = useAuth();
  const [attendanceDate, setAttendanceDate] = useState(todayIso());
  const [rows, setRows] = useState<AttendanceRosterRow[]>([]);
  const [draft, setDraft] = useState<DraftState>({});
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    setError("");
    listSupervisorAttendance(token, attendanceDate)
      .then((data) => {
        setRows(data);
        setDraft(
          Object.fromEntries(
            data.map((item) => [
              item.instructor_id,
              { status: item.status ?? null, notes: item.notes ?? "" },
            ])
          )
        );
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [attendanceDate, token]);

  const stats = useMemo(() => {
    let present = 0;
    let late = 0;
    let absent = 0;
    let notScheduled = 0;
    for (const row of rows) {
      const status = draft[row.instructor_id]?.status ?? null;
      if (status === "PRESENT") present += 1;
      else if (status === "LATE") late += 1;
      else if (status === "ABSENT") absent += 1;
      else notScheduled += 1;
    }
    return { present, late, absent, notScheduled };
  }, [draft, rows]);

  async function handleSave() {
    if (!token) return;
    setSaving(true);
    setError("");
    setMessage("");
    try {
      await saveSupervisorAttendance(token, attendanceDate, {
        entries: rows.map((row) => ({
          instructor_id: row.instructor_id,
          status: draft[row.instructor_id]?.status ?? null,
          notes: draft[row.instructor_id]?.status ? draft[row.instructor_id]?.notes.trim() || null : null,
        })),
      });
      const refreshed = await listSupervisorAttendance(token, attendanceDate);
      setRows(refreshed);
      setDraft(
        Object.fromEntries(
          refreshed.map((item) => [
            item.instructor_id,
            { status: item.status ?? null, notes: item.notes ?? "" },
          ])
        )
      );
      setMessage("Attendance saved.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  function setStatus(instructorId: number, status: AttendanceStatus | null) {
    setDraft((prev) => ({
      ...prev,
      [instructorId]: {
        status,
        notes: status ? (prev[instructorId]?.notes ?? "") : "",
      },
    }));
  }

  if (!token) return null;

  return (
    <div className="evaluations-page-stack">
      <div className="page-heading">
        <h1 className="page-title">Take Attendance</h1>
        <p className="page-subtitle">Mark instructor attendance for the day and leave anyone unmarked as not scheduled.</p>
      </div>

      <div className="stat-cards">
        <div className="stat-card">
          <div className="stat-card-value" style={{ color: "#0f9b8e" }}>{stats.present}</div>
          <div className="stat-card-label">Present</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-value" style={{ color: "#c2550a" }}>{stats.late}</div>
          <div className="stat-card-label">Late</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-value" style={{ color: "#b91c1c" }}>{stats.absent}</div>
          <div className="stat-card-label">Absent</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-value" style={{ color: "#64748b" }}>{stats.notScheduled}</div>
          <div className="stat-card-label">Not Scheduled</div>
        </div>
      </div>

      <section className="card attendance-toolbar-card">
        <div className="attendance-toolbar">
          <div>
            <h2>Daily Roster</h2>
            <p className="attendance-toolbar-copy">
              Supervisor: {user?.full_name ?? "Supervisor"} • Unmarked instructors are treated as not scheduled.
            </p>
          </div>
          <div className="attendance-toolbar-actions">
            <label className="attendance-date-field">
              <span>Date</span>
              <input type="date" value={attendanceDate} onChange={(e) => setAttendanceDate(e.target.value)} />
            </label>
            <button type="button" onClick={() => void handleSave()} disabled={saving || loading}>
              {saving ? "Saving..." : "Save Attendance"}
            </button>
          </div>
        </div>
        {(error || message) && <p className={error ? "error" : "attendance-success"}>{error || message}</p>}
      </section>

      <section className="card">
        <div className="attendance-section-header">
          <div>
            <p className="all-evaluations-section__eyebrow">Supervisor Attendance</p>
            <h2>Instructor Roster</h2>
          </div>
          <AttendanceStatusBadge status={stats.notScheduled > 0 ? "NOT_SCHEDULED" : "PRESENT"} />
        </div>

        {loading ? (
          <p className="attendance-empty">Loading attendance roster...</p>
        ) : rows.length === 0 ? (
          <p className="attendance-empty">No active instructors found for attendance.</p>
        ) : (
          <div className="attendance-roster">
            {rows.map((row) => {
              const current = draft[row.instructor_id] ?? { status: null, notes: "" };
              return (
                <article key={row.instructor_id} className="attendance-row-card">
                  <div className="attendance-row-top">
                    <div>
                      <h3>{row.instructor_name}</h3>
                      <p className="attendance-row-meta">
                        {row.supervisor_name && row.supervisor_id !== user?.id
                          ? `Marked by ${row.supervisor_name}`
                          : "Ready to mark"}
                      </p>
                    </div>
                    <AttendanceStatusBadge status={current.status ?? "NOT_SCHEDULED"} />
                  </div>

                  <div className="attendance-segmented">
                    {(["PRESENT", "LATE", "ABSENT"] as AttendanceStatus[]).map((status) => (
                      <button
                        key={status}
                        type="button"
                        className={`attendance-segment-btn${current.status === status ? " active" : ""}`}
                        onClick={() => setStatus(row.instructor_id, status)}
                        disabled={!row.can_edit}
                      >
                        {statusLabel(status)}
                      </button>
                    ))}
                    <button
                      type="button"
                      className={`attendance-clear-btn${current.status === null ? " active" : ""}`}
                      onClick={() => setStatus(row.instructor_id, null)}
                      disabled={!row.can_edit}
                    >
                      Clear
                    </button>
                  </div>

                  <label className="attendance-notes-field">
                    <span>Notes</span>
                    <textarea
                      value={current.notes}
                      onChange={(e) =>
                        setDraft((prev) => ({
                          ...prev,
                          [row.instructor_id]: {
                            status: prev[row.instructor_id]?.status ?? null,
                            notes: e.target.value,
                          },
                        }))
                      }
                      placeholder="Optional attendance note"
                      disabled={!row.can_edit || current.status === null}
                    />
                  </label>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
