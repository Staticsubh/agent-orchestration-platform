"use client";

/**
 * Node inspector (frontend-plan.md §4.3).
 *
 * Edits the selected node's semantic payload (label, kind, notes) in
 * node.data via `diagram/updateNodeData`. Changing the kind also updates the
 * node's React Flow `type` so the correct custom node component renders — that
 * is handled here by dispatching the data change plus relying on the store to
 * keep `type` in sync. Rendered as a React Flow <Panel> only when a node is
 * selected.
 */

import { Panel } from "@xyflow/react";

import type { DiagramNodeKind } from "@/types/diagram";
import { NODE_KIND_LABELS } from "@/types/diagram";
import { Button } from "@/components/common/Button";
import { useWorkspaceDispatch, useWorkspaceSelector } from "@/state/WorkspaceProvider";
import { selectedNode } from "@/state/selectors";

// Offer every node kind the taxonomy defines. Derived from NODE_KIND_LABELS
// (the single source of human labels) so the dropdown can never drift from the
// DiagramNodeKind union or the toolbar.
const NODE_KINDS = Object.keys(NODE_KIND_LABELS) as DiagramNodeKind[];

export function NodeInspectorPanel() {
  const dispatch = useWorkspaceDispatch();
  const node = useWorkspaceSelector(selectedNode);

  if (!node) return null;

  return (
    <Panel position="top-right" className="node-inspector">
      <h3 className="node-inspector__title">Edit node</h3>

      <label className="field">
        <span className="field__label">Label</span>
        <input
          className="field__input"
          type="text"
          value={node.data.label}
          onChange={(e) =>
            dispatch({
              type: "diagram/updateNodeData",
              id: node.id,
              data: { label: e.target.value },
            })
          }
          autoFocus
        />
      </label>

      <label className="field">
        <span className="field__label">Kind</span>
        <select
          className="field__input"
          value={node.data.kind}
          onChange={(e) =>
            dispatch({
              type: "diagram/updateNodeData",
              id: node.id,
              // Update both the semantic kind and React Flow's render type.
              data: { kind: e.target.value as DiagramNodeKind },
            })
          }
        >
          {NODE_KINDS.map((kind) => (
            <option key={kind} value={kind}>
              {NODE_KIND_LABELS[kind]}
            </option>
          ))}
        </select>
      </label>

      <label className="field">
        <span className="field__label">Notes (optional)</span>
        <textarea
          className="field__input field__input--area"
          rows={3}
          value={node.data.notes ?? ""}
          placeholder="Responsibility, condition, or any detail to capture."
          onChange={(e) =>
            dispatch({
              type: "diagram/updateNodeData",
              id: node.id,
              data: { notes: e.target.value },
            })
          }
        />
      </label>

      <div className="node-inspector__actions">
        <Button
          variant="danger"
          onClick={() => dispatch({ type: "diagram/deleteSelection" })}
        >
          Delete node
        </Button>
      </div>
    </Panel>
  );
}
