---
template: Software Developer - Technical Design Review
version: 1.0
---

# Technical Design Review: [Feature / Component Name]

**Date:** [YYYY-MM-DD]
**Time:** [HH:MM] - [HH:MM] [Timezone]
**Location:** [Video Call Link / Room]
**Facilitator:** [Tech Lead / Architect]
**Scribe:** [Name]

---

## Attendees

| Name | Role |
| :--- | :--- |
| [Name] | [Architect / Tech Lead / Senior Dev / Reviewer] |

---

## Objectives

1. [Review proposed technical approach for [feature/component]]
2. [Identify risks, edge cases, and concerns]
3. [Reach consensus and approve or request revisions]

---

## Background & Problem Statement

[Why is this being built? What problem does it solve? Link to ticket/RFC/requirements.]

- **Ticket / RFC:** [JIRA-XXX / RFC-XX]
- **Requirements doc:** [Link]

---

## Proposed Design

**Summary:**
[High-level description of the approach — 2-5 sentences.]

**Architecture / Flow:**
[Describe or reference a diagram. Include components involved, data flow, APIs, storage.]

```
[Client] --> [API Gateway] --> [Auth Service]
                          --> [Order Service] --> [PostgreSQL]
                                              --> [Message Queue] --> [Notification Service]
```

**Key technical decisions:**

| Decision | Option Chosen | Alternatives Considered | Reason |
| :--- | :--- | :--- | :--- |
| [Storage] | [PostgreSQL] | [MongoDB, DynamoDB] | [Relational model fits, team expertise] |
| [Async pattern] | [Message Queue (RabbitMQ)] | [Direct HTTP call, gRPC] | [Decoupling, retry support] |

---

## API Design (if applicable)

| Endpoint | Method | Request | Response | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `/api/orders` | POST | `{item_id, qty}` | `{order_id, status}` | Requires auth |
| `/api/orders/{id}` | GET | — | `{order details}` | |

---

## Data Model (if applicable)

```
Table: orders
  id          UUID        PK
  customer_id UUID        FK → customers.id
  status      ENUM        ('pending', 'confirmed', 'shipped')
  created_at  TIMESTAMP
  total       DECIMAL
```

---

## Security Considerations

- [Authentication: JWT bearer token required on all endpoints]
- [Authorization: users can only access their own orders]
- [Input validation: order quantity must be positive integer]
- [Rate limiting: applied at API Gateway level]

---

## Performance & Scalability

- [Expected volume: X requests/second peak]
- [Database indexes: add index on `customer_id` and `status`]
- [Caching strategy: [None / Redis cache for product catalog]]

---

## Testing Strategy

- [Unit tests: service layer, repository layer]
- [Integration tests: full request/response with test database]
- [Load tests: simulate peak traffic before go-live]

---

## Concerns & Open Questions

| # | Concern / Question | Raised by | Status |
| :--- | :--- | :--- | :--- |
| 1 | [Will queue depth cause delays during peak hours?] | [Dev A] | Open |
| 2 | [Should we version the API from the start?] | [Architect] | Decided: Yes — /v1 prefix] |

---

## Decisions Made

- **[Decision 1]:** [e.g., Use PostgreSQL — no document store needed at current scale]
- **[Decision 2]:** [e.g., API versioning with /v1 prefix adopted as standard]
- **Review outcome:** [Approved / Approved with changes / Rework required]

---

## Action Items

| Action | Owner | Due Date | Status |
| :--- | :--- | :--- | :--- |
| Update RFC with agreed decisions | [Author] | [Date] | Pending |
| Create DB migration script | [Dev A] | [Date] | Pending |
| Add API contract to Swagger/OpenAPI | [Dev B] | [Date] | Pending |

---

## Next Steps

- [Development starts: [Date]]
- [Re-review if scope changes significantly]
