"use client";

/**
 * System node — an external system / tool / API the workflow calls out to
 * (frontend-plan.md §4.2; see the kind table in src/types/diagram.ts).
 *
 * Maps later to an actor (the label is used as-is, with no "Agent" suffix).
 * Same handle layout as a step (target Top, source Bottom) so it can sit
 * anywhere in a chain, but visually distinguished (cyan accent) so external
 * dependencies read differently from owned work.
 */

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { DiagramNode } from "@/types/diagram";

export function SystemNode({ data, selected }: NodeProps<DiagramNode>) {
  return (
    <div
      className={selected ? "wf-node wf-node--system is-selected" : "wf-node wf-node--system"}
    >
      <Handle type="target" position={Position.Top} />
      <div className="wf-node__kind">System</div>
      <div className="wf-node__label">{data.label || "External system"}</div>
      {data.notes ? <div className="wf-node__notes">{data.notes}</div> : null}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
