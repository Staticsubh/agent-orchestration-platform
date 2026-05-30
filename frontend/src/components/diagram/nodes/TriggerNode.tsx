"use client";

/**
 * Trigger node — an event or schedule that starts the workflow
 * (frontend-plan.md §4.2; see the kind table in src/types/diagram.ts).
 *
 * Like the Start marker, this is an entry point that anchors ordering only
 * (the interpreter maps it to nothing, never an actor). It renders as a compact
 * pill "terminal" (reusing `.wf-node--terminal`) with its own `.wf-node--trigger`
 * color, and — being an initiator — has a source handle (Bottom) but NO target
 * handle.
 */

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { DiagramNode } from "@/types/diagram";

export function TriggerNode({ data, selected }: NodeProps<DiagramNode>) {
  return (
    <div
      className={
        selected
          ? "wf-node wf-node--terminal wf-node--trigger is-selected"
          : "wf-node wf-node--terminal wf-node--trigger"
      }
    >
      {/* A trigger initiates the flow: outgoing only, no target. */}
      <div className="wf-node__kind">Trigger</div>
      <div className="wf-node__label">{data.label || "Trigger"}</div>
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
