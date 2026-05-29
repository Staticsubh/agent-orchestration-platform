/**
 * Intent Graph contract (frontend half).
 *
 * The Intent Graph is the semantic source of truth for the platform
 * (see docs/intent-graph.md and CLAUDE.md). This file is the frontend's
 * typed view of it.
 *
 * Design tension (frontend-plan.md §6.1): the backend has NOT frozen the
 * schema yet. The four examples in docs/examples.md deliberately use
 * different key sets (`dependencies`, `routing_rules`, `human_checkpoints`,
 * `workflow_steps`, `output`, `schedule`, ...). So this type is:
 *   - typed enough to render known sections with real components,
 *   - forward-compatible: unmodeled keys survive in `extra` and render
 *     read-only rather than being dropped,
 *   - versioned via a `version` discriminator so it can evolve to V1.
 *
 * Field names are normalized to camelCase here. The API layer
 * (lib/api/http.ts) is the single place that maps backend snake_case
 * (`routing_rules`, `human_checkpoints`) onto these names.
 */

/** A participant in the workflow (agent, system, or human role). */
export interface Actor {
  name: string;
  responsibility?: string;
}

/** A directional ordering/data-flow dependency between two actors. */
export interface Dependency {
  from: string;
  to: string;
}

/** A conditional routing decision (branch point). */
export interface RoutingRule {
  condition: string;
  target: string;
}

/** A point where a human must review or approve. */
export interface HumanCheckpoint {
  stage: string;
  note?: string;
}

/** The workflow's terminal output description. */
export interface IntentOutput {
  type: string;
  notes?: string;
}

/**
 * Traceability link from a graph element back to the source diagram.
 *
 * Reserved now even though the backend placeholder does not emit it:
 * explainability is a stated MVP success criterion (docs/mvp.md Phase 2),
 * and retrofitting traceability into rendered sections later is costly.
 * TODO(backend): populate sourceRefs once the interpreter emits them.
 */
export interface SourceRef {
  /** Diagram node or edge id this element was derived from. */
  elementId: string;
  kind: "node" | "edge";
}

/**
 * Intent Graph, version 0.
 *
 * Discriminated by `version` so future shapes (`IntentGraphV1`, ...) can be
 * added without breaking consumers. Only `goal` is required — it is the one
 * field present across all four examples. Every other section is optional;
 * the renderer iterates a known-section list and skips absent ones, which is
 * why IntentGraphView is "section-driven" rather than a fixed template.
 */
export interface IntentGraphV0 {
  version: "v0";
  /** Required across all examples: what the workflow accomplishes. */
  goal: string;
  actors?: Actor[];
  dependencies?: Dependency[];
  /** Free-form business rules, e.g. "price_change > 10%". */
  rules?: string[];
  routingRules?: RoutingRule[];
  constraints?: string[];
  humanCheckpoints?: HumanCheckpoint[];
  /** Ordered, named steps when the workflow is expressed as a sequence. */
  workflowSteps?: string[];
  output?: IntentOutput;
  /** Cadence hint, e.g. "daily" (Example 1). */
  schedule?: string;
  /** Traceability back to diagram node/edge ids. */
  sourceRefs?: SourceRef[];
  /**
   * Forward-compatibility escape hatch. Any backend key the frontend does
   * not yet model lands here and is rendered read-only by UnknownSection,
   * so new data is never silently dropped. Keep this OUT of the typed
   * sections above; it exists precisely for keys we have not committed to.
   */
  extra?: Record<string, unknown>;
}

/**
 * The Intent Graph as the frontend handles it. Currently a single version;
 * widen to `IntentGraphV0 | IntentGraphV1` when V1 exists.
 */
export type IntentGraph = IntentGraphV0;

/**
 * Keys that have a dedicated, richly-rendered section. Anything outside this
 * set is treated as `extra` and rendered read-only. Centralized here so the
 * renderer and the snake_case->camelCase mapping agree on one list.
 */
export const KNOWN_INTENT_GRAPH_KEYS = [
  "version",
  "goal",
  "actors",
  "dependencies",
  "rules",
  "routingRules",
  "constraints",
  "humanCheckpoints",
  "workflowSteps",
  "output",
  "schedule",
  "sourceRefs",
  "extra",
] as const;
