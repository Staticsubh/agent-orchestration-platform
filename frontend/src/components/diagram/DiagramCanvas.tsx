"use client";

/**
 * React Flow canvas — the "Author" stage (frontend-plan.md §4).
 *
 * Runs React Flow in CONTROLLED mode: nodes, edges, onNodesChange,
 * onEdgesChange, onConnect are all wired to the workspace store, which owns
 * canvas state (§4.1). This keeps the diagram inspectable by serialization
 * and validation, and lets staleness tracking observe edits.
 *
 * Edge creation: dragging from one node's source handle to another's target
 * handle fires onConnect -> `diagram/connect`, which the store turns into a
 * new edge via React Flow's `addEdge`.
 *
 * The toolbar and inspector are rendered as React Flow <Panel>s inside the
 * canvas so they sit over it without a separate layout, and so the toolbar can
 * use `useReactFlow().fitView` (it lives inside <ReactFlow>).
 */

import { useCallback } from "react";
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  type Connection,
  type EdgeChange,
  type NodeChange,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";

import type { DiagramEdge, DiagramNode } from "@/types/diagram";
import { useWorkspaceDispatch, useWorkspaceState } from "@/state/WorkspaceProvider";
import { nodeTypes } from "./nodes/nodeTypes";
import { edgeTypes } from "./edges/edgeTypes";
import { DiagramToolbar } from "./DiagramToolbar";
import { NodeInspectorPanel } from "./panels/NodeInspectorPanel";

export function DiagramCanvas() {
  const state = useWorkspaceState();
  const dispatch = useWorkspaceDispatch();

  const onNodesChange = useCallback(
    (changes: NodeChange<DiagramNode>[]) =>
      dispatch({ type: "diagram/nodesChanged", changes }),
    [dispatch]
  );

  const onEdgesChange = useCallback(
    (changes: EdgeChange<DiagramEdge>[]) =>
      dispatch({ type: "diagram/edgesChanged", changes }),
    [dispatch]
  );

  const onConnect = useCallback(
    (connection: Connection) => dispatch({ type: "diagram/connect", connection }),
    [dispatch]
  );

  // Track selection so the inspector knows which node to edit. We read the
  // first selected node from React Flow's change set via onSelectionChange.
  const onSelectionChange = useCallback(
    ({ nodes }: { nodes: DiagramNode[] }) => {
      dispatch({ type: "diagram/selectNode", id: nodes[0]?.id ?? null });
    },
    [dispatch]
  );

  return (
    <div className="diagram-canvas">
      <ReactFlow<DiagramNode, DiagramEdge>
        nodes={state.diagram.nodes}
        edges={state.diagram.edges}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onSelectionChange={onSelectionChange}
        fitView
        // Delete key removes selected nodes/edges via the normal change flow.
        deleteKeyCode={["Backspace", "Delete"]}
        proOptions={{ hideAttribution: true }}
        aria-label="Workflow diagram canvas"
      >
        <Background gap={16} />
        <Controls />
        <MiniMap pannable zoomable aria-label="Diagram minimap" />
        <DiagramToolbar />
        <NodeInspectorPanel />
      </ReactFlow>
    </div>
  );
}
