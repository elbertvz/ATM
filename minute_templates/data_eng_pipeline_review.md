---
template: Data Engineering - Pipeline Review
version: 1.0
---

# Data Pipeline Review: [Pipeline / Project Name]

**Date:** [YYYY-MM-DD]
**Time:** [HH:MM] - [HH:MM] [Timezone]
**Location:** [Video Call Link / Room]
**Facilitator:** [Name]
**Scribe:** [Name]

---

## Attendees

| Name | Role |
| :--- | :--- |
| [Name] | [Data Engineer / Data Architect / Analyst / Stakeholder] |

---

## Objectives

1. [Review pipeline status and SLA adherence]
2. [Discuss data quality issues or schema changes]
3. [Align on upcoming work / backlog priorities]

---

## Pipeline Overview

| Pipeline | Source | Destination | Schedule | SLA |
| :--- | :--- | :--- | :--- | :--- |
| [Pipeline A] | [S3 / API / DB] | [Snowflake / BQ / Delta] | [Daily 02:00 UTC] | [< 4h] |
| [Pipeline B] | [...] | [...] | [...] | [...] |

---

## Status Report

### Completed Since Last Review

- [Pipeline X: migrated to Spark 3.4, runtime reduced 30%]
- [Added dbt model for dimension table Y]

### In Progress

- [Pipeline Z: schema change in source — impact analysis underway]
- [Backfill job for 2024-Q1 data — 60% complete]

### Blocked / At Risk

- [Pipeline W blocked by missing access to source DB — ticket JIRA-123]

---

## Data Quality Review

| Dataset | Issue | Severity | Status |
| :--- | :--- | :--- | :--- |
| [orders_fact] | [Null values in customer_id (2%)  ] | High | Investigating |
| [events_raw] | [Duplicate event_ids on 2026-03-28] | Medium | Fixed |

---

## Schema / Dependency Changes

- [Table X: column `amount` type changed from INT to DECIMAL — downstream impact: models A, B, C]
- [API Y: response field renamed, ingestion job updated]

---

## Infrastructure & Performance

- [Current storage usage: X TB — projected growth: Y GB/week]
- [Job runtimes trending up — root cause: [reason]]
- [Cost highlights: [$X] Snowflake credits this period]

---

## Decisions Made

- **[Decision 1]:** [e.g., Adopt dbt incremental strategy for table X going forward]
- **[Decision 2]:** [e.g., Deprecate legacy CSV ingestion pipeline by [date]]

---

## Action Items

| Action | Owner | Due Date | Status |
| :--- | :--- | :--- | :--- |
| Fix null handling in [pipeline] | [Name] | [Date] | Pending |
| Update data catalog for [dataset] | [Name] | [Date] | Pending |
| Create alert for SLA breach on [pipeline] | [Name] | [Date] | Pending |

---

## Next Review

- **Date:** [YYYY-MM-DD]
- **Pending topics:** [Topic A, Topic B]
