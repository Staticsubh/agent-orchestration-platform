/**
 * Workspace store: state shape, actions, and pure reducer
 * (frontend-plan.md §5).
 *
 * One screen, one workspace, one in-flight request flow -> a single
 * useReducer store, no external state library (see §5.1 and CLAUDE.md
 * "Prefer boring infrastructure"). The reducer is PURE: async calls live in
 * action-creator hooks (state/hooks.ts), never here.
 *
 * The store owns React Flow's controlled `nodes`/`edges` (§4.1) so the
 * diagram stays inspectable by serialization/validation and so staleness
 * tracking can observe edits. We reuse React Flow's own change semantics via
 * applyNodeChanges / applyEdgeChanges inside the reducer without ceding
 * ownership.
 */

import {
  addEdge,
  applyEdgeChanges,
  applyNodeChanges,
  type Connection,
  type EdgeChange,
  type NodeChange,
} from "@xyflow/react";

import type { ApiError, AsyncStatus } from "@/types/api";
import type {
  DiagramEdge,
  DiagramNode,
  DiagramNodeData,
  DiagramNodeKind,
} from "@/types/diagram";
import type { IntentGraph } from "@/types/intent";
import type { WorkflowPrompt } from "@/types/prompt";
import { newEdgeId, newNodeId } from "@/lib/id";

// ---------------------------------------------------------------------------
// State shape (§5.2)
// ---------------------------------------------------------------------------

interface AsyncSlice<T> {
  status: AsyncStatus;
  data: T | null;
  error: ApiError | null;
}

export interface WorkspaceState {
  diagram: {
    nodes: DiagramNode[];
    edges: DiagramEdge[];
    selectedId: string | null;
  };
  description: {
    text: string;
  };
  intentGraph: AsyncSlice<IntentGraph> & {
    /** Has the human modified the graph since it was generated? */
    edited: boolean;
  };
  prompt: AsyncSlice<WorkflowPrompt>;
  meta: {
    /** diagram/description changed after the graph was generated. */
    graphStale: boolean;
    /** the graph changed after the prompt was generated. */
    promptStale: boolean;
  };
}

export function createInitialState(): WorkspaceState {
  return {
    diagram: { nodes: [], edges: [], selectedId: null },
    description: { text: "" },
    intentGraph: { status: "idle", data: null, error: null, edited: false },
    prompt: { status: "idle", data: null, error: null },
    meta: { graphStale: false, promptStale: false },
  };
}

// ---------------------------------------------------------------------------
// Actions (§5.3)
// ---------------------------------------------------------------------------

