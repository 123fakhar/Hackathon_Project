# DecisionForge Investigation Memo

**Proposal:** Deprecate the Legacy Invoicing API

## Executive Summary
The proposal to deprecate the Legacy Invoicing API cannot be approved because critical policy requirements and evidence of readiness are absent — the prior removal attempt caused enterprise customer failures (INC-224), was formally rejected (ADR-014), and required CTO sign-off (POL-19) and customer migration evidence are both missing.

## Decision
**Reject** (Confidence: 89%)

8 of 9 investigated document(s) directly support this decision (89%); confidence is reduced by 5 unresolved evidence gaps.

*Investigation status: Stopped after reaching the maximum number of investigation steps.*

## Why
- A prior attempt to remove the Legacy Invoicing API caused invoice import failures for two enterprise customers and triggered a David Miller escalation (INC-224).
- The architecture review board formally rejected the removal plan after the December incident demonstrated enterprise customers were still dependent (ADR-014).
- POL-19 explicitly requires written CTO sign-off before any future Legacy Invoicing API removal or deprecation attempt — no such approval was found in the evidence.
- POL-03 requires notice, approval, and a rollout plan for any API with active enterprise integrations before removal — no evidence of this was provided.
- JIRA-150 shows enterprise accounts still need migration off the Legacy Invoicing API before another removal can be considered, but no evidence confirms those migrations are complete.
- ADR-031 formalized a stricter removal playbook after INC-224, including new CTO sign-off requirements, but the required sign-off and migration completion evidence are not present.
- No architectural decision or strategy document was found describing a migration path or replacement for the Legacy Invoicing API.
- No customer feedback was found from affected enterprise customers after INC-224 to confirm whether they have been migrated or still depend on the API.

## Evidence Used
- INC-224: Legacy Invoicing API Removal Broke Enterprise Imports — removal caused invoice import failures for two enterprise customers and triggered a David Miller escalation.
- ADR-014: Legacy Invoicing API Removal (Rejected) — plan rejected because enterprise customers were still depending on the API after December incident.
- ADR-031: Legacy Invoicing API Removal Playbook Update — architecture review board formalized stricter removal playbook after the rejected ADR-014 and December rollback.
- POL-19: Executive Sign-Off Required Before Re-Attempting Legacy Invoicing API Removal — requires written sign-off from the CTO, not just the Platform Lead.
- POL-03: External API Deprecation Notice Policy — requires notice, approval, and rollout plan before removal for APIs with active enterprise integrations.
- JIRA-150: Enterprise Tenant Migration Tracker — tracking ticket for enterprise accounts still needing migration off the Legacy Invoicing API before another removal can be considered.
- JIRA-118: Remediation for Legacy Invoicing API Rollback — remediation ticket for rollback and customer communication cleanup after INC-224.
- MEET-041: Legacy Invoicing API Governance Review — leadership reviewed the new CTO sign-off requirement and migration gap before any future attempt.

## Missing Information
- No written CTO sign-off approving the current deprecation proposal (required by POL-19).
- No evidence confirming whether enterprise customers affected by INC-224 have been migrated off the Legacy Invoicing API or still depend on it.
- No architectural decision or strategy document for Legacy Invoicing API migration or replacement.
- No customer feedback from affected enterprise customers after INC-224.
- No evidence of a rollout plan or migration completion as required by POL-03 for APIs with active enterprise integrations.

## Business Risks
- Repeating the removal before enterprise migrations are confirmed risks another customer-impacting outage like INC-224 for the same two enterprise customers.
- Proceeding without CTO sign-off as required by POL-19 exposes the organization to compliance and governance violations.
- Proceeding without a migration strategy or replacement for the Legacy Invoicing API risks leaving enterprise customers with no supported path forward, repeating the failure mode that caused ADR-014 rejection.
- Removing the API before migration evidence exists could trigger another David Miller escalation and additional customer remediation work.
- Absence of customer feedback after INC-224 means there is no documented confirmation that affected enterprise customers have resolved their dependencies and are ready for deprecation.

## Recommended Actions
Reject this proposal in its current form. The evidence demonstrates that a prior removal attempt was formally rejected (ADR-014) after causing enterprise customer failures (INC-224), and that CTO sign-off is now explicitly required by POL-19 — but no such approval was found. Additionally, JIRA-150 shows enterprise accounts still need migration, and no evidence confirms those migrations are complete or that affected customers have validated readiness. Before any future deprecation attempt is approved, the team must obtain written CTO sign-off (per POL-19), provide documented evidence that all enterprise migrations tracked in JIRA-150 are complete, and present a customer feedback summary confirming readiness.

- Do not proceed with deprecation: The proposal lacks CTO sign-off required by POL-19 — do not schedule any deprecation work until this is obtained.
- Obtain written CTO sign-off (POL-19): Escalate to the CTO with ADR-014, INC-224, and JIRA-150 evidence to request formal written approval before re-attempting.
- Review JIRA-150 status with Platform team: Confirm whether all tracked enterprise accounts have completed migration off the Legacy Invoicing API — document the completion evidence before proceeding.
- Gather and document customer feedback: Contact the two enterprise customers affected by INC-224 to confirm their current integration status and document their sign-off on readiness for deprecation.
- Create architectural decision document: Produce a strategy document for the migration or replacement path (e.g., replacement API, migration steps) — the absence of this was noted as an evidence gap.
- Update ADR-031 playbook compliance: If any future attempt proceeds, ensure the team follows the stricter removal playbook formalized in ADR-031, including all required approvals.

## Sources
- **INC-224** (incidents) — Legacy Invoicing API Removal Broke Enterprise Imports
- **ADR-014** (architecture_decisions) — Legacy Invoicing API Removal (Rejected)
- **ADR-031** (architecture_decisions) — Legacy Invoicing API Removal Playbook Update (Post-Incident)
- **POL-19** (policies) — Executive Sign-Off Required Before Re-Attempting Legacy Invoicing API Removal
- **POL-03** (policies) — External API Deprecation Notice Policy
- **JIRA-150** (jira_history) — Enterprise Tenant Migration Tracker — Legacy Invoicing API
- **JIRA-118** (jira_history) — Remediation for Legacy Invoicing API Rollback
- **MEET-041** (meetings) — Legacy Invoicing API Governance Review
