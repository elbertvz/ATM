---
template: Software Developer - Sprint Planning
version: 1.0
---

# Sprint Planning: Sprint [#] — [Sprint Goal]

**Date:** [YYYY-MM-DD]
**Time:** [HH:MM] - [HH:MM] [Timezone]
**Location:** [Video Call Link / Room]
**Facilitator:** [Scrum Master / Tech Lead]
**Scribe:** [Name]
**Sprint:** [Sprint #] | [Start Date] → [End Date]

---

## Attendees

| Name | Role |
| :--- | :--- |
| [Name] | [Scrum Master / Product Owner / Developer / QA] |

---

## Sprint Goal

> [One sentence describing what value this sprint delivers — e.g., "Users can authenticate via OAuth and manage their profile."]

---

## Velocity & Capacity

| Metric | Value |
| :--- | :--- |
| Team velocity (last sprint) | [X story points] |
| Team velocity (3-sprint avg) | [X story points] |
| Available capacity this sprint | [X story points] |
| Committed this sprint | [X story points] |

**Capacity notes:** [Any absences, holidays, partial availability.]

---

## Sprint Backlog

| Ticket | Title | Type | Story Points | Assignee | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [JIRA-101] | [Implement OAuth login] | Feature | [5] | [Dev A] | |
| [JIRA-102] | [Add profile edit endpoint] | Feature | [3] | [Dev B] | |
| [JIRA-103] | [Fix null pointer in payment service] | Bug | [2] | [Dev A] | Carryover |
| [JIRA-104] | [Write integration tests for auth] | Task | [3] | [Dev C] | |

**Total committed:** [X] story points

---

## Definition of Done

- [ ] Code reviewed and approved by at least 1 peer
- [ ] Unit tests written and passing (coverage >= [X]%)
- [ ] Integration tests passing in CI
- [ ] No new high/critical security vulnerabilities
- [ ] Feature flagged if incomplete at sprint end
- [ ] Documentation updated if API changed
- [ ] Deployed to staging

---

## Technical Risks & Dependencies

| Risk / Dependency | Tickets Affected | Mitigation |
| :--- | :--- | :--- |
| [OAuth provider sandbox access pending] | JIRA-101 | [Request access now, mock fallback if delayed] |
| [Shared DB schema change in progress (Team Y)] | JIRA-102 | [Coordinate with Team Y, wait for migration to land] |

---

## Refinement Notes

- [JIRA-105 not ready — requirements unclear, moved to next sprint]
- [JIRA-106 split into two sub-tasks: backend and frontend]

---

## Decisions Made

- **[Decision 1]:** [e.g., JIRA-103 carryover accepted — not re-estimated]
- **[Decision 2]:** [e.g., Sprint demo scheduled for [date] at [time]]

---

## Action Items

| Action | Owner | Due Date | Status |
| :--- | :--- | :--- | :--- |
| Request OAuth sandbox credentials | [Dev A] | [Date] | Pending |
| Create sub-tasks for JIRA-106 | [Dev B] | [Date] | Pending |
| Update sprint board in JIRA | [Scrum Master] | [Date] | Pending |

---

## Next Ceremonies

| Event | Date | Time |
| :--- | :--- | :--- |
| Daily standup | Every day | [HH:MM] |
| Sprint review / demo | [Date] | [HH:MM] |
| Sprint retrospective | [Date] | [HH:MM] |
| Next sprint planning | [Date] | [HH:MM] |
