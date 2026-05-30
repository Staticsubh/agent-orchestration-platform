/**
 * HTTP wrapper + schema-drift absorption (frontend-plan.md §7.2).
 *
 * This is the SINGLE place that, for live backend calls:
 *   - prefixes the base URL and sets JSON headers,
 *   - parses JSON and normalizes every failure into an ApiError,
 *   - maps backend snake_case (`routing_rules`, `human_checkpoints`, ...)
 *     onto the frontend camelCase IntentGraph shape,
 *   - supports AbortController (so a stale in-flight interpret can be
 *     cancelled when the user edits again).
 *
 * Backend is OUT OF SCOPE for the MVP (CLAUDE.md / docs/mvp.md), so the
 * default API mode is "mock" and the actual network call below is reached
 * only when NEXT_PUBLIC_API_MODE=live. The casing mapper is implemented in
 * full now because it is the contract seam the live client will rely on, and
 * because the mapping is cheap to get right while the example shapes are
 * fresh.
 */

import type { ApiError } from "@/types/api";
import type {
  Actor,
  Dependency,
  HumanCheckpoint,
  IntentGraph,
  IntentOutput,
  RoutingRule,
} from "@/types/intent";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

/** Type guard for plain objects (used while mapping untyped backend JSON). */
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function asString(value: unknown): string | undefined {
  return typeof value === "string" ? value : undefined;
}

function asStringArray(value: unknown): string[] | undefined {
  if (!Array.isArray(value)) return undefined;
  const arr = value.filter((v): v is string => typeof v === "string");
  return arr.length ? arr : undefined;
}

/**
 * Map a raw backend Intent Graph (snake_case, loosely typed) to the frontend
 * IntentGraph. Known keys are mapped explicitly; anything unrecognized is
 * preserved under `extra` so the UI's UnknownSection can render it read-only
 * and no data is ever silently dropped (see types/intent.ts).
 *
 * Exported for unit testing and reuse; called by the live branch in
 * lib/api/endpoints.ts.
 */
export function mapBackendIntentGraph(raw: unknown): IntentGraph {
  if (!isRecord(raw)) {
    return { version: "v0", goal: "" };
  }

  const graph: IntentGraph = {
    version: "v0",
    goal: asString(raw.goal) ?? "",
  };

  if (Array.isArray(raw.actors)) {
    const actors = raw.actors
      .filter(isRecord)
      .map<Actor>((a) => ({
        name: asString(a.name) ?? "",
        responsibility: asString(a.responsibility),
      }))
      .filter((a) => a.name.length > 0);
    if (actors.length) graph.actors = actors;
  }

  if (Array.isArray(raw.dependencies)) {
    const deps = raw.dependencies
      .filter(isRecord)
      .map<Dependency>((d) => ({
        from: asString(d.from) ?? "",
        to: asString(d.to) ?? "",
      }))
      .filter((d) => d.from && d.to);
    if (deps.length) graph.dependencies = deps;
  }

  const rules = asStringArray(raw.rules);
  if (rules) graph.rules = rules;

  // Backend emits snake_case `routing_rules`; map to camelCase.
  if (Array.isArray(raw.routing_rules)) {
    const routing = raw.routing_rules
      .filter(isRecord)
      .map<RoutingRule>((r) => ({
        condition: asString(r.condition) ?? "",
        target: asString(r.target) ?? "",
      }))
      .filter((r) => r.condition && r.target);
    if (routing.length) graph.routingRules = routing;
  }

  const constraints = asStringArray(raw.constraints);
  if (constraints) graph.constraints = constraints;

  // Backend emits snake_case `human_checkpoints`; map to camelCase.
  if (Array.isArray(raw.human_checkpoints)) {
    const checkpoints = raw.human_checkpoints
      .filter(isRecord)
      .map<HumanCheckpoint>((h) => ({
        stage: asString(h.stage) ?? "",
        note: asString(h.note),
      }))
      .filter((h) => h.stage.length > 0);
    if (checkpoints.length) graph.humanCheckpoints = checkpoints;
  }

  // Backend emits snake_case `workflow_steps`; map to camelCase.
  const steps = asStringArray(raw.workflow_steps);
  if (steps) graph.workflowSteps = steps;

  if (isRecord(raw.output)) {
    const type = asString(raw.output.type);
    if (type) {
      const output: IntentOutput = { type };
      const notes = asString(raw.output.notes);
      if (notes) output.notes = notes;
      graph.output = output;
    }
  }

  const schedule = asString(raw.schedule);
  if (schedule) graph.schedule = schedule;

  // Preserve any unmodeled keys for forward-compatibility. The set of mapped
  // backend keys is listed here; everything else survives in `extra`.
  const mappedBackendKeys = new Set([
    "version",
    "goal",
    "actors",
    "dependencies",
    "rules",
    "routing_rules",
    "constraints",
    "human_checkpoints",
    "workflow_steps",
    "output",
    "schedule",
    "source_refs",
  ]);
  const extra: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(raw)) {
    if (!mappedBackendKeys.has(key)) {
      extra[key] = value;
    }
  }
  if (Object.keys(extra).length > 0) {
    graph.extra = extra;
  }

  return graph;
}

