/**
 * Typed API endpoints (frontend-plan.md §7.2, §7.3).
 *
 * The UI and state hooks call ONLY these functions. A single switch
 * (NEXT_PUBLIC_API_MODE) selects the adapter; everything above this file is
 * identical in both modes, so flipping to a live backend later requires no
 * UI changes.
 *
 *   mock (default): deterministic fixtures from docs/examples.md
 *   live:           real FastAPI backend via lib/api/http.ts
 *
 * The MVP ships in mock mode — the backend is out of scope (CLAUDE.md /
 * docs/mvp.md). The live branch is wired against the planned contract so it
 * is ready when the endpoints exist.
 *
 * Planned paths (colon-verb style, kept action-oriented):
 *   POST /diagrams:interpret
 *   POST /intent-graphs:generate-prompt
 */

import type {
  GeneratePromptRequest,
  GeneratePromptResponse,
  InterpretDiagramRequest,
  InterpretDiagramResponse,
} from "@/types/api";
import { mockGeneratePrompt, mockInterpretDiagram } from "./mockAdapter";
import { mapBackendIntentGraph, postJson, toBackendIntentGraph } from "./http";

export const ENDPOINTS = {
  interpretDiagram: "/diagrams:interpret",
  generatePrompt: "/intent-graphs:generate-prompt",
} as const;

type ApiMode = "mock" | "live";

/** Resolve the adapter mode; defaults to "mock" until the backend lands. */
function apiMode(): ApiMode {
  return process.env.NEXT_PUBLIC_API_MODE === "live" ? "live" : "mock";
}

export interface RequestOptions {
  signal?: AbortSignal;
}

/** Interpret a diagram + description into an Intent Graph. */
export async function interpretDiagram(
  req: InterpretDiagramRequest,
  options: RequestOptions = {}
): Promise<InterpretDiagramResponse> {
  if (apiMode() === "mock") {
    return mockInterpretDiagram(req);
  }

  // Live branch: backend emits snake_case; map it onto the frontend shape in
  // one place (http.ts) so the rest of the app stays in camelCase.
  //
  // The request body is sent with the exact keys the backend expects. The
  // diagram payload already uses backend-native keys (node {id, kind, label,
  // notes}, edge {id, source, target, label}) — verified against
  // backend/app/models/diagram.py — and `description` is a plain string, so
  // this body needs no casing translation. We construct it explicitly (rather
  // than passing `req` through) to guarantee no stray frontend-only keys leak
  // into a backend that uses extra="forbid".
  const body = { diagram: req.diagram, description: req.description };
  const raw = await postJson<{ intent_graph?: unknown; intentGraph?: unknown }>(
    ENDPOINTS.interpretDiagram,
    body,
    options
  );
  const rawGraph = raw.intent_graph ?? raw.intentGraph;
  return { intentGraph: mapBackendIntentGraph(rawGraph) };
}

/** Generate a workflow prompt from a (possibly edited) Intent Graph. */
export async function generatePrompt(
  req: GeneratePromptRequest,
  options: RequestOptions = {}
): Promise<GeneratePromptResponse> {
  if (apiMode() === "mock") {
    return mockGeneratePrompt(req);
  }

  // Live branch: the frontend holds the graph in camelCase, but the backend's
  // GeneratePromptRequest expects an `intent_graph` envelope whose graph fields
  // are snake_case (and rejects unknown keys via extra="forbid"). Translate via
  // toBackendIntentGraph; sending `req` directly was the source of the 422.
  return postJson<GeneratePromptResponse>(
    ENDPOINTS.generatePrompt,
    { intent_graph: toBackendIntentGraph(req.intentGraph) },
    options
  );
}
