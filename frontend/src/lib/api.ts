import type { InvestigationErrorEvent, InvestigationEvent } from '../types/investigation';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://127.0.0.1:8000';

export class InvestigationApiError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = 'InvestigationApiError';
    this.status = status;
  }
}

async function readErrorDetail(response: Response): Promise<string | undefined> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === 'string') return body.detail;
  } catch {
    // Response body was not JSON (e.g. a proxy error page); fall through.
  }
  return undefined;
}

function isStructuredErrorEvent(payload: InvestigationEvent): payload is InvestigationErrorEvent {
  return (
    payload.event === 'error' &&
    typeof (payload as InvestigationErrorEvent).message === 'string'
  );
}

function formatStreamErrorMessage(payload: InvestigationEvent): string {
  if (isStructuredErrorEvent(payload)) {
    const stageLabel = payload.stage.charAt(0).toUpperCase() + payload.stage.slice(1);
    return `${stageLabel} Error:\n${payload.message}`;
  }

  // Legacy error shape: { event: "error", data: { detail: "..." } }
  const legacy = payload as { data?: { detail?: unknown } };
  if (legacy.data && typeof legacy.data.detail === 'string') {
    return legacy.data.detail;
  }

  return 'Investigation failed.';
}

/**
 * Run an investigation and invoke `onEvent` for every named event the backend
 * streams back as Server-Sent Events (plan_created, retrieval_started,
 * evidence_found, evaluator_update, retrieval_requested, decision_ready,
 * ticket_created, memo_created, completed — see `POST /investigate` in
 * `backend/main.py`).
 *
 * Resolves once the stream closes normally. If the backend reports a failure
 * mid-stream (an `event: "error"` event, emitted once the response has
 * already started and an HTTP status code can no longer change), this
 * rejects with an `InvestigationApiError` instead of silently finishing.
 */
export async function streamInvestigation(
  proposal: string,
  onEvent: (event: InvestigationEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/investigate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify({ proposal }),
      signal,
    });
  } catch {
    throw new InvestigationApiError(
      `Could not reach the DecisionForge API at ${API_BASE_URL}. Is the backend running?`,
    );
  }

  if (!response.ok) {
    const detail = await readErrorDetail(response);
    throw new InvestigationApiError(
      detail ?? `Investigation request failed (HTTP ${response.status}).`,
      response.status,
    );
  }

  if (!response.body) {
    throw new InvestigationApiError('The server response had no body to stream.');
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let separatorIndex = buffer.indexOf('\n\n');
    while (separatorIndex !== -1) {
      const rawFrame = buffer.slice(0, separatorIndex);
      buffer = buffer.slice(separatorIndex + 2);

      const dataLine = rawFrame.split('\n').find((line) => line.startsWith('data:'));
      separatorIndex = buffer.indexOf('\n\n');
      if (!dataLine) continue;

      const jsonText = dataLine.slice('data:'.length).trim();
      if (!jsonText) continue;

      let event: InvestigationEvent;
      try {
        event = JSON.parse(jsonText) as InvestigationEvent;
      } catch {
        // A malformed frame shouldn't take down an otherwise-healthy stream.
        continue;
      }

      onEvent(event);

      if (event.event === 'error') {
        throw new InvestigationApiError(formatStreamErrorMessage(event));
      }
    }
  }
}
