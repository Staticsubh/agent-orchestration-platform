/**
 * Id generation for diagram nodes and edges (frontend-plan.md §3).
 *
 * Uses crypto.randomUUID when available (all modern browsers, Node 19+),
 * with a tiny fallback so SSR/older runtimes never throw. Ids only need to
 * be unique within a single diagram session; they are not persisted yet.
 */

function fallbackId(): string {
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
}

function uuid(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return fallbackId();
}

/** A new node id, e.g. "node_3f2a...". */
export function newNodeId(): string {
  return `node_${uuid()}`;
}

/** A new edge id, e.g. "edge_9b1c...". */
export function newEdgeId(): string {
  return `edge_${uuid()}`;
}
