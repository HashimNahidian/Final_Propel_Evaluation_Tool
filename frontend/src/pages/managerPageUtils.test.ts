import test from "node:test";
import assert from "node:assert/strict";

import type { EvaluationSummary } from "../types.ts";
import {
  firstMondayOfMonth,
  getInstructorPerformanceData,
  getMonthlyVolumeData,
  lastSundayOfMonth,
} from "./managerPageUtils.ts";

function makeEvaluation(
  id: number,
  instructorName: string,
  createdAt: string,
): EvaluationSummary {
  return {
    id,
    instructor_id: id,
    instructor_name: instructorName,
    supervisor_id: 100 + id,
    supervisor_name: `Supervisor ${id}`,
    level_id: 1,
    level_name: "Level 1",
    skill_id: 1,
    skill_name: "Freestyle",
    scheduled_evaluation_id: null,
    duration_seconds: 300,
    final_grade: 4,
    needs_reevaluation: false,
    instructor_acknowledged_at: null,
    created_at: createdAt,
    updated_at: createdAt,
  };
}

test("getInstructorPerformanceData limits the results to the 5 most recently reviewed instructors", () => {
  const evaluations: EvaluationSummary[] = [
    makeEvaluation(1, "Instructor 1", "2026-03-01T10:00:00Z"),
    makeEvaluation(2, "Instructor 2", "2026-03-02T10:00:00Z"),
    makeEvaluation(3, "Instructor 3", "2026-03-03T10:00:00Z"),
    makeEvaluation(4, "Instructor 4", "2026-03-04T10:00:00Z"),
    makeEvaluation(5, "Instructor 5", "2026-03-05T10:00:00Z"),
    makeEvaluation(6, "Instructor 6", "2026-03-06T10:00:00Z"),
  ];

  const result = getInstructorPerformanceData(evaluations);

  assert.equal(result.length, 5);
  assert.deepEqual(
    result.map((entry) => entry.label),
    ["Instructor 6", "Instructor 5", "Instructor 4", "Instructor 3", "Instructor 2"],
  );
});

test("getInstructorPerformanceData ranks instructors by their latest evaluation date", () => {
  const evaluations: EvaluationSummary[] = [
    makeEvaluation(1, "Taylor", "2026-03-01T10:00:00Z"),
    makeEvaluation(2, "Morgan", "2026-03-04T10:00:00Z"),
    makeEvaluation(3, "Taylor", "2026-03-07T10:00:00Z"),
    makeEvaluation(4, "Avery", "2026-03-05T10:00:00Z"),
  ];

  const result = getInstructorPerformanceData(evaluations);

  assert.equal(result[0]?.label, "Taylor");
  assert.deepEqual(
    result.map((entry) => entry.label),
    ["Taylor", "Avery", "Morgan"],
  );
  assert.equal(result[0]?.value, 2);
});

test("monthly helpers return first Monday and last Sunday boundaries", () => {
  const monthStart = firstMondayOfMonth(2026, 2);
  const monthEnd = lastSundayOfMonth(2026, 2);

  assert.equal(monthStart.getFullYear(), 2026);
  assert.equal(monthStart.getMonth(), 2);
  assert.equal(monthStart.getDate(), 2);
  assert.equal(monthStart.getDay(), 1);
  assert.equal(monthStart.getHours(), 0);
  assert.equal(monthStart.getMinutes(), 0);

  assert.equal(monthEnd.getFullYear(), 2026);
  assert.equal(monthEnd.getMonth(), 2);
  assert.equal(monthEnd.getDate(), 29);
  assert.equal(monthEnd.getDay(), 0);
  assert.equal(monthEnd.getHours(), 23);
  assert.equal(monthEnd.getMinutes(), 59);
});

test("getMonthlyVolumeData returns exactly 6 rolling buckets and respects monthly boundaries", () => {
  const evaluations: EvaluationSummary[] = [
    makeEvaluation(1, "Coach A", "2025-10-06T12:00:00Z"),
    makeEvaluation(2, "Coach B", "2025-11-03T12:00:00Z"),
    makeEvaluation(3, "Coach C", "2025-12-01T12:00:00Z"),
    makeEvaluation(4, "Coach D", "2026-01-05T12:00:00Z"),
    makeEvaluation(5, "Coach E", "2026-02-01T12:00:00Z"),
    makeEvaluation(6, "Coach F", "2026-03-02T12:00:00Z"),
    makeEvaluation(7, "Excluded Early", "2026-03-01T12:00:00Z"),
    makeEvaluation(8, "Excluded Late", "2026-03-31T12:00:00Z"),
  ];

  const result = getMonthlyVolumeData(evaluations, new Date("2026-03-21T12:00:00Z"));

  assert.equal(result.length, 6);
  assert.deepEqual(
    result.map((entry) => entry.label),
    ["Mar 26", "Feb 26", "Jan 26", "Dec 25", "Nov 25", "Oct 25"],
  );
  assert.deepEqual(
    result.map((entry) => entry.value),
    [1, 0, 1, 1, 1, 1],
  );
});