/**
 * Inverse of {@link mapBackendIntentGraph}: map the frontend camelCase
 * IntentGraph onto the backend's snake_case JSON for an OUTGOING request body.
 *
 * The backend's Pydantic models use `extra="forbid"` (see
 * backend/app/models/intent_graph.py), so any camelCase leftover (e.g.
 * `routingRules`) would be rejected with a 422. This function therefore emits
 * ONLY backend-accepted snake_case keys, and only for fields that are actually
 * present (no `undefined` values, which JSON.stringify would drop anyway, but
 * we keep the object clean for clarity).
 *
 * Key mapping (frontend -> backend):
 *   version            -> version          (passthrough)
 *   goal               -> goal             (passthrough)
 *   actors             -> actors           ({name, responsibility} are snake-compatible)
 *   dependencies       -> dependencies     (items already use wire keys {from, to})
 *   rules              -> rules            (string[])
 *   routingRules       -> routing_rules
 *   constraints        -> constraints      (string[])
 *   humanCheckpoints   -> human_checkpoints
 *   workflowSteps      -> workflow_steps
 *   output             -> output           ({type, notes} are snake-compatible)
 *   schedule           -> schedule
 *   extra              -> extra            (passthrough; the backend models a dict here)
 *
 * Deliberately OMITTED: `sourceRefs`. The frontend SourceRef shape
 * ({elementId, kind}) does not match the backend SourceRef
 * ({element, diagram_node_id, diagram_edge_id}), and source_refs is optional
 * and not consumed by generate-prompt. Because the backend forbids unknown
 * keys, sending mismatched source-ref objects would 422. Omitting it is the
 * safe, lossless-for-this-purpose choice. TODO(backend): map sourceRefs once
 * the round-trip shape is agreed.
 *
 * Exported for unit testing and reuse; called by the live branch in
 * lib/api/endpoints.ts.
 */
export function toBackendIntentGraph(graph: IntentGraph): Record<string, unknown> {
  const out: Record<string, unknown> = {
    version: graph.version,
    goal: graph.goal,
  };

  if (graph.actors !== undefined) {
    out.actors = graph.actors.map((a) => {
      const actor: Record<string, unknown> = { name: a.name };
      if (a.responsibility !== undefined) actor.responsibility = a.responsibility;
      return actor;
    });
  }

  // Dependency items already use the backend wire keys {from, to}.
  if (graph.dependencies !== undefined) {
    out.dependencies = graph.dependencies.map((d) => ({ from: d.from, to: d.to }));
  }

  if (graph.rules !== undefined) out.rules = graph.rules;

  // camelCase routingRules -> snake_case routing_rules.
  if (graph.routingRules !== undefined) {
    out.routing_rules = graph.routingRules.map((r) => ({
      condition: r.condition,
      target: r.target,
    }));
  }

  if (graph.constraints !== undefined) out.constraints = graph.constraints;

  // camelCase humanCheckpoints -> snake_case human_checkpoints.
  if (graph.humanCheckpoints !== undefined) {
    out.human_checkpoints = graph.humanCheckpoints.map((h) => {
      const checkpoint: Record<string, unknown> = { stage: h.stage };
      if (h.note !== undefined) checkpoint.note = h.note;
      return checkpoint;
    });
  }

  // camelCase workflowSteps -> snake_case workflow_steps.
  if (graph.workflowSteps !== undefined) out.workflow_steps = graph.workflowSteps;

  if (graph.output !== undefined) {
    const output: Record<string, unknown> = { type: graph.output.type };
    if (graph.output.notes !== undefined) output.notes = graph.output.notes;
    out.output = output;
  }

  if (graph.schedule !== undefined) out.schedule = graph.schedule;

  // `extra` is a dict on the backend model; pass through as-is.
  if (graph.extra !== undefined) out.extra = graph.extra;

  return out;
}

