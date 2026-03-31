---
template: DevOps - Incident Postmortem
version: 1.0
---

# Incident Postmortem: [Incident Title / ID]

**Date:** [YYYY-MM-DD]
**Time:** [HH:MM] - [HH:MM] [Timezone]
**Location:** [Video Call Link / Room]
**Facilitator:** [Name]
**Scribe:** [Name]
**Severity:** [P1 / P2 / P3]

---

## Attendees

| Name | Role |
| :--- | :--- |
| [Name] | [Incident Commander / SRE / Dev / On-Call] |

---

## Incident Summary

| Field | Detail |
| :--- | :--- |
| **Incident ID** | [INC-XXXX] |
| **Start time** | [YYYY-MM-DD HH:MM UTC] |
| **End time** | [YYYY-MM-DD HH:MM UTC] |
| **Total duration** | [X hours Y minutes] |
| **Detection method** | [Alert / Customer report / Monitoring] |
| **Affected services** | [Service A, Service B] |
| **Customer impact** | [Description of user-facing impact] |

---

## Timeline

| Time (UTC) | Event |
| :--- | :--- |
| HH:MM | Incident triggered / alert fired |
| HH:MM | On-call engineer paged |
| HH:MM | Incident channel opened, investigation started |
| HH:MM | Root cause identified |
| HH:MM | Mitigation applied |
| HH:MM | Service restored / incident resolved |
| HH:MM | Postmortem opened |

---

## Root Cause Analysis

**Root cause:**
[Clear, concise description of the root cause.]

**Contributing factors:**
- [Factor 1 — e.g., missing alerting threshold]
- [Factor 2 — e.g., dependency not health-checked]

---

## Impact Assessment

- **Users affected:** [Estimated number or %]
- **SLA/SLO breach:** [Yes / No — specify if breached]
- **Data loss:** [Yes / No]
- **Revenue impact:** [If applicable]

---

## What Went Well

- [Detection was fast thanks to X alert]
- [Runbook existed and was accurate]

---

## What Went Wrong / Could Be Improved

- [Alert was too noisy, delayed real signal]
- [No runbook for this failure mode]

---

## Action Items

| Action | Owner | Due Date | Status |
| :--- | :--- | :--- | :--- |
| Add alert for [metric] | [Name] | [Date] | Pending |
| Update runbook for [scenario] | [Name] | [Date] | Pending |
| Add circuit breaker to [service] | [Name] | [Date] | Pending |

---

## Follow-up

- **Next review date:** [Date]
- **Linked tickets:** [JIRA / GitHub Issues]
