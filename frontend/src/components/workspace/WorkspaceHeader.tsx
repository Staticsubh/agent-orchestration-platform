"use client";

/**
 * Workspace header (frontend-plan.md §3).
 *
 * Title, stage indicator, and the primary "Interpret diagram" action — the
 * transition from the Author stage to the Interpret stage. The button is
 * disabled until the diagram is interpretable (>=1 node, no blocking
 * validation errors, not already loading).
 */

import { Button } from "@/components/common/Button";
import { useWorkspaceSelector } from "@/state/WorkspaceProvider";
import { canInterpret, isGraphStale } from "@/state/selectors";
import { useGenerateIntentGraph } from "@/state/hooks";
import { StageIndicator } from "./StageIndicator";

export function WorkspaceHeader() {
  const ready = useWorkspaceSelector(canInterpret);
  const loading = useWorkspaceSelector((s) => s.intentGraph.status === "loading");
  const hasGraph = useWorkspaceSelector((s) => s.intentGraph.data != null);
  const stale = useWorkspaceSelector(isGraphStale);
  const interpret = useGenerateIntentGraph();

  // Label reflects whether this is the first interpretation or a refresh.
  const label = hasGraph ? (stale ? "Re-interpret diagram" : "Interpret again") : "Interpret diagram";

  return (
    <header className="workspace-topbar">
      <div className="workspace-topbar__titles">
        <p className="eyebrow">Intent-to-Agent Orchestration</p>
        <h1 className="workspace-topbar__title">Intent Graph Workspace</h1>
      </div>

      <StageIndicator />

      <div className="workspace-topbar__actions">
        <Button variant="primary" onClick={interpret} busy={loading} disabled={!ready}>
          {label}
        </Button>
      </div>
    </header>
  );
}
