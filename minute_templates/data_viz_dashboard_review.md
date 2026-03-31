---
template: Data Visualization - Dashboard Design Review
version: 1.0
---

# Dashboard Design Review: [Dashboard / Report Name]

**Date:** [YYYY-MM-DD]
**Time:** [HH:MM] - [HH:MM] [Timezone]
**Location:** [Video Call Link / Room]
**Facilitator:** [Name]
**Scribe:** [Name]

---

## Attendees

| Name | Role |
| :--- | :--- |
| [Name] | [BI Developer / Data Analyst / Product Owner / Stakeholder] |

---

## Objectives

1. [Review current dashboard design and KPI coverage]
2. [Gather feedback from stakeholders]
3. [Align on data sources and refresh cadence]

---

## Dashboard Overview

| Field | Detail |
| :--- | :--- |
| **Dashboard name** | [Name] |
| **Tool / Platform** | [Power BI / Tableau / Looker / Metabase / Grafana] |
| **Primary audience** | [Executives / Operations / Data Team / Customers] |
| **Refresh cadence** | [Real-time / Hourly / Daily] |
| **Data sources** | [Snowflake / BigQuery / PostgreSQL / API] |

---

## KPIs & Metrics Covered

| Metric | Definition | Data Source | Current Status |
| :--- | :--- | :--- | :--- |
| [Revenue MTD] | [Sum of orders this month] | [orders_fact] | Live |
| [Churn rate] | [Cancelled / Total users] | [users_dim] | In progress |

---

## Design Feedback

### What Works Well

- [Layout is clean and filters are intuitive]
- [Color coding correctly highlights thresholds]

### Issues / Change Requests

| Item | Requested by | Priority | Notes |
| :--- | :--- | :--- | :--- |
| [Add YoY comparison to revenue chart] | [Stakeholder A] | High | [Needs prior-year data in source] |
| [Rename "User Count" to "Active Users"] | [Product Owner] | Low | |

---

## Data Quality & Accuracy

- [Revenue total matches source system as of last reconciliation: [date]]
- [Known discrepancy: [description] — root cause under investigation]

---

## Access & Distribution

- [Current access: [team/group]]
- [Distribution method: [embedded link / email subscription / PDF export]]
- [Pending access requests: [Name / Team]]

---

## Decisions Made

- **[Decision 1]:** [e.g., Add drill-through from summary to transaction detail]
- **[Decision 2]:** [e.g., Archive deprecated sales dashboard by [date]]

---

## Action Items

| Action | Owner | Due Date | Status |
| :--- | :--- | :--- | :--- |
| Add YoY calculation to revenue visual | [Name] | [Date] | Pending |
| Validate churn metric against CRM | [Name] | [Date] | Pending |
| Update data source to include [field] | [Name] | [Date] | Pending |

---

## Next Review

- **Date:** [YYYY-MM-DD]
- **Pending topics:** [Topic A, Topic B]
