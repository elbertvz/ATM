---
template: Business Analyst - Requirements Gathering
version: 1.0
---

# Requirements Gathering Session: [Feature / Project Name]

**Date:** [YYYY-MM-DD]
**Time:** [HH:MM] - [HH:MM] [Timezone]
**Location:** [Video Call Link / Room]
**Facilitator:** [Business Analyst Name]
**Scribe:** [Name]

---

## Attendees

| Name | Role | Business Area |
| :--- | :--- | :--- |
| [Name] | [Subject Matter Expert / Product Owner / Stakeholder] | [Dept] |
| [Name] | [Business Analyst] | [BA Team] |
| [Name] | [Tech Lead / Developer] | [Engineering] |

---

## Objectives

1. [Elicit functional requirements for [feature/process]]
2. [Document current state and desired future state]
3. [Identify constraints, assumptions, and dependencies]

---

## Current State (As-Is)

**Process description:**
[Describe how the current process/system works. Who does what, when, and how.]

**Pain points:**
- [Manual step that causes errors or delays]
- [System X does not integrate with System Y]
- [Report takes too long to generate]

---

## Desired State (To-Be)

**Vision:**
[What should the process/system look like after the solution is delivered?]

**Expected benefits:**
- [Reduce processing time from 2 hours to 15 minutes]
- [Eliminate manual data entry errors]

---

## Functional Requirements

| ID | Requirement | Priority | Source | Notes |
| :--- | :--- | :--- | :--- | :--- |
| FR-01 | [The system shall allow users to upload CSV files] | Must Have | [Stakeholder A] | |
| FR-02 | [The system shall validate file format on upload] | Must Have | [BA] | |
| FR-03 | [Users shall receive email notification on completion] | Should Have | [Stakeholder B] | |

*Priority scale: Must Have / Should Have / Nice to Have / Out of Scope*

---

## Non-Functional Requirements

| ID | Requirement | Category |
| :--- | :--- | :--- |
| NFR-01 | [System response time < 2 seconds for 95% of requests] | Performance |
| NFR-02 | [Role-based access control for all sensitive data] | Security |
| NFR-03 | [Available 99.5% uptime during business hours] | Availability |

---

## Business Rules

- [BR-01: Orders above $10,000 require manager approval]
- [BR-02: Customers with overdue invoices cannot place new orders]

---

## Assumptions & Constraints

**Assumptions:**
- [Users will have a valid account in System X]
- [Data will be available in [format] from source system]

**Constraints:**
- [Solution must work within existing ERP system — no new software purchases]
- [Must comply with GDPR for EU customer data]

---

## Open Questions

| # | Question | Asked by | Owner | Status |
| :--- | :--- | :--- | :--- | :--- |
| 1 | [What happens if the upload fails midway?] | [BA] | [Tech Lead] | Open |
| 2 | [Is there a maximum file size limit?] | [BA] | [Stakeholder] | Open |

---

## Use Cases / User Stories Identified

- [As a finance manager, I want to export a monthly summary so I can review spending trends]
- [As an ops team member, I want to receive alerts when stock falls below threshold]

---

## Decisions Made

- **[Decision 1]:** [e.g., Scope limited to internal users only — customer portal excluded]

---

## Action Items

| Action | Owner | Due Date | Status |
| :--- | :--- | :--- | :--- |
| Send draft requirements document for review | [BA] | [Date] | Pending |
| Clarify open question #1 with Tech Lead | [BA] | [Date] | Pending |
| Get sign-off on business rules from SME | [BA] | [Date] | Pending |

---

## Next Session

- **Date:** [YYYY-MM-DD]
- **Topic:** [Requirements review / Prototype walkthrough]
