import type { EvaluationSummary } from "../types";
function fmtDateWithWeekday(iso: string) {
  const date = new Date(iso);
  return {
    weekday: date.toLocaleDateString("en-US", { weekday: "short" }),
    date: date.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    }),
  };
}

const SINGLE_LINE_CELL_STYLE = {
  whiteSpace: "nowrap" as const,
  overflow: "hidden",
  textOverflow: "ellipsis",
};

function cx(...parts: Array<string | undefined | false>) {
  return parts.filter(Boolean).join(" ");
}

function EvaluationStatusBadge({ acknowledgedAt }: { acknowledgedAt?: string | null }) {
  const acknowledged = Boolean(acknowledgedAt);
  return (
    <span
      className={`dashboard-status-badge${acknowledged ? " is-read" : " is-unread"}`}
      title={acknowledged && acknowledgedAt ? `Read at ${new Date(acknowledgedAt).toLocaleString()}` : "Unread"}
    >
      {acknowledged ? "Read" : "Unread"}
    </span>
  );
}

function TableActionButton({
  label,
  onClick,
  tone = "neutral",
  compact = false,
}: {
  label: string;
  onClick: () => void;
  tone?: "neutral" | "primary" | "attention" | "danger";
  compact?: boolean;
}) {
  return (
    <button
      type="button"
      className={`table-action-btn${compact ? " is-compact" : ""} is-${tone}`}
      onClick={onClick}
    >
      {label}
    </button>
  );
}

export function EvaluationTable({
  rows,
  onView,
  onEdit,
  onDelete,
  onReevaluate,
  showAcknowledged = false,
  managerDashboardCompact = false,
}: {
  rows: EvaluationSummary[];
  onView?: (id: number) => void;
  onEdit?: (id: number) => void;
  onDelete?: (id: number) => void;
  onReevaluate?: (id: number) => void;
  showAcknowledged?: boolean;
  managerDashboardCompact?: boolean;
}) {
  const hasActions = onView !== undefined || onEdit !== undefined || onDelete !== undefined || onReevaluate !== undefined;
  const tableClassName = cx(
    "evaluation-table",
    managerDashboardCompact && "dashboard-recent-table evaluation-table--compact",
  );
  const wrapClassName = cx(
    "evaluation-table-wrap",
    managerDashboardCompact && "dashboard-recent-table-wrap",
  );
  const textCellClassName = managerDashboardCompact ? "dashboard-recent-table__text" : undefined;
  const nameCellClassName = cx("evaluation-table__name-col", managerDashboardCompact && "dashboard-recent-table__name");
  const levelCellClassName = cx("evaluation-table__level-col", managerDashboardCompact ? "dashboard-recent-table__level" : textCellClassName);
  const skillCellClassName = cx("evaluation-table__skill-col", managerDashboardCompact ? "dashboard-recent-table__skill" : textCellClassName);
  const idCellClassName = cx("evaluation-table__id-col", managerDashboardCompact && "dashboard-recent-table__id");
  const gradeCellClassName = cx("evaluation-table__grade-col", managerDashboardCompact && "dashboard-recent-table__grade");
  const dateCellClassName = cx("evaluation-table__date-col", managerDashboardCompact && "dashboard-recent-table__date");
  const actionsCellClassName = cx("evaluation-table__actions-col", managerDashboardCompact && "dashboard-recent-table__actions");
  const acknowledgedCellClassName = cx("evaluation-table__acknowledged-col", managerDashboardCompact && "dashboard-recent-table__acknowledged");

  return (
    <div className={wrapClassName}>
      <table className={tableClassName}>
        {managerDashboardCompact && (
          <colgroup>
            <col className="dashboard-recent-table__id-col" />
            <col className="dashboard-recent-table__name-col" />
            <col className="dashboard-recent-table__name-col" />
            <col className="dashboard-recent-table__level-col" />
            <col className="dashboard-recent-table__skill-col" />
            <col className="dashboard-recent-table__grade-col" />
            {showAcknowledged && <col className="dashboard-recent-table__acknowledged-col" />}
            <col className="dashboard-recent-table__date-col" />
            {hasActions && <col className="dashboard-recent-table__actions-col" />}
          </colgroup>
        )}
      <thead>
        <tr>
          <th className={idCellClassName}>ID</th>
          <th className={nameCellClassName}>Instructor</th>
          <th className={nameCellClassName}>Supervisor</th>
          <th className={levelCellClassName}>Level</th>
          <th className={skillCellClassName}>Skill</th>
          <th className={gradeCellClassName}>Grade</th>
          {showAcknowledged && <th className={acknowledgedCellClassName}>Acknowledged</th>}
          <th className={dateCellClassName}>Date</th>
          {hasActions && <th className={actionsCellClassName}>Actions</th>}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr
            key={row.id}
            className={managerDashboardCompact && (row.needs_reevaluation || (row.final_grade ?? 99) <= 2)
              ? "dashboard-recent-table__row is-flagged"
              : managerDashboardCompact ? "dashboard-recent-table__row" : undefined}
            style={!managerDashboardCompact && (row.needs_reevaluation || (row.final_grade ?? 99) <= 2)
              ? { background: "#fff4e5" }
              : undefined}
          >
            <td className={idCellClassName}>{row.id}</td>
            <td className={nameCellClassName} title={row.instructor_name}>{row.instructor_name}</td>
            <td className={nameCellClassName} title={row.supervisor_name}>{row.supervisor_name}</td>
            <td className={levelCellClassName} title={row.level_name}>{row.level_name}</td>
            <td className={skillCellClassName} title={row.skill_name}>{row.skill_name}</td>
            <td className={gradeCellClassName}>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: managerDashboardCompact ? "center" : "center",
                  gap: 8,
                  flexWrap: "nowrap",
                  ...SINGLE_LINE_CELL_STYLE,
                }}
              >
                <span className="dashboard-grade-value">
                  {row.final_grade != null ? row.final_grade : "—"}
                </span>
              </div>
            </td>
            {showAcknowledged && (
              <td className={acknowledgedCellClassName}>
                <EvaluationStatusBadge acknowledgedAt={row.instructor_acknowledged_at} />
              </td>
            )}
            <td className={dateCellClassName}>
              {(() => {
                const formattedDate = fmtDateWithWeekday(row.created_at);
                return (
                  <span className="dashboard-date-stack">
                    <span className="dashboard-date-stack__weekday">{formattedDate.weekday}</span>
                    <span className="dashboard-date-stack__date">{formattedDate.date}</span>
                  </span>
                );
              })()}
            </td>
            {hasActions && (
              <td className={actionsCellClassName}>
                <div className="dashboard-actions-group">
                  {onView && (
                    <TableActionButton label="View" tone="primary" compact={managerDashboardCompact} onClick={() => onView(row.id)} />
                  )}
                  {onEdit && (
                    <TableActionButton label="Edit" compact={managerDashboardCompact} onClick={() => onEdit(row.id)} />
                  )}
                  {onReevaluate && row.needs_reevaluation && (
                    <TableActionButton
                      label="Reevaluate"
                      tone="attention"
                      compact={managerDashboardCompact}
                      onClick={() => onReevaluate(row.id)}
                    />
                  )}
                  {onDelete && (
                    <TableActionButton label="Delete" tone="danger" compact={managerDashboardCompact} onClick={() => onDelete(row.id)} />
                  )}
                </div>
              </td>
            )}
          </tr>
        ))}
      </tbody>
      </table>
    </div>
  );
}
