/**
 * Diagram contracts (frontend-plan.md §4, §6.2).
 *
 * Two distinct shapes live here:
 *   1. The React Flow node/edge types the canvas owns (carry view concerns).
 *   2. DiagramPayload — the clean, semantic shape sent to the backend, with
 *      all view concerns (positions, measured sizes, selection flags) dropped.
 *
 * The diagram is INPUT, not the product. It is never the semantic source of
 * truth — that is the Intent Graph (see CLAUDE.md).
 */

import type { Edge, Node } from "@xyflow/react";

/**
 * MVP node taxonomy — intentionally small, just enough to express the example
 * workflows in docs/examples.md (linear chains, a branch, human checkpoints),
 * plus external systems, data artifacts, and start/end markers.
 *
 * | kind       | purpose                          | maps to (Intent Graph)        |
 * |------------|----------------------------------|-------------------------------|
 * | step       | a unit of work / responsibility  | actor ("<label> Agent")       |
 * | decision   | a branch / routing point         | routingRules                  |
 * | human      | a human review / approval        | humanCheckpoints + actor      |
 * | system     | an external system / tool used   | actor (label as-is, no        |
 * |            |                                  | "Agent" suffix)               |
 * | data       | an input/output data artifact    | output (if terminal) else a   |
 * |            |                                  | workflow step (not an actor)  |
 * | start      | a start marker                   | nothing (anchors ordering     |
 * |            |                                  | only; never an actor)         |
 * | end        | an end marker                    | nothing (anchors ordering     |
 * |            |                                  | only; never an actor)         |
 * | agent      | an AI/LLM agent                  | actor ("<label> Agent"; same  |
 * |            |                                  | mapping as step)              |
 * | tool       | a function/tool an agent calls   | actor (label as-is, no        |
 * |            |                                  | "Agent" suffix; like system)  |
 * | trigger    | the workflow's initiator        | nothing (start-like marker;   |
 * |            |                                  | anchors ordering only; never  |
 * |            |                                  | an actor)                     |
 *
 * Keep this list IN SYNC with the backend ``DiagramNodeKind`` StrEnum
 * (backend/app/models/diagram.py). The backend interpreter assigns the meaning.
 */
export type DiagramNodeKind =
  | "step"
  | "decision"
  | "human"
  | "system"
  | "data"
  | "start"
  | "end"
  | "agent"
  | "tool"
  | "trigger";

/** Editable semantic payload carried in `node.data`. Position is layout-only. */
export interface DiagramNodeData {
  label: string;
  kind: DiagramNodeKind;
  notes?: string;
  /** Index signature required by @xyflow/react's Node<T> data constraint. */
  [key: string]: unknown;
}

/** Optional semantic payload carried in `edge.data` (e.g. a branch condition). */
export interface DiagramEdgeData {
  label?: string;
  [key: string]: unknown;
}

/** React Flow node, parameterized with our data and a string node-type key. */
export type DiagramNode = Node<DiagramNodeData, DiagramNodeKind>;
/** React Flow edge, parameterized with our data. */
export type DiagramEdge = Edge<DiagramEdgeData>;

/** A node as serialized into the backend request (view concerns removed). */
export interface DiagramPayloadNode {
  id: string;
  kind: DiagramNodeKind;
  label: string;
  notes?: string;
}

/** An edge as serialized into the backend request (view concerns removed). */
export interface DiagramPayloadEdge {
  id: string;
  source: string;
  target: string;
  label?: string;
}

/**
 * The serialized, framework-neutral diagram sent to the backend (§4.4).
 * Positions/dimensions are intentionally absent: the backend interprets
 * meaning, not layout. If layout hints are ever needed they belong in a
 * separate optional `layout` field, never mixed into semantic node data.
 */
export interface DiagramPayload {
  nodes: DiagramPayloadNode[];
  edges: DiagramPayloadEdge[];
}

/** Human-readable labels for each node kind, for toolbars and inspectors. */
export const NODE_KIND_LABELS: Record<DiagramNodeKind, string> = {
  step: "Step",
  decision: "Decision",
  human: "Human review",
  system: "System",
  data: "Data",
  start: "Start",
  end: "End",
  agent: "Agent",
  tool: "Tool",
  trigger: "Trigger",
};
