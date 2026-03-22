import { FormEvent, useEffect, useMemo, useState } from "react";
import type { Dispatch, SetStateAction } from "react";
import { useAuth } from "../../auth";
import {
  completeSupervisorReevaluation,
  createSupervisorEvaluation,
  getSupervisorEvaluationDetail,
  listSupervisorEvaluations,
  listSupervisorInstructors,
  listSupervisorLevels,
  listSupervisorReevaluations,
  listSupervisorScheduledEvaluations,
  listSupervisorSkillAttributes,
  listSupervisorSkills,
} from "../../api";
import { EvaluationTimer } from "../../components/EvaluationTimer";
import type {
  Attribute,
  EvaluationDetail,
  EvaluationSummary,
  Level,
  ReevaluationRequest,
  ScheduledEvaluation,
  Skill,
  User,
} from "../../types";
import { currentMonthStats } from "../../components/EvaluationMonthlyStats";

export type ReevaluationPrefill = {
  evaluationId: number;
  instructorId: number;
  levelId: number;
  skillId: number;
  sourceEvalId?: number;
  scheduledEvaluationId?: number;
  mode?: "reevaluation" | "scheduled";
  helperText?: string;
};

type SupervisorFilters = {
  instructorId: string;
  supervisorId: string;
  levelId: string;
  skillId: string;
  finalGrade: string;
  needsReevaluation: string;
  dateFrom: string;
  dateTo: string;
  sortOption: string;
  selectedDays: number[];
};

const DEFAULT_FILTERS: SupervisorFilters = {
  instructorId: "",
  supervisorId: "",
  levelId: "",
  skillId: "",
  finalGrade: "",
  needsReevaluation: "",
  dateFrom: "",
  dateTo: "",
  sortOption: "created_at:desc",
  selectedDays: [],
};

const RATING_LABEL: Record<number, string> = {
  1: "1 - Does not meet Standards",
  2: "2 - Needs Improvement",
  3: "3 - Meets Standard",
  4: "4 - Exceeds Standard",
  5: "5 - Outstanding",
};

function fmtDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "2-digit" });
}

function fmtDateWithWeekday(iso: string) {
  const date = new Date(iso.includes("T") ? iso : `${iso}T00:00:00`);
  return {
    weekday: date.toLocaleDateString("en-US", { weekday: "short" }),
    date: date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    }),
  };
}

