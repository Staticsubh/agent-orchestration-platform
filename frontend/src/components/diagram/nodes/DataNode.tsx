"use client";

/**
 * Data node — an input / output data artifact moving through the workflow
 * (frontend-plan.md §4.2; see the kind table in src/types/diagram.ts).
 *
 * Maps later to an output (if terminal) or a workflow step — never an actor.
 * Same handle layout as a step (target Top, source Bottom), but rendered with
 * a dashed border (see `.wf-node--data` in globals.css) so artifacts read as
 * passive data, distinct from the solid cards used for work.
 */

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { DiagramNode } from "@/types/diagram";

export function DataNode({ data, selected }: NodeProps<DiagramNode>) {
  return (
    <div
      className={selected ? "wf-node wf-node--data is-selected" : "wf-node wf-node--data"}
    >
      <Handle type="target" position={Position.Top} />
      <div className="wf-node__kind">Data</div>
      <div className="wf-node__label">{data.label || "Data artifact"}</div>
      {data.notes ? <div className="wf-node__notes">{data.notes}</div> : null}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
