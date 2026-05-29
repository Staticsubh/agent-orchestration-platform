/**
 * Diagram serialization (frontend-plan.md §4.4).
 *
 * Bridges React Flow's raw Node/Edge objects (which carry view concerns:
 * absolute positions, measured dimensions, selection/drag flags) to the
 * clean, semantic DiagramPayload sent to the backend. View concerns must
 * NOT leak into the semantic request — the backend interprets meaning,
 * not layout.
 *
 * This is one-directional (RF -> payload) for the MVP: the diagram is input
 * only and is not persisted server-side, so we never need to reconstruct
 * exact layout from a payload. `deserialize` is a documented stub for when
 * saved diagrams return.
 */

import type {
  DiagramEdge,
  DiagramNode,
  DiagramPayload,
  DiagramPayloadEdge,
  DiagramPayloadNode,
} from "@/types/diagram";

function serializeNode(node: DiagramNode): DiagramPayloadNode {
  const { label, kind, notes } = node.data;
  const payload: DiagramPayloadNode = {
    id: node.id,
    kind,
    label: label.trim(),
  };
  // Only include notes when present, to keep the payload minimal.
  const trimmedNotes = notes?.trim();
  if (trimmedNotes) {
    payload.notes = trimmedNotes;
  }
  return payload;
}

function serializeEdge(edge: DiagramEdge): DiagramPayloadEdge {
  const payload: DiagramPayloadEdge = {
    id: edge.id,
    source: edge.source,
    target: edge.target,
  };
  const label = edge.data?.label?.trim();
  if (label) {
    payload.label = label;
  }
  return payload;
}

/**
 * Convert controlled React Flow state into the semantic payload for the
 * backend. Positions and dimensions are deliberately dropped.
 */
export function serializeDiagram(
  nodes: DiagramNode[],
  edges: DiagramEdge[]
): DiagramPayload {
  return {
    nodes: nodes.map(serializeNode),
    edges: edges.map(serializeEdge),
  };
}

/**
 * Reconstruct React Flow state from a saved payload.
 *
 * TODO(persistence): implement when saved diagrams return (Phase: diagram
 * persistence/versioning, see frontend-plan.md §10). Positions are not in
 * the payload, so this will need an auto-layout pass or a separate stored
 * `layout` field. Intentionally unimplemented for the MVP.
 */
export function deserializeDiagram(
  // eslint-disable-next-line @typescript-eslint/no-unused-vars -- stub param; implemented when persistence lands
  _payload: DiagramPayload
): { nodes: DiagramNode[]; edges: DiagramEdge[] } {
  throw new Error(
    "deserializeDiagram is not implemented in the MVP: diagrams are input-only and not persisted yet."
  );
}
