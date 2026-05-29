"use client";

/**
 * Diagram toolbar (frontend-plan.md §4.3).
 *
 * Node CREATION lives here: one button per node kind dispatches
 * `diagram/addNode`. Also: fit-view (via useReactFlow), clear canvas, and an
 * advisory validation summary (errors block interpretation; warnings don't).
 *
 * Rendered as a React Flow <Panel> so it floats over the canvas and can call
 * useReactFlow().fitView (only available inside <ReactFlow>).
 */

import { Panel, useReactFlow } from "@xyflow/react";

import type { DiagramNodeKind } from "@/types/diagram";
import { NODE_KIND_LABELS } from "@/types/diagram";
import { Button } from "@/components/common/Button";
import { useWorkspaceDispatch, useWorkspaceSelector } from "@/state/WorkspaceProvider";
import { diagramValidation } from "@/state/selectors";

const NODE_KINDS: DiagramNodeKind[] = ["step", "decision", "human"];

export function DiagramToolbar() {
  const dispatch = useWorkspaceDispatch();
  const { fitView } = useReactFlow();
  const validation = useWorkspaceSelector(diagramValidation);
  const hasNodes = useWorkspaceSelector((s) => s.diagram.nodes.length > 0);

  return (
    <Panel position="top-left" className="diagram-toolbar">
      <div className="diagram-toolbar__group" role="group" aria-label="Add node">
        <span className="diagram-toolbar__label">Add</span>
        {NODE_KINDS.map((kind) => (
          <Button
            key={kind}
            variant="secondary"
            onClick={() => dispatch({ type: "diagram/addNode", kind })}
          >
            {NODE_KIND_LABELS[kind]}
          </Button>
        ))}
      </div>

      <div className="diagram-toolbar__group" role="group" aria-label="Canvas actions">
        <Button variant="ghost" onClick={() => fitView({ padding: 0.2 })}>
          Fit view
        </Button>
        <Button
          variant="ghost"
          onClick={() => dispatch({ type: "diagram/clear" })}
          disabled={!hasNodes}
        >
          Clear
        </Button>
      </div>

      {(validation.errors.length > 0 || validation.warnings.length > 0) && (
        <div className="diagram-toolbar__validation" aria-live="polite">
          {validation.errors.length > 0 && (
            <p className="validation validation--error">
              {validation.errors.length} issue
              {validation.errors.length > 1 ? "s" : ""} to fix before interpreting
            </p>
          )}
          {validation.warnings.length > 0 && (
            <ul className="validation validation--warning">
              {validation.warnings.map((w, i) => (
                <li key={`${w.code}-${i}`}>{w.message}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </Panel>
  );
}