export function useSupervisorData() {
  const { token, user } = useAuth();
  const [error, setError] = useState("");
  const [users, setUsers] = useState<User[]>([]);
  const [levels, setLevels] = useState<Level[]>([]);
  const [skills, setSkills] = useState<Skill[]>([]);
  const [evaluations, setEvaluations] = useState<EvaluationSummary[]>([]);
  const [reevaluations, setReevaluations] = useState<ReevaluationRequest[]>([]);
  const [scheduledEvaluations, setScheduledEvaluations] = useState<ScheduledEvaluation[]>([]);
  const [needsReevalMode, setNeedsReevalMode] = useState(false);
  const [reportEval, setReportEval] = useState<EvaluationDetail | null>(null);
  const [editEval, setEditEval] = useState<EvaluationDetail | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [filters, setFilters] = useState<SupervisorFilters>(DEFAULT_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState<SupervisorFilters>(DEFAULT_FILTERS);

  useEffect(() => {
    if (!token) return;
    Promise.all([
      listSupervisorInstructors(token),
      listSupervisorLevels(token),
      listSupervisorSkills(token),
      listSupervisorEvaluations(token),
      listSupervisorReevaluations(token),
      listSupervisorScheduledEvaluations(token),
    ])
      .then(([u, l, s, e, r, scheduled]) => {
        setUsers(u);
        setLevels(l);
        setSkills(s);
        setEvaluations(e);
        setReevaluations(r);
        setScheduledEvaluations(scheduled);
      })
      .catch((e: Error) => setError(e.message));
  }, [token]);

  function refreshData() {
    if (!token) return;
    Promise.all([
      listSupervisorEvaluations(token),
      listSupervisorReevaluations(token),
      listSupervisorScheduledEvaluations(token),
    ])
      .then(([e, r, scheduled]) => {
        setEvaluations(e);
        setReevaluations(r);
        setScheduledEvaluations(scheduled);
      })
      .catch((e: Error) => setError(e.message));
  }

  function applyFilters() {
    setAppliedFilters(filters);
  }

  function clearFilters() {
    setFilters(DEFAULT_FILTERS);
    setAppliedFilters(DEFAULT_FILTERS);
    setNeedsReevalMode(false);
  }

  async function openDetail(id: number, mode: "view" | "edit") {
    if (!token) return;
    setLoadingDetail(true);
    try {
      const detail = await getSupervisorEvaluationDetail(token, id);
      mode === "view" ? setReportEval(detail) : setEditEval(detail);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoadingDetail(false);
    }
  }

  async function handleCompleteReevaluation(id: number) {
    if (!token) return;
    try {
      await completeSupervisorReevaluation(token, id);
      refreshData();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  function handleSaved(updated: EvaluationDetail) {
    setEvaluations((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
    refreshData();
    setEditEval(null);
  }

  function handleCreated(created: EvaluationDetail) {
    setEvaluations((prev) => [created, ...prev.filter((item) => item.id !== created.id)]);
    refreshData();
    setNeedsReevalMode(false);
    setFilters((prev) => ({ ...prev, needsReevaluation: "" }));
    setAppliedFilters((prev) => ({ ...prev, needsReevaluation: "" }));
  }

  const stats = useMemo(() => currentMonthStats(evaluations), [evaluations]);

  const filteredRows = useMemo(() => {
    return [...evaluations]
      .filter((row) => {
        if (appliedFilters.instructorId && row.instructor_id !== Number(appliedFilters.instructorId)) return false;
        if (appliedFilters.supervisorId && row.supervisor_id !== Number(appliedFilters.supervisorId)) return false;
        if (appliedFilters.levelId && row.level_id !== Number(appliedFilters.levelId)) return false;
        if (appliedFilters.skillId && row.skill_id !== Number(appliedFilters.skillId)) return false;
        if (appliedFilters.finalGrade && row.final_grade !== Number(appliedFilters.finalGrade)) return false;
        if (appliedFilters.needsReevaluation === "true" && !row.needs_reevaluation) return false;
        if (appliedFilters.needsReevaluation === "false" && row.needs_reevaluation) return false;
        if (appliedFilters.dateFrom && new Date(row.created_at) < new Date(appliedFilters.dateFrom)) return false;
        if (appliedFilters.dateTo) {
          const endDate = new Date(appliedFilters.dateTo);
          endDate.setHours(23, 59, 59, 999);
          if (new Date(row.created_at) > endDate) return false;
        }
        if (appliedFilters.selectedDays.length > 0 && !appliedFilters.selectedDays.includes(new Date(row.created_at).getDay())) {
          return false;
        }
        if (needsReevalMode && !row.needs_reevaluation) return false;
        return true;
      })
      .sort((a, b) => {
        const getSortValue = (row: EvaluationSummary) => {
          const [sortBy] = appliedFilters.sortOption.split(":");
          switch (sortBy) {
            case "updated_at":
              return new Date(row.updated_at).getTime();
            case "final_grade":
              return row.final_grade ?? -1;
            case "id":
              return row.id;
            case "instructor_id":
              return row.instructor_id;
            case "supervisor_id":
              return row.supervisor_id;
            default:
              return new Date(row.created_at).getTime();
          }
        };

        const valueA = getSortValue(a);
        const valueB = getSortValue(b);
        if (valueA !== valueB) {
          const [, sortDir = "desc"] = appliedFilters.sortOption.split(":");
          return sortDir === "asc" ? Number(valueA) - Number(valueB) : Number(valueB) - Number(valueA);
        }
        return b.id - a.id;
      });
  }, [appliedFilters, evaluations, needsReevalMode]);

  const filteredReevaluations = useMemo(() => {
    return reevaluations.filter((row) => {
      if (appliedFilters.instructorId && row.instructor_id !== Number(appliedFilters.instructorId)) return false;
      if (appliedFilters.skillId && row.skill_id !== Number(appliedFilters.skillId)) return false;
      return true;
    });
  }, [appliedFilters, reevaluations]);

  const filteredAssignedEvaluations = useMemo(() => {
    return evaluations.filter((row) => {
      if (!row.needs_reevaluation) return false;
      if (appliedFilters.instructorId && row.instructor_id !== Number(appliedFilters.instructorId)) return false;
      if (appliedFilters.levelId && row.level_id !== Number(appliedFilters.levelId)) return false;
      if (appliedFilters.skillId && row.skill_id !== Number(appliedFilters.skillId)) return false;
      return true;
    });
  }, [appliedFilters, evaluations]);

  return {
    token,
    user,
    error,
    setError,
    users,
    levels,
    skills,
    evaluations,
    scheduledEvaluations,
    reportEval,
    setReportEval,
    editEval,
    setEditEval,
    loadingDetail,
    needsReevalMode,
    setNeedsReevalMode,
    filters,
    setFilters,
    applyFilters,
    clearFilters,
    filteredRows,
    filteredAssignedEvaluations,
    filteredReevaluations,
    stats,
    refreshData,
    openDetail,
    handleCompleteReevaluation,
    handleSaved,
    handleCreated,
  };
}

export function SupervisorReevaluationPanel({
  users,
  skills,
  assignedEvaluations,
  filters,
  setFilters,
  onReevaluate,
  showControls = true,
}: {
  users: User[];
  skills: Skill[];
  assignedEvaluations: EvaluationSummary[];
  filters: SupervisorFilters;
  setFilters: Dispatch<SetStateAction<SupervisorFilters>>;
  onReevaluate: (evaluation: EvaluationSummary) => void;
  showControls?: boolean;
}) {
  return (
    <div className="card" style={{ marginBottom: 20 }}>
      <h2 style={{ marginBottom: 12 }}>Needs Reevaluation</h2>
      {showControls && (
        <div className="form inline" style={{ marginBottom: 12 }}>
          <select
            value={filters.instructorId}
            onChange={(e) => setFilters((prev) => ({ ...prev, instructorId: e.target.value }))}
          >
            <option value="">All instructors</option>
            {users.map((u) => (
              <option key={u.id} value={u.id}>
                {u.full_name}
              </option>
            ))}
          </select>
          <select
            value={filters.skillId}
            onChange={(e) => setFilters((prev) => ({ ...prev, skillId: e.target.value }))}
          >
            <option value="">All skills</option>
            {skills.map((skill) => (
              <option key={skill.id} value={skill.id}>
                {skill.name}
              </option>
            ))}
          </select>
        </div>
      )}

      {assignedEvaluations.length > 0 ? (
        <div className="evaluation-table-wrap">
        <table className="evaluation-table evaluation-table--secondary">
          <thead>
            <tr>
              <th className="evaluation-table__level-col">Level</th>
              <th className="evaluation-table__skill-col">Skill</th>
              <th className="evaluation-table__grade-col">Grade</th>
              <th className="evaluation-table__date-col">Date</th>
              <th className="evaluation-table__actions-col">Actions</th>
            </tr>
          </thead>
          <tbody>
            {assignedEvaluations.map((evaluation) => (
              <tr key={evaluation.id}>
                <td className="evaluation-table__level-col" title={evaluation.level_name}>{evaluation.level_name}</td>
                <td className="evaluation-table__skill-col" title={evaluation.skill_name}>
                  <div className="evaluation-table__skill-stack">
                    <span className="evaluation-table__primary-text">{evaluation.skill_name}</span>
                    <span className="evaluation-table__secondary-text">{evaluation.instructor_name}</span>
                  </div>
                </td>
                <td className="evaluation-table__grade-col">
                  <span className="dashboard-grade-value">{evaluation.final_grade ?? "—"}</span>
                </td>
                <td className="evaluation-table__date-col">
                  {(() => {
                    const formattedDate = fmtDateWithWeekday(evaluation.created_at);
                    return (
                      <span className="dashboard-date-stack">
                        <span className="dashboard-date-stack__weekday">{formattedDate.weekday}</span>
                        <span className="dashboard-date-stack__date">{formattedDate.date}</span>
                      </span>
                    );
                  })()}
                </td>
                <td className="evaluation-table__actions-col">
                  <div className="dashboard-actions-group">
                  <button type="button" className="table-action-btn" onClick={() => onReevaluate(evaluation)}>
                    Reevaluate
                  </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      ) : (
        <p style={{ color: "#64748b", fontSize: 14 }}>No open reevaluation assignments.</p>
      )}
    </div>
  );
}

export function SupervisorCreateEvaluation({
  token,
  users,
  levels,
  skills,
  prefill,
  assignedEvals = [],
  onSelectAssignedEval,
  onCreated,
  onCancel,
}: {
  token: string;
  users: User[];
  levels: Level[];
  skills: Skill[];
  prefill: ReevaluationPrefill | null;
  assignedEvals?: ScheduledEvaluation[];
  onSelectAssignedEval?: (evaluation: ScheduledEvaluation) => void;
  onCreated: (created: EvaluationDetail) => void;
  onCancel: () => void;
}) {
  const [instructorId, setInstructorId] = useState<number>(users[0]?.id ?? 0);
  const [levelId, setLevelId] = useState<number>(levels[0]?.id ?? 0);
  const [skillId, setSkillId] = useState<number>(0);
  const [notes, setNotes] = useState("");
  const [durationSeconds, setDurationSeconds] = useState<number | null>(prefill ? 0 : null);
  const [needsReevaluation, setNeedsReevaluation] = useState(false);
  const [error, setError] = useState("");
  const [attributes, setAttributes] = useState<Attribute[]>([]);
  const [ratings, setRatings] = useState<Record<number, number>>({});
  const levelSkills = useMemo(() => skills.filter((item) => item.level_id === levelId), [skills, levelId]);
  const isReevaluation = prefill?.mode === "reevaluation";
  const isScheduledCompletion = prefill?.mode === "scheduled";

  useEffect(() => {
      if (users.length > 0 && !instructorId) setInstructorId(users[0].id);
  }, [instructorId, users]);

  useEffect(() => {
    if (levels.length > 0 && !levelId) setLevelId(levels[0].id);
  }, [levelId, levels]);

  useEffect(() => {
    if (levelSkills.length === 0) {
      setSkillId(0);
      return;
    }
    if (!levelSkills.some((skill) => skill.id === skillId)) {
      setSkillId(levelSkills[0].id);
    }
  }, [levelSkills, skillId]);

  useEffect(() => {
    if (!prefill) return;
    setInstructorId(prefill.instructorId);
    setLevelId(prefill.levelId);
    setSkillId(prefill.skillId);
    setDurationSeconds(0);
    setNotes(prefill.helperText ?? "");
  }, [prefill]);

  useEffect(() => {
    if (!skillId) return;
    listSupervisorSkillAttributes(token, skillId)
      .then((attrs) => {
        setAttributes(attrs);
        const defaults: Record<number, number> = {};
        for (const attr of attrs) defaults[attr.id] = 3;
        setRatings(defaults);
      })
      .catch(() => {
        setAttributes([]);
        setRatings({});
      });
  }, [skillId, token]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const created = await createSupervisorEvaluation(token, {
        instructor_id: instructorId,
        skill_id: skillId,
        source_evaluation_id: prefill?.sourceEvalId ?? prefill?.evaluationId ?? undefined,
        scheduled_evaluation_id: prefill?.scheduledEvaluationId,
        notes: notes.trim() || undefined,
        duration_seconds: durationSeconds,
        ratings: Object.entries(ratings).map(([id, value]) => ({
          attribute_id: Number(id),
          rating: value,
        })),
        needs_reevaluation: needsReevaluation,
      });
      setNotes("");
      setDurationSeconds(null);
      setNeedsReevaluation(false);
      onCreated(created);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
        <h2 style={{ marginBottom: 0 }}>{isReevaluation ? "Reevaluate Instructor" : "Create Evaluation"}</h2>
        <button type="button" className="btn-add" onClick={onCancel}>Cancel</button>
      </div>
      <div
        style={{
          marginTop: 16,
          marginBottom: 20,
          border: "1px solid #dbeafe",
          borderRadius: 16,
          padding: 16,
          background: "#f8fbff",
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, marginBottom: 6 }}>
          <h3 style={{ margin: 0, color: "#023e8a" }}>Assigned Evals ({assignedEvals.length})</h3>
          <span style={{ fontSize: 12, fontWeight: 700, color: "#c2550a", textTransform: "uppercase", letterSpacing: "0.04em" }}>
            Scheduled
          </span>
        </div>
        {assignedEvals.length === 0 ? (
          <p style={{ margin: 0, color: "#64748b", fontSize: 14 }}>No pending scheduled evaluations.</p>
        ) : (
          <div className="evaluation-table-wrap">
          <table className="evaluation-table evaluation-table--secondary">
            <thead>
              <tr>
                <th className="evaluation-table__name-col">Instructor</th>
                <th className="evaluation-table__level-col">Level</th>
                <th className="evaluation-table__skill-col">Skill</th>
                <th className="evaluation-table__date-col">Date</th>
                <th className="evaluation-table__acknowledged-col">Status</th>
                <th className="evaluation-table__actions-col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {assignedEvals.map((evaluation) => (
                <tr key={evaluation.id}>
                  <td className="evaluation-table__name-col" title={evaluation.instructor_name}>{evaluation.instructor_name}</td>
                  <td className="evaluation-table__level-col" title={evaluation.level_name}>{evaluation.level_name}</td>
                  <td className="evaluation-table__skill-col" title={evaluation.skill_name}>{evaluation.skill_name}</td>
                  <td className="evaluation-table__date-col">
                    {(() => {
                      const formattedDate = fmtDateWithWeekday(evaluation.target_date);
                      return (
                        <span className="dashboard-date-stack">
                          <span className="dashboard-date-stack__weekday">{formattedDate.weekday}</span>
                          <span className="dashboard-date-stack__date">{formattedDate.date}</span>
                        </span>
                      );
                    })()}
                  </td>
                  <td className="evaluation-table__acknowledged-col">
                    <span className={`dashboard-status-badge ${evaluation.status === "COMPLETED" ? "is-read" : "is-unread"}`}>
                      {evaluation.status}
                    </span>
                  </td>
                  <td className="evaluation-table__actions-col">
                    <div className="dashboard-actions-group">
                    <button
                      type="button"
                      className="table-action-btn"
                      onClick={() => onSelectAssignedEval?.(evaluation)}
                      title={`Complete scheduled evaluation for ${evaluation.instructor_name}`}
                    >
                      Complete
                    </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        )}
      </div>
      {isReevaluation && (
        <p style={{ marginTop: 10, color: "#64748b", fontSize: 14 }}>
          Reevaluating for {levels.find((level) => level.id === levelId)?.name ?? "selected level"} / {skills.find((skill) => skill.id === skillId)?.name ?? "selected skill"}.
        </p>
      )}
      {isScheduledCompletion && !isReevaluation && (
        <p style={{ marginTop: 10, color: "#64748b", fontSize: 14 }}>
          {prefill?.helperText ?? "Complete this assigned evaluation by entering ratings and notes."}
        </p>
      )}
      <form className="form" onSubmit={onSubmit}>
        <label>
          Instructor
          <select
            required
            value={instructorId}
            onChange={(e) => setInstructorId(Number(e.target.value))}
            disabled={isReevaluation || isScheduledCompletion}
          >
            {users.map((u) => (
              <option key={u.id} value={u.id}>
                {u.full_name}
              </option>
            ))}
          </select>
        </label>

        <label>
          Swim Level
          <select
            value={levelId}
            onChange={(e) => setLevelId(Number(e.target.value))}
            disabled={isReevaluation || isScheduledCompletion}
          >
            {levels.map((l) => (
              <option key={l.id} value={l.id}>
                {l.name}
              </option>
            ))}
          </select>
        </label>

        <label>
          Stroke / Skill
          <select
            value={skillId}
            onChange={(e) => setSkillId(Number(e.target.value))}
            disabled={isReevaluation || isScheduledCompletion}
          >
            {levelSkills.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>

        {attributes.length > 0 && (
          <fieldset className="edit-ratings-fieldset">
            <legend style={{ fontWeight: 700, color: "#023e8a", padding: "0 6px" }}>
              Performance Ratings
            </legend>
            {attributes.map((attr) => (
              <label key={attr.id} className="inline-rating edit-rating-row">
                <span className="edit-rating-label">{attr.name}</span>
                <select
                  value={ratings[attr.id] ?? 3}
                  onChange={(e) =>
                    setRatings((prev) => ({ ...prev, [attr.id]: Number(e.target.value) }))
                  }
                >
                  {[1, 2, 3, 4, 5].map((value) => (
                    <option key={value} value={value}>{RATING_LABEL[value]}</option>
                  ))}
                </select>
              </label>
            ))}
          </fieldset>
        )}

        <label>
          Notes
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Optional coaching notes..."
          />
        </label>

        <div>
          <div style={{ fontWeight: 700, color: "#023e8a", marginBottom: 8 }}>Skill time tracking</div>
          <EvaluationTimer
            initialSeconds={durationSeconds ?? 0}
            onChange={(seconds) => setDurationSeconds(seconds)}
          />
        </div>

        <label style={{ display: "flex", alignItems: "center", gap: 10, fontWeight: 600 }}>
          <input
            type="checkbox"
            checked={needsReevaluation}
            onChange={(e) => setNeedsReevaluation(e.target.checked)}
            style={{ width: "auto" }}
          />
          Create explicit reevaluation request
        </label>

        {error && <p className="error">{error}</p>}
        <button type="submit" disabled={levelSkills.length === 0}>Create Evaluation</button>
      </form>
    </div>
  );
}
