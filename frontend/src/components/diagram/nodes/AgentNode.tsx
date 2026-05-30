"use client";

/**
 * Agent node — an AI / LLM agent that performs a step (frontend-plan.md §4.2;
 * see the kind table in src/types/diagram.ts).
 *
 * Maps later to an actor ("<label> Agent"), the same mapping as a step. Same
 * handle layout as a step (target Top, source Bottom) so it can sit anywhere in
 * a chain, but visually distinguished (violet accent + a small agent glyph) so
 * AI-driven work reads differently from generic steps.
 */

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { DiagramNode } from "@/types/diagram";

export function AgentNode({ data, selected }: NodeProps<DiagramNode>) {
  return (
    <div className={selected ? "wf-node wf-node--agent is-selected" : "wf-node wf-node--agent"}>
      <Handle type="target" position={Position.Top} />
      <div className="wf-node__kind">Agent</div>
      <div className="wf-node__label">{data.label || "AI agent"}</div>
      {data.notes ? <div className="wf-node__notes">{data.notes}</div> : null}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
