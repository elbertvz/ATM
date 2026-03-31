---
template: DevOps - Change & Deployment Review
version: 1.0
---

# Change & Deployment Review: [Service / Release Name]

**Date:** [YYYY-MM-DD]
**Time:** [HH:MM] - [HH:MM] [Timezone]
**Location:** [Video Call Link / Room]
**Facilitator:** [Name]
**Scribe:** [Name]

---

## Attendees

| Name | Role |
| :--- | :--- |
| [Name] | [Release Manager / SRE / Dev Lead / QA] |

---

## Change Summary

| Field | Detail |
| :--- | :--- |
| **Change ID** | [CHG-XXXX] |
| **Release version** | [v1.2.3] |
| **Target environment** | [Staging / Production] |
| **Deployment window** | [YYYY-MM-DD HH:MM - HH:MM UTC] |
| **Deployment method** | [Blue-green / Canary / Rolling / Direct] |
| **Change type** | [Feature / Hotfix / Config / Infrastructure] |

---

## Scope of Change

- [Service A: update dependency X to v2.0]
- [Service B: new environment variable Y added]
- [Infrastructure: scale autoscaling group min from 2 to 4]

---

## Pre-Deployment Checklist

- [ ] All tests passing in CI/CD pipeline
- [ ] Feature flags configured correctly
- [ ] Database migrations reviewed and tested
- [ ] Rollback plan documented and tested
- [ ] Monitoring dashboards ready
- [ ] On-call engineer notified
- [ ] Stakeholders notified of maintenance window

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
| :--- | :--- | :--- | :--- |
| [Database migration failure] | Low | High | [Tested on staging, backup taken] |
| [Increased latency post-deploy] | Medium | Medium | [Traffic canary at 10% first] |

---

## Deployment Execution Notes

[Notes taken during the deployment window — steps executed, observations, deviations from plan.]

---

## Post-Deployment Validation

- [ ] Health checks passing
- [ ] Key metrics stable (error rate, latency, throughput)
- [ ] Smoke tests executed
- [ ] Logs reviewed for anomalies
- [ ] Stakeholders notified of completion

**Outcome:** [Successful / Rolled back / Partially deployed]

---

## Issues Encountered

| Issue | Resolution | Follow-up Needed |
| :--- | :--- | :--- |
| [Description] | [How resolved] | [Yes / No] |

---

## Action Items

| Action | Owner | Due Date | Status |
| :--- | :--- | :--- | :--- |
| [Update runbook for step X] | [Name] | [Date] | Pending |

---

## Notes

[Additional context, decisions made during the call, links to PRs/pipelines.]
