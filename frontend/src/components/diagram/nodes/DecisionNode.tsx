"use client";

/**
 * Decision node — a branch / routing point (frontend-plan.md §4.2).
 *
 * Maps later to routingRules. One incoming handle (top) and two source
 * handles (left/right) to suggest divergent branches, mirroring the support
 * routing example (Classification -> Billing / Technical) in docs/examples.md.
 * Branch conditions are captured on the outgoing edges, not the node.
 */

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { DiagramNode } from "@/types/diagram";

export function DecisionNode({ data, selected }: NodeProps<DiagramNode>) {
  return (
    <div
      className={
        selected ? "wf-node wf-node--decision is-selected" : "wf-node wf-node--decision"
      }
    >
      <Handle type="target" position={Position.Top} />
      <div className="wf-node__kind">Decision</div>
      <div className="wf-node__label">{data.label || "Decision"}</div>
      {data.notes ? <div className="wf-node__notes">{data.notes}</div> : null}
      {/* Two branch outputs; ids let edges attach to a specific side. */}
      <Handle type="source" position={Position.Left} id="branch-a" />
      <Handle type="source" position={Position.Right} id="branch-b" />
    </div>
  );
}
