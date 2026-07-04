import type { InvestigationResult } from '../types/investigation';

/**
 * Renders the same enterprise memo the backend can write to disk
 * (`backend/tools/memo_tool.py`), directly from the `InvestigationResult`
 * already delivered to the browser — so the memo is available and
 * downloadable immediately, without a round trip to fetch the artifact file.
 * Section order and fallback copy intentionally mirror `_render_memo` there.
 */
export function buildMemoMarkdown(result: InvestigationResult): string {
  const { proposal, decision, ticket } = result;
  const confidencePct = Math.round(decision.confidence <= 1 ? decision.confidence * 100 : decision.confidence);

  const docsById = new Map(result.steps.flatMap((step) => step.documents_found.map((doc) => [doc.id, doc] as const)));

  const sourceLines = decision.citations.length
    ? decision.citations
        .map((id) => {
          const doc = docsById.get(id);
          return doc ? `- **${doc.id}** (${doc.category}) \u2014 ${doc.title}` : `- **${id}**`;
        })
        .join('\n')
    : '- No documents were cited in support of this decision.';

  const recommendation = decision.recommendation?.trim();

  return [
    '# DecisionForge Investigation Memo',
    '',
    `**Proposal:** ${proposal}`,
    '',
    '## Executive Summary',
    decision.outcome,
    '',
    '## Decision',
    `**${decision.decision}** (Confidence: ${confidencePct}%)`,
    '',
    decision.confidence_explanation,
    '',
    `*Investigation status: ${decision.stop_reason}*`,
    '',
    '## Why',
    bullets(decision.reasoning, 'No specific reasoning was recorded.'),
    '',
    '## Evidence Used',
    bullets(decision.evidence_found, 'No supporting evidence was identified.'),
    '',
    '## Missing Information',
    bullets(decision.evidence_missing, 'No missing evidence was identified.'),
    '',
    '## Business Risks',
    bullets(decision.risks, 'No material risks beyond the gaps above were identified.'),
    '',
    '## Recommended Actions',
    ...(recommendation ? [recommendation, ''] : []),
    bullets(decision.recommended_actions, 'No further action recommended.'),
    '',
    '## Sources',
    sourceLines,
    '',
    `*Companion ticket: ${ticket.ticket_id} (${ticket.artifact})*`,
    '',
  ].join('\n');
}

export function memoFilename(result: InvestigationResult): string {
  return `memo_${result.ticket.ticket_id}.md`;
}

function bullets(items: string[], emptyMessage: string): string {
  if (items.length === 0) return `- ${emptyMessage}`;
  return items.map((item) => `- ${item}`).join('\n');
}