/** Wrap an unknown thrown value as a normalized ApiError. */
function toApiError(error: unknown): ApiError {
  if (error instanceof DOMException && error.name === "AbortError") {
    return { code: "aborted", message: "Request was cancelled." };
  }
  if (error instanceof Error) {
    return { code: "network_error", message: error.message, details: error };
  }
  return { code: "unknown_error", message: "An unknown error occurred.", details: error };
}

/**
 * Turn a non-2xx response body into a readable ApiError.
 *
 * The backend wraps every failure as `{ error: { code, message, details } }`
 * (see backend ApiErrorResponse). For a 422 validation error, `details` is a
 * list of `{ loc, msg, type }` field errors; we fold those into the message so
 * the user sees *what* is wrong (e.g. "description: must not be empty") instead
 * of a bare "Request failed with status 422".
 */
function toHttpError(status: number, body: unknown): ApiError {
  const fallback = `Request failed with status ${status}.`;

  // Backend envelope: { error: { code, message, details } }.
  if (isRecord(body) && isRecord(body.error)) {
    const err = body.error;
    const code = asString(err.code) ?? `http_${status}`;
    const baseMessage = asString(err.message) ?? fallback;
    const fieldSummary = summarizeFieldErrors(err.details);
    return {
      code,
      message: fieldSummary ? `${baseMessage} ${fieldSummary}` : baseMessage,
      details: err.details ?? body,
    };
  }

  // Anything else (plain text, unexpected shape): keep the raw body as details.
  return {
    code: `http_${status}`,
    message: (isRecord(body) && asString(body.message)) || fallback,
    details: body,
  };
}

/**
 * Build a short human summary from a FastAPI/Pydantic validation `details`
 * array (`[{ loc: [...], msg, type }]`). Returns undefined when `details` is not
 * such a list. Shows up to the first two fields to keep the message tight.
 */
function summarizeFieldErrors(details: unknown): string | undefined {
  if (!Array.isArray(details) || details.length === 0) return undefined;
  const parts: string[] = [];
  for (const item of details) {
    if (!isRecord(item)) continue;
    const msg = asString(item.msg);
    if (!msg) continue;
    const loc = Array.isArray(item.loc)
      ? item.loc.filter((p): p is string => typeof p === "string")
      : [];
    // Drop the leading "body" segment; show the last meaningful field name.
    const field = loc.filter((p) => p !== "body").slice(-1)[0];
    parts.push(field ? `${field}: ${msg}` : msg);
  }
  if (parts.length === 0) return undefined;
  const shown = parts.slice(0, 2).join("; ");
  const more = parts.length > 2 ? ` (+${parts.length - 2} more)` : "";
  return `(${shown}${more})`;
}

export interface PostOptions {
  signal?: AbortSignal;
}

/**
 * POST JSON to a backend path and return parsed JSON, throwing a normalized
 * ApiError on any failure.
 *
 * NOTE: Only used when running in "live" mode. The MVP runs in "mock" mode,
 * where lib/api/endpoints.ts short-circuits to the mock adapter and never
 * reaches this function.
 */
export async function postJson<TResponse>(
  path: string,
  body: unknown,
  options: PostOptions = {}
): Promise<TResponse> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: options.signal,
    });
  } catch (error) {
    throw toApiError(error);
  }

  if (!response.ok) {
    let body: unknown;
    try {
      body = await response.json();
    } catch {
      body = await response.text().catch(() => undefined);
    }
    throw toHttpError(response.status, body);
  }

  try {
    return (await response.json()) as TResponse;
  } catch (error) {
    throw {
      code: "bad_response",
      message: "The server returned an invalid response.",
      details: error,
    } satisfies ApiError;
  }
}

export function getApiBaseUrl(): string {
  return API_BASE_URL;
}
