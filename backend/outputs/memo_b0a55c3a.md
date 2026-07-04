# DecisionForge Investigation Memo

**Proposal:** Deprecate the Legacy Invoicing API

## Executive Summary
The proposal to deprecate the Legacy Invoicing API cannot be approved based on current evidence: the required CTO written sign-off (POL-19) was not obtained, a documented migration gap (MEET-041) remains unresolved, and the stricter removal playbook formalized in ADR-031 was not demonstrated to have been followed.

## Decision
**Reject** (Confidence: 21%)

8 of 9 investigated document(s) directly support this decision (21%); drawn from 6 independent source categories across 6 of 7 enterprise categories explored; reduced by 2 unresolved contradictions in the evidence; reduced by 5 unresolved evidence gaps; further reduced because a governance, approval, or ownership gap was involved.

*Investigation status: The evaluator determined the collected evidence was sufficient to reach a decision.*

## Why
- POL-19 explicitly requires written sign-off from the CTO before re-attempting Legacy Invoicing API removal — no such approval is documented in the evidence.
- MEET-041 explicitly references a 'migration gap' that must be addressed before any future removal, but no evidence shows this gap has been closed.
- ADR-014 was previously rejected due to enterprise customer dependencies on the Legacy API, and no evidence confirms those dependencies have been resolved.
- CF-102 shows Northstar Logistics is still an active enterprise customer requiring advance notice, indicating continued reliance on the Legacy API.
- The proposal does not demonstrate compliance with the stricter removal playbook formalized in ADR-031, which was created specifically to prevent recurrence of the December incident.

## Evidence Used
- POL-19 mandates written CTO sign-off as a prerequisite for any Legacy Invoicing API removal attempt.
- MEET-041 records leadership explicitly acknowledging a 'migration gap' before any future removal could proceed.
- ADR-014 documents that a prior removal attempt was rejected after the December incident revealed enterprise customer dependencies.
- CF-102 documents Northstar Logistics requesting advance notice for any future invoicing changes, indicating they remain an active user of the Legacy API.
- ADR-031 formalized a stricter removal playbook after the rejected ADR-014 and December rollback, but no evidence shows this playbook was executed for the current proposal.
- SLACK-045 and JIRA-119 document the December 9 rollback incident in real time, confirming customer impact from the previous removal attempt.

## Missing Information
- No evidence of CTO written sign-off required by POL-19 for this specific deprecation proposal.
- No evidence that the migration gap identified in MEET-041 has been addressed or resolved.
- No evidence that enterprise customers (particularly Northstar Logistics per CF-102) have completed migration off the Legacy Invoicing API.
- No evidence that the stricter removal playbook formalized in ADR-031 was followed for this proposal.
- No evidence of a formal rollout plan as required by POL-03 for APIs with active enterprise integrations.

## Business Risks
- Repeating the removal before resolving the documented migration gap (MEET-041) risks another customer-impacting outage similar to the December incident (SLACK-045, JIRA-119).
- Deprecating without CTO sign-off violates POL-19, exposing the organization to compliance and governance risk.
- Deprecating without confirming enterprise customer migration could trigger contract violations or SLA breaches with active customers like Northstar Logistics (CF-102).
- Proceeding without the stricter playbook (ADR-031) increases the probability of repeating the same governance failures that led to the December rollback.

## Recommended Actions
Reject the current proposal pending resolution of documented prerequisites. POL-19 requires written CTO sign-off before any deprecation attempt, and MEET-041 confirms a migration gap that must be addressed first — neither requirement is demonstrated in the evidence. The organization should not re-attempt deprecation until CTO sign-off is obtained, the migration gap is formally closed with documented evidence of customer migration completion, and the stricter playbook from ADR-031 is demonstrably followed. This protects the organization from repeating the customer-impacting December incident (SLACK-045, JIRA-119) that led to the original ADR-014 rejection.

- Obtain written CTO sign-off as required by POL-19 before scheduling any deprecation activity, and document this approval in the proposal record.
- Update the proposal with documented evidence that enterprise customers (starting with Northstar Logistics per CF-102) have completed migration off the Legacy Invoicing API, closing the migration gap identified in MEET-041.
- Demonstrate compliance with the stricter removal playbook formalized in ADR-031 by documenting completion of each playbook step (notification, migration verification, rollback readiness) before resubmitting.
- Prepare and attach a formal rollout plan as required by POL-03, including customer notification timeline, migration checkpoints, and rollback procedure for the Legacy Invoicing API deprecation.

## Sources
- **POL-19** (policies) — Executive Sign-Off Required Before Re-Attempting Legacy Invoicing API Removal
- **MEET-041** (meetings) — Legacy Invoicing API Governance Review
- **ADR-014** (architecture_decisions) — Legacy Invoicing API Removal (Rejected)
- **ADR-031** (architecture_decisions) — Legacy Invoicing API Removal Playbook Update (Post-Incident)
- **CF-102** (customer_feedback) — Northstar Logistics Requests Advance Notice Before Any Future Invoicing Changes
- **SLACK-045** (slack) — Legacy Invoicing API Down — Live Incident Thread
- **JIRA-119** (jira_history) — Emergency Rollback Execution — Legacy Invoicing API
- **POL-03** (policies) — External API Deprecation Notice Policy
