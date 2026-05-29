/**
 * API envelopes and error shape (frontend-plan.md §6.4, §7).
 *
 * These are the frontend's half of the planned backend contract
 * (CLAUDE.md: "Add API contract stubs for diagram submission and intent
 * graph generation"). They should be kept in sync with the Pydantic models
 * when the backend implements them. Until then, lib/api/mockAdapter.ts
 * fulfills these shapes from the docs/examples.md fixtures.
 *
 * Planned endpoints (the frontend's expectation of the backend):
 *   POST /diagrams:interpret            -> InterpretDiagram{Request,Response}
 *   POST /intent-graphs:generate-prompt -> GeneratePrompt{Request,Response}
 */

import type { DiagramPayload } from "./diagram";
import type { IntentGraph } from "./intent";
import type { WorkflowPrompt } from "./prompt";

/** Lifecycle of any async artifact, surfaced uniformly in the UI. */
export type AsyncStatus = "idle" | "loading" | "success" | "error";

/** Normalized error shape. Every failure becomes one of these (see http.ts). */
export interface ApiError {
  /** Machine-readable, e.g. "network_error", "http_500", "bad_response". */
  code: string;
  /** Human-readable; safe to render directly to the user. */
  message: string;
  details?: unknown;
}

/** Request: interpret a drawn diagram + description into an Intent Graph. */
export interface InterpretDiagramRequest {
  diagram: DiagramPayload;
  description: string;
}

/** Response: the generated Intent Graph. */
export interface InterpretDiagramResponse {
  intentGraph: IntentGraph;
}

/** Request: generate a workflow prompt from a (possibly edited) Intent Graph. */
export interface GeneratePromptRequest {
  intentGraph: IntentGraph;
}

/** Response: the generated workflow prompt. */
export interface GeneratePromptResponse {
  prompt: WorkflowPrompt;
}
