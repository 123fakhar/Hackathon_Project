# DecisionForge Investigation Memo

**Proposal:** Deprecate the Legacy Invoicing API

## Executive Summary
The investigation found that the proposal cannot be approved because required preconditions from established policy have not been met: CTO written sign-off per POL-19 was not found, enterprise migration completion per JIRA-150 is not documented, and affected enterprise customers have not confirmed acceptance of deprecation risk.

## Decision
**Reject** (Confidence: 42%)

7 of 8 investigated document(s) directly support this decision (42%); drawn from 6 independent source categories across 6 of 7 enterprise categories explored; reduced by 1 unresolved contradiction in the evidence; reduced by 3 unresolved evidence gaps; further reduced because a governance, approval, or ownership gap was involved; reduced because the investigation stopped before the evaluator judged the evidence fully sufficient.

*Investigation status: Stopped after reaching the maximum number of investigation steps.*

## Why
- POL-19 explicitly requires written sign-off from the CTO before any future Legacy Invoicing API removal or deprecation attempt, and no evidence of this approval was found.
- JIRA-150 tracks enterprise tenants still needing migration off the Legacy Invoicing API, indicating the migration gap identified in MEET-041 has not been resolved.
- INC-224 documented that the previous removal attempt broke invoice imports for two enterprise customers, demonstrating customer impact when deprecation proceeds without full migration.
- ADR-014 was rejected after the December incident showed enterprise customers were still dependent on the Legacy API, and no evidence shows those customer dependencies are now resolved.
- MEET-041 recorded that leadership reviewed the 'migration gap' before any future removal, implying it must be addressed first — evidence does not show this gap is closed.

## Evidence Used
- POL-19 states: 'Any future attempt to deprecate or remove the Legacy Invoicing API now requires written sign-off from the CTO, not just the Platform Lead.'
- JIRA-150 is an active tracking ticket for 'Enterprise Tenant Migration Tracker — Legacy Invoicing API,' showing migration is still in progress.
- INC-224 documents that removing the Legacy Invoicing API 'caused invoice import failures for two enterprise customers and triggered a David Miller escalation.'
- ADR-014 was rejected — the architecture review board decided against removal after the December incident showed customer dependencies.
- MEET-041 records that leadership reviewed 'the new CTO sign-off requirement and the migration gap before any future Legacy Invoicing API removal.'
- SLACK-045 and JIRA-118 confirm the December rollback and remediation work from the failed removal attempt.

## Missing Information
- No CTO written sign-off per POL-19 requirement was found in the investigation.
- No documented communication or sign-off from enterprise customers acknowledging and accepting deprecation risk.
- No evidence that the enterprise migration gap tracked in JIRA-150 has been fully resolved.

## Business Risks
- Repeating removal or deprecation before enterprise migrations tracked in JIRA-150 are complete risks another customer-impacting incident like INC-224, where two enterprise customers lost invoice import functionality.
- Proceeding without CTO written sign-off per POL-19 would violate the governance policy established after the December rollback and could face escalation or audit findings.
- Deprecating the API while affected enterprise customers (INC-224) have not confirmed migration completion exposes those customers to service disruption and potential contractual SLA issues.

## Recommended Actions
Reject this proposal and do not schedule deprecation until three conditions are demonstrably met: (1) written CTO sign-off per POL-19 is obtained and documented, (2) JIRA-150 is updated to show all enterprise tenant migrations are complete, and (3) affected enterprise customers from INC-224 have confirmed migration and acknowledged deprecation risk in writing. The evidence shows the December incident occurred precisely because these steps were skipped — we should not repeat that pattern.

- Obtain written sign-off from the CTO as required by POL-19 and attach it to the deprecation ticket before any scheduling occurs.
- Update JIRA-150 with current enterprise migration completion status for all tracked accounts and close or escalate any remaining open migrations.
- Contact the two enterprise customers affected by INC-224 to confirm they have fully migrated off the Legacy Invoicing API and document their written acceptance of deprecation risk before proceeding.

## Sources
- **POL-19** (policies) — Executive Sign-Off Required Before Re-Attempting Legacy Invoicing API Removal
- **JIRA-150** (jira_history) — Enterprise Tenant Migration Tracker — Legacy Invoicing API
- **INC-224** (incidents) — Legacy Invoicing API Removal Broke Enterprise Imports
- **ADR-014** (architecture_decisions) — Legacy Invoicing API Removal (Rejected)
- **MEET-041** (meetings) — Legacy Invoicing API Governance Review
- **JIRA-118** (jira_history) — Remediation for Legacy Invoicing API Rollback
- **SLACK-045** (slack) — Legacy Invoicing API Down — Live Incident Thread
