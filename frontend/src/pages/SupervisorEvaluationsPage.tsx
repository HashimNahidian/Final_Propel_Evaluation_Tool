import { EvaluationEditModal } from "../components/EvaluationEditModal";
import { EvaluationReportModal } from "../components/EvaluationReport";
import { EvaluationTable } from "../components/EvaluationTable";
import { EvaluationFiltersCard, type EvaluationFilterValues } from "../components/EvaluationFiltersCard";
import { SupervisorCreateEvaluation, SupervisorReevaluationPanel, ReevaluationPrefill, useSupervisorData } from "./supervisor/shared";
import { useState } from "react";

export function SupervisorEvaluationsPage() {
  const {
    token,
    user,
    error,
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
    stats,
    openDetail,
    handleSaved,
    handleCreated,
  } = useSupervisorData();
  const [showCreateInput, setShowCreateInput] = useState(false);
  const [selectedReeval, setSelectedReeval] = useState<ReevaluationPrefill | null>(null);

  if (!token) return null;

  const unreadEvaluationsCount = evaluations.filter((row) => !row.instructor_acknowledged_at).length;
  const assignedEvaluationsCount = scheduledEvaluations.filter((item) => item.status !== "COMPLETED" && item.status !== "CANCELED").length;

  function handleReevaluate(evaluationId: number) {
    const row = filteredRows.find((item) => item.id === evaluationId);
    if (!row || row.instructor_id == null) return;
    setSelectedReeval({
      evaluationId: row.id,
      instructorId: row.instructor_id,
      levelId: row.level_id,
      skillId: row.skill_id,
      sourceEvalId: row.id,
      mode: "reevaluation",
    });
    setShowCreateInput(true);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <>
      {error && <p className="error">{error}</p>}

      <div className="evaluations-page-stack">
        <div className="page-heading">
          <h1 className="page-title">Evaluation History</h1>
          <p className="page-subtitle">Review, filter, and manage your evaluation history in one place.</p>
        </div>

        <div className="stat-cards supervisor-stat-cards">
          <div className="stat-card">
            <div className="stat-card-value" style={{ color: "#023e8a" }}>{stats.total}</div>
            <div className="stat-card-label">Total Evaluations this month</div>
          </div>
          <div className="stat-card">
            <div className="stat-card-value" style={{ color: "#0f9b8e" }}>{stats.instructorCount}</div>
            <div className="stat-card-label">Instructors evaluated this month</div>
          </div>
          <div className="stat-card">
            <div className="stat-card-value" style={{ color: "#c2550a" }}>{assignedEvaluationsCount}</div>
            <div className="stat-card-label">Assigned Evaluations</div>
          </div>
        </div>

        <div className="card" style={{ marginBottom: 20 }}>
          <h2 style={{ marginBottom: 8 }}>Read Status</h2>
          <p style={{ margin: 0, fontSize: 16, fontWeight: 700, color: "#023e8a" }}>
            Unread evaluations: {unreadEvaluationsCount}
          </p>
        </div>

        {showCreateInput && selectedReeval && (
          <SupervisorCreateEvaluation
            token={token}
            users={users}
            levels={levels}
            skills={skills}
            prefill={selectedReeval}
            onCreated={(created) => {
              handleCreated(created);
              setSelectedReeval(null);
              setShowCreateInput(false);
            }}
            onCancel={() => {
              setSelectedReeval(null);
              setShowCreateInput(false);
            }}
          />
        )}

        <div className="evaluation-layout">
          <aside className="evaluation-sidebar">
            <EvaluationFiltersCard
              title="Filter Evaluations"
              filters={{
                instructor_id: filters.instructorId,
                supervisor_id: "",
                level_id: filters.levelId,
                skill_id: filters.skillId,
                final_grade: filters.finalGrade,
                needs_reevaluation: filters.needsReevaluation,
                date_from: filters.dateFrom,
                date_to: filters.dateTo,
                sort_option: filters.sortOption,
                selected_days: filters.selectedDays,
              }}
              setFilters={(updater) => {
                setFilters((prev) => {
                  const next = typeof updater === "function"
                    ? updater({
                        instructor_id: prev.instructorId,
                        supervisor_id: prev.supervisorId,
                        level_id: prev.levelId,
                        skill_id: prev.skillId,
                        final_grade: prev.finalGrade,
                        needs_reevaluation: prev.needsReevaluation,
                        date_from: prev.dateFrom,
                        date_to: prev.dateTo,
                        sort_option: prev.sortOption,
                        selected_days: prev.selectedDays,
                      } as EvaluationFilterValues)
                    : updater;
                  return {
                    ...prev,
                    instructorId: next.instructor_id,
                    supervisorId: next.supervisor_id,
                    levelId: next.level_id,
                    skillId: next.skill_id,
                    finalGrade: next.final_grade,
                    needsReevaluation: next.needs_reevaluation,
                    dateFrom: next.date_from,
                    dateTo: next.date_to,
                    sortOption: next.sort_option,
                    selectedDays: next.selected_days,
                  };
                });
              }}
              levels={levels}
              skills={skills}
              instructors={users}
              onApply={applyFilters}
              onClear={clearFilters}
            />
          </aside>

          <div className="evaluation-main">
            <SupervisorReevaluationPanel
              users={users}
              skills={skills}
              assignedEvaluations={filteredAssignedEvaluations}
              filters={filters}
              setFilters={setFilters}
              onReevaluate={(evaluation) => handleReevaluate(evaluation.id)}
              showControls={false}
            />

            <section className="card all-evaluations-section">
              <div className="all-evaluations-section__header">
                <div className="all-evaluations-section__title-block">
                  <p className="all-evaluations-section__eyebrow">Supervisor Records</p>
                  <h2>All Evaluations</h2>
                  <p className="all-evaluations-section__subtitle">
                    Review evaluation history, open reports, and respond to evaluation updates from one workspace.
                  </p>
                </div>
                {loadingDetail && (
                  <span className="all-evaluations-section__status">Loading report...</span>
                )}
              </div>

              {needsReevalMode && (
                <p style={{ marginTop: -4, marginBottom: 14, color: "#c2550a", fontWeight: 600 }}>
                  Showing only evaluations that need reevaluation.
                </p>
              )}

              <div className="all-evaluations-section__table">
                <EvaluationTable
                  rows={filteredRows}
                  onView={(id) => openDetail(id, "view")}
                  onEdit={(id) => openDetail(id, "edit")}
                  onReevaluate={handleReevaluate}
                />
              </div>
              {filteredRows.length === 0 && (
                <p style={{ color: "#64748b", fontSize: 14, paddingTop: 8 }}>No evaluations match the current filters.</p>
              )}
            </section>
          </div>
        </div>
      </div>

      {reportEval && <EvaluationReportModal evaluation={reportEval} onClose={() => setReportEval(null)} />}

      {editEval && (
        <EvaluationEditModal
          token={token}
          evaluation={editEval}
          onSaved={handleSaved}
          onSubmitted={handleSaved}
          onClose={() => setEditEval(null)}
        />
      )}
    </>
  );
}
