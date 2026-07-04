# DecisionForge Investigation Memo

**Proposal:** Migrate enterprise customers to the new billing engine

## Executive Summary
The investigation found that enterprise customer migration to the new billing engine cannot proceed because critical evidence about the new billing engine's readiness is entirely absent, and the investigation also lacks a post-mortem for the December incident that revealed enterprise dependencies on the Legacy Invoicing API.

## Decision
**Reject** (Confidence: 2%)

5 of 13 investigated document(s) directly support this decision (2%); drawn from 4 independent source categories across 6 of 7 enterprise categories explored; reduced by 2 unresolved contradictions in the evidence; reduced by 4 unresolved evidence gaps; further reduced because a governance, approval, or ownership gap was involved.

*Investigation status: The evaluator determined the collected evidence was sufficient to reach a decision.*

## Why
- A December incident (INC-224) caused enterprise invoice import failures, showing active customer dependencies that must be understood before any migration.
- JIRA-150 shows enterprise customers still need migration off the Legacy Invoicing API before another removal can even be considered.
- MEET-041 documents leadership awareness of a 'migration gap' and a new CTO sign-off requirement before any future Legacy Invoicing API removal.
- ADR-031 established a stricter removal playbook specifically because of the failed December attempt.
- No document exists describing the new billing engine's pilot status, migration progress, success rate, or technical blockers for enterprise customers.
- No post-mortem for the December incident was found, leaving the root cause and required safeguards undefined.
- The proposal to migrate enterprise customers to the new billing engine lacks any supporting evidence of the target system's readiness.

## Evidence Used
- ADR-014: Legacy Invoicing API Removal was rejected after December incident showed enterprise customers were still depending on it.
- INC-224: Removing the Legacy Invoicing API caused invoice import failures for two enterprise customers and triggered a David Miller escalation.
- JIRA-118: Remediation ticket for the Legacy Invoicing API rollback and customer communication cleanup.
- JIRA-150: Tracking ticket for enterprise accounts that still need to migrate off the Legacy Invoicing API before another removal can be considered.
- ADR-031: Formalized a stricter removal playbook for the Legacy Invoicing API after the rejected ADR-014 and December rollback.
- MEET-041: Leadership reviewed the new CTO sign-off requirement and the migration gap before any future Legacy Invoicing API removal.
- Evidence gaps: No document exists describing the new billing engine's current readiness — no pilot status, migration progress, success rate, or known technical blockers.
- Evidence gaps: No incident report or post-mortem for the December Legacy Invoicing API incident was found.

## Missing Information
- Post-mortem for the December Legacy Invoicing API incident (INC-224) that documents root cause and required safeguards.
- Document describing the new billing engine's current readiness — pilot status, migration progress, success rate, or known technical blockers for enterprise customers.
- Confirmation that enterprise customers tracked in JIRA-150 have been successfully migrated off the Legacy Invoicing API.
- Evidence of CTO sign-off as required by MEET-041 before proceeding with any Legacy Invoicing API removal.

## Business Risks
- Proceeding with enterprise migration to the new billing engine without knowing its readiness status risks repeating INC-224 — customer-impacting failures from premature removal of dependent infrastructure.
- JIRA-150 shows enterprise customers are still on the Legacy Invoicing API, so migrating them to a new system without completing the existing migration tracker risks duplicate migration efforts or customer confusion.
- MEET-041 identified a migration gap and mandated CTO sign-off; proceeding without evidence of either violates the new governance requirements and risks leadership escalation.
- Without the post-mortem for INC-224, the specific failure modes that caused enterprise invoice import failures are unknown, making it impossible to implement safeguards in the new billing engine migration.

## Recommended Actions
Because the evidence explicitly confirms no document exists describing the new billing engine's readiness (pilot status, migration progress, success rate, or technical blockers), and because INC-224 demonstrated that enterprise customers have active dependencies on the Legacy Invoicing API that caused a recent outage, we recommend rejecting this proposal until (1) a post-mortem for INC-224 is produced to document root causes, (2) a readiness document for the new billing engine is created, (3) JIRA-150 confirms enterprise customers have successfully migrated off the Legacy Invoicing API, and (4) CTO sign-off as required by MEET-041 is obtained.

- File a ticket to produce the post-mortem for INC-224 documenting root cause and required safeguards before any future Legacy Invoicing API removal.
- Create a new billing engine readiness document (pilot status, migration progress, success rate, known technical blockers) as referenced in the evidence gaps.
- Update JIRA-150 with current enterprise tenant migration completion status before any proposal to migrate to the new billing engine is reconsidered.
- Obtain CTO sign-off as required by MEET-041 and document it in the proposal record before scheduling any deprecation of the Legacy Invoicing API.

## Sources
- **INC-224** (incidents) — Legacy Invoicing API Removal Broke Enterprise Imports
- **JIRA-150** (jira_history) — Enterprise Tenant Migration Tracker — Legacy Invoicing API
- **MEET-041** (meetings) — Legacy Invoicing API Governance Review
- **ADR-031** (architecture_decisions) — Legacy Invoicing API Removal Playbook Update (Post-Incident)
- **ADR-014** (architecture_decisions) — Legacy Invoicing API Removal (Rejected)
