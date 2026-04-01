import type { AttendanceDerivedStatus } from "../types";

const LABELS: Record<AttendanceDerivedStatus, string> = {
  PRESENT: "Present",
  LATE: "Late",
  ABSENT: "Absent",
  NOT_SCHEDULED: "Not Scheduled",
};

export function AttendanceStatusBadge({ status }: { status: AttendanceDerivedStatus }) {
  return (
    <span className={`attendance-status-badge is-${status.toLowerCase().replace("_", "-")}`}>
      {LABELS[status]}
    </span>
  );
}