export type WorkspaceAction =
  // Diagram
  | { type: "diagram/nodesChanged"; changes: NodeChange<DiagramNode>[] }
  | { type: "diagram/edgesChanged"; changes: EdgeChange<DiagramEdge>[] }
  | { type: "diagram/connect"; connection: Connection }
  | { type: "diagram/addNode"; kind: DiagramNodeKind; position?: { x: number; y: number } }
  | { type: "diagram/updateNodeData"; id: string; data: Partial<DiagramNodeData> }
  | { type: "diagram/selectNode"; id: string | null }
  | { type: "diagram/deleteSelection" }
  | { type: "diagram/clear" }
  // Description
  | { type: "description/setText"; text: string }
  // Intent graph (async)
  | { type: "graph/generateRequested" }
  | { type: "graph/generateSucceeded"; graph: IntentGraph }
  | { type: "graph/generateFailed"; error: ApiError }
  | { type: "graph/edited"; graph: IntentGraph }
  | { type: "graph/reset" }
  // Prompt (async)
  | { type: "prompt/generateRequested" }
  | { type: "prompt/generateSucceeded"; prompt: WorkflowPrompt }
  | { type: "prompt/generateFailed"; error: ApiError }
  | { type: "prompt/reset" };

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Default placeholder labels per node kind when a node is first created. */
const DEFAULT_LABELS: Record<DiagramNodeKind, string> = {
  step: "New step",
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

function makeNode(
  kind: DiagramNodeKind,
  position: { x: number; y: number }
): DiagramNode {
  return {
    id: newNodeId(),
    type: kind,
    position,
    data: { label: DEFAULT_LABELS[kind], kind },
  };
}

/**
 * Mark the graph stale if one already exists. Called from every mutating
 * diagram/description action — this is what keeps the flow honest (§5.3).
 */
function markGraphStale(state: WorkspaceState): WorkspaceState["meta"] {
  if (state.intentGraph.data) {
    return { ...state.meta, graphStale: true };
  }
  return state.meta;
}

// ---------------------------------------------------------------------------
// Reducer (pure)
// ---------------------------------------------------------------------------

export function workspaceReducer(
  state: WorkspaceState,
  action: WorkspaceAction
): WorkspaceState {
  switch (action.type) {
    // --- Diagram -----------------------------------------------------------
    case "diagram/nodesChanged": {
      const nodes = applyNodeChanges(action.changes, state.diagram.nodes);
      // Keep selectedId in sync if the selected node was removed.
      const stillExists =
        state.diagram.selectedId != null &&
        nodes.some((n) => n.id === state.diagram.selectedId);
      return {
        ...state,
        diagram: {
          ...state.diagram,
          nodes,
          selectedId: stillExists ? state.diagram.selectedId : null,
        },
        meta: markGraphStale(state),
      };
    }

    case "diagram/edgesChanged": {
      const edges = applyEdgeChanges(action.changes, state.diagram.edges);
      return {
        ...state,
        diagram: { ...state.diagram, edges },
        meta: markGraphStale(state),
      };
    }

    case "diagram/connect": {
      const edges = addEdge(
        { ...action.connection, id: newEdgeId() },
        state.diagram.edges
      ) as DiagramEdge[];
      return {
        ...state,
        diagram: { ...state.diagram, edges },
        meta: markGraphStale(state),
      };
    }

    case "diagram/addNode": {
      // Offset successive nodes so they don't stack exactly on top of each other.
      const fallback = {
        x: 120 + state.diagram.nodes.length * 40,
        y: 80 + state.diagram.nodes.length * 30,
      };
      const node = makeNode(action.kind, action.position ?? fallback);
      return {
        ...state,
        diagram: {
          ...state.diagram,
          nodes: [...state.diagram.nodes, node],
          selectedId: node.id,
        },
        meta: markGraphStale(state),
      };
    }

    case "diagram/updateNodeData": {
      const nodes = state.diagram.nodes.map((node) => {
        if (node.id !== action.id) return node;
        const data = { ...node.data, ...action.data };
        // Changing `kind` must also change React Flow's `type`, since `type`
        // selects which custom node component renders (see nodeTypes.ts).
        const type = action.data.kind ?? node.type;
        return { ...node, type, data };
      });
      return {
        ...state,
        diagram: { ...state.diagram, nodes },
        meta: markGraphStale(state),
      };
    }

    case "diagram/selectNode": {
      const nodes = state.diagram.nodes.map((node) => ({
        ...node,
        selected: node.id === action.id,
      }));
      return {
        ...state,
        diagram: { ...state.diagram, nodes, selectedId: action.id },
      };
    }

    case "diagram/deleteSelection": {
      const { selectedId } = state.diagram;
      if (!selectedId) return state;
      const nodes = state.diagram.nodes.filter((n) => n.id !== selectedId);
      // Drop edges touching the removed node.
      const edges = state.diagram.edges.filter(
        (e) => e.source !== selectedId && e.target !== selectedId
      );
      return {
        ...state,
        diagram: { ...state.diagram, nodes, edges, selectedId: null },
        meta: markGraphStale(state),
      };
    }

    case "diagram/clear": {
      return {
        ...state,
        diagram: { nodes: [], edges: [], selectedId: null },
        meta: markGraphStale(state),
      };
    }

    // --- Description -------------------------------------------------------
    case "description/setText": {
      return {
        ...state,
        description: { text: action.text },
        meta: markGraphStale(state),
      };
    }

    // --- Intent graph ------------------------------------------------------
    case "graph/generateRequested": {
      return {
        ...state,
        intentGraph: { ...state.intentGraph, status: "loading", error: null },
      };
    }

    case "graph/generateSucceeded": {
      return {
        ...state,
        intentGraph: {
          status: "success",
          data: action.graph,
          error: null,
          edited: false,
        },
        meta: {
          // A fresh graph clears graph staleness and invalidates any prompt.
          graphStale: false,
          promptStale: state.prompt.data ? true : state.meta.promptStale,
        },
      };
    }

    case "graph/generateFailed": {
      return {
        ...state,
        // Retain previous successful data; only surface the error (§7.5).
        intentGraph: { ...state.intentGraph, status: "error", error: action.error },
      };
    }

    case "graph/edited": {
      return {
        ...state,
        intentGraph: { ...state.intentGraph, data: action.graph, edited: true },
        // A manual edit invalidates a previously generated prompt.
        meta: {
          ...state.meta,
          promptStale: state.prompt.data ? true : state.meta.promptStale,
        },
      };
    }

    case "graph/reset": {
      return {
        ...state,
        intentGraph: createInitialState().intentGraph,
        meta: { ...state.meta, graphStale: false },
      };
    }

    // --- Prompt ------------------------------------------------------------
    case "prompt/generateRequested": {
      return {
        ...state,
        prompt: { ...state.prompt, status: "loading", error: null },
      };
    }

    case "prompt/generateSucceeded": {
      return {
        ...state,
        prompt: { status: "success", data: action.prompt, error: null },
        meta: { ...state.meta, promptStale: false },
      };
    }

    case "prompt/generateFailed": {
      return {
        ...state,
        prompt: { ...state.prompt, status: "error", error: action.error },
      };
    }

    case "prompt/reset": {
      return {
        ...state,
        prompt: createInitialState().prompt,
        meta: { ...state.meta, promptStale: false },
      };
    }

    default: {
      // Exhaustiveness guard: if a new action type is added without a case,
      // TypeScript flags `action` as not assignable to `never` here.
      const _exhaustive: never = action;
      return _exhaustive;
    }
  }
}
