"use client";

/**
 * Human node — a human review / approval checkpoint (frontend-plan.md §4.2).
 *
 * Maps later to humanCheckpoints (e.g. the Compliance Review approval step in
 * docs/examples.md). Same handle layout as a step so it can sit in a chain,
 * but visually distinguished to make human-in-the-loop points obvious.
 */

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { DiagramNode } from "@/types/diagram";

export function HumanNode({ data, selected }: NodeProps<DiagramNode>) {
  return (
    <div
      className={selected ? "wf-node wf-node--human is-selected" : "wf-node wf-node--human"}
    >
      <Handle type="target" position={Position.Top} />
      <div className="wf-node__kind">Human review</div>
      <div className="wf-node__label">{data.label || "Human review"}</div>
      {data.notes ? <div className="wf-node__notes">{data.notes}</div> : null}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
