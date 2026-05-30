"use client";

/**
 * Tool node — a tool or function an agent calls (frontend-plan.md §4.2; see the
 * kind table in src/types/diagram.ts).
 *
 * Maps later to an actor (the label is used as-is, with no "Agent" suffix),
 * the same mapping as a system. Same handle layout as a step (target Top,
 * source Bottom) so it can sit anywhere in a chain, but visually distinguished
 * (amber accent) so callable tools read differently from owned work.
 */

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { DiagramNode } from "@/types/diagram";

export function ToolNode({ data, selected }: NodeProps<DiagramNode>) {
  return (
    <div className={selected ? "wf-node wf-node--tool is-selected" : "wf-node wf-node--tool"}>
      <Handle type="target" position={Position.Top} />
      <div className="wf-node__kind">Tool</div>
      <div className="wf-node__label">{data.label || "Tool"}</div>
      {data.notes ? <div className="wf-node__notes">{data.notes}</div> : null}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
