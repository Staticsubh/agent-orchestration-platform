"use client";

/**
 * Step node — a unit of work / actor responsibility (frontend-plan.md §4.2).
 *
 * The default workflow node. Has a target handle (top, incoming) and a source
 * handle (bottom, outgoing) so it can sit anywhere in a chain. The visual is
 * deliberately plain; semantic payload lives in node.data, edited via the
 * NodeInspectorPanel.
 */

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { DiagramNode } from "@/types/diagram";

export function StepNode({ data, selected }: NodeProps<DiagramNode>) {
  return (
    <div className={selected ? "wf-node wf-node--step is-selected" : "wf-node wf-node--step"}>
      <Handle type="target" position={Position.Top} />
      <div className="wf-node__kind">Step</div>
      <div className="wf-node__label">{data.label || "Untitled step"}</div>
      {data.notes ? <div className="wf-node__notes">{data.notes}</div> : null}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
