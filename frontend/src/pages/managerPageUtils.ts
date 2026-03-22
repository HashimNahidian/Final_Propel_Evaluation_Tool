import type { EvaluationSummary } from "../types";

type InstructorPerformanceDatum = {
  label: string;
  value: number;
  color: string;
};

type MonthlyVolumeDatum = {
  label: string;
  value: number;
  color: string;
};

export function getInstructorPerformanceData(
  evaluations: EvaluationSummary[],
  limit = 5,
): InstructorPerformanceDatum[] {
  const instructors = new Map<string, { count: number; latestReviewedAt: number }>();

  for (const evaluation of evaluations) {
    const reviewedAt = new Date(evaluation.created_at).getTime();
    const existing = instructors.get(evaluation.instructor_name);

    if (existing) {
      existing.count += 1;
      existing.latestReviewedAt = Math.max(existing.latestReviewedAt, reviewedAt);
      continue;
    }

    instructors.set(evaluation.instructor_name, {
      count: 1,
      latestReviewedAt: reviewedAt,
    });
  }

  return Array.from(instructors.entries())
    .sort((a, b) => {
      const reviewedAtDiff = b[1].latestReviewedAt - a[1].latestReviewedAt;
      if (reviewedAtDiff !== 0) return reviewedAtDiff;
      return a[0].localeCompare(b[0]);
    })
    .slice(0, limit)
    .map(([label, metrics]) => ({
      label,
      value: metrics.count,
      color: "#0077b6",
    }));
}

export function monthLabel(date: Date): string {
  return date.toLocaleDateString("en-US", { month: "short", year: "2-digit" });
}

export function firstMondayOfMonth(year: number, monthIndex: number): Date {
  const date = new Date(year, monthIndex, 1);
  const offsetToMonday = (8 - date.getDay()) % 7;
  date.setDate(date.getDate() + offsetToMonday);
  date.setHours(0, 0, 0, 0);
  return date;
}

export function lastSundayOfMonth(year: number, monthIndex: number): Date {
  const date = new Date(year, monthIndex + 1, 0);
  date.setDate(date.getDate() - date.getDay());
  date.setHours(23, 59, 59, 999);
  return date;
}

export function getRollingMonthStarts(referenceDate = new Date(), count = 6): Date[] {
  return Array.from({ length: count }, (_, index) => {
    const monthOffset = count - index - 1;
    return new Date(referenceDate.getFullYear(), referenceDate.getMonth() - monthOffset, 1);
  });
}

export function getMonthlyVolumeData(
  evaluations: EvaluationSummary[],
  referenceDate = new Date(),
  count = 6,
): MonthlyVolumeDatum[] {
  const monthStarts = getRollingMonthStarts(referenceDate, count).reverse();

  return monthStarts.map((monthStart) => {
    const year = monthStart.getFullYear();
    const monthIndex = monthStart.getMonth();
    const windowStart = firstMondayOfMonth(year, monthIndex);
    const windowEnd = lastSundayOfMonth(year, monthIndex);

    const value = evaluations.reduce((total, evaluation) => {
      const createdAt = new Date(evaluation.created_at);
      const isInMonth =
        createdAt.getFullYear() === year &&
        createdAt.getMonth() === monthIndex;

      if (!isInMonth || createdAt < windowStart || createdAt > windowEnd) {
        return total;
      }

      return total + 1;
    }, 0);

    return {
      label: monthLabel(monthStart),
      value,
      color: "#0f9b8e",
    };
  });
}
