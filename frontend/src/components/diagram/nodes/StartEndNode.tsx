"use client";

/**
 * Start / End terminal nodes — the workflow entry and exit markers
 * (frontend-plan.md §4.2; see the kind table in src/types/diagram.ts).
 *
 * Both are anchors-only: they carry no semantic actor (the interpreter maps
 * them to nothing, using them only to anchor ordering). They render as compact
 * pill "terminals" rather than full cards, via `.wf-node--start` /
 * `.wf-node--end` in globals.css.
 *
 * One component serves both kinds because they differ only in label and handle
 * placement:
 *   - start: an entry point — NO target handle, only a source (Bottom).
 *   - end:   an exit point  — only a target (Top), NO source handle.
 *
 * `data.kind` is the source of truth (it always matches the registry key the
 * node was created under), so the same component is registered for both keys.
 */

import { Handle, Position, type NodeProps } from "@xyflow/react";

import type { DiagramNode } from "@/types/diagram";

export function StartEndNode({ data, selected }: NodeProps<DiagramNode>) {
  const isEnd = data.kind === "end";
  const modifier = isEnd ? "wf-node--end" : "wf-node--start";
  const kindLabel = isEnd ? "End" : "Start";
  const fallbackLabel = isEnd ? "End" : "Start";

  return (
    <div
      className={
        selected
          ? `wf-node wf-node--terminal ${modifier} is-selected`
          : `wf-node wf-node--terminal ${modifier}`
      }
    >
      {/* End is an exit point: incoming only. Start is an entry point: no target. */}
      {isEnd ? <Handle type="target" position={Position.Top} /> : null}
      <div className="wf-node__kind">{kindLabel}</div>
      <div className="wf-node__label">{data.label || fallbackLabel}</div>
      {/* Start is an entry point: outgoing only. End has no source. */}
      {isEnd ? null : <Handle type="source" position={Position.Bottom} />}
    </div>
  );
}
