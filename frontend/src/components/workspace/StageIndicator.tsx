"use client";

/**
 * Stage indicator (frontend-plan.md §2).
 *
 * Shows the linear, revisitable flow: Author -> Interpret -> Generate, with
 * the current/complete/stale status of each stage. Staleness is surfaced so
 * the user sees when a downstream artifact no longer matches its input.
 */

import { useWorkspaceSelector } from "@/state/WorkspaceProvider";
import { isGraphStale, isPromptStale } from "@/state/selectors";

type StageStatus = "todo" | "active" | "done" | "stale";

function statusLabel(status: StageStatus): string {
  switch (status) {
    case "done":
      return "done";
    case "stale":
      return "out of date";
    case "active":
      return "in progress";
    default:
      return "";
  }
}

export function StageIndicator() {
  const hasNodes = useWorkspaceSelector((s) => s.diagram.nodes.length > 0);
  const graph = useWorkspaceSelector((s) => s.intentGraph.data);
  const prompt = useWorkspaceSelector((s) => s.prompt.data);
  const graphStale = useWorkspaceSelector(isGraphStale);
  const promptStale = useWorkspaceSelector(isPromptStale);

  const authorStatus: StageStatus = hasNodes ? "done" : "active";
  const interpretStatus: StageStatus = graph
    ? graphStale
      ? "stale"
      : "done"
    : hasNodes
      ? "active"
      : "todo";
  const generateStatus: StageStatus = prompt
    ? promptStale
      ? "stale"
      : "done"
    : graph
      ? "active"
      : "todo";

  const stages: { key: string; label: string; status: StageStatus }[] = [
    { key: "author", label: "Author", status: authorStatus },
    { key: "interpret", label: "Interpret", status: interpretStatus },
    { key: "generate", label: "Generate", status: generateStatus },
  ];

  return (
    <ol className="stage-indicator" aria-label="Workflow stages">
      {stages.map((stage, i) => (
        <li
          key={stage.key}
          className={`stage stage--${stage.status}`}
          aria-current={stage.status === "active" ? "step" : undefined}
        >
          <span className="stage__index">{i + 1}</span>
          <span className="stage__label">{stage.label}</span>
          {statusLabel(stage.status) ? (
            <span className="stage__status">{statusLabel(stage.status)}</span>
          ) : null}
        </li>
      ))}
    </ol>
  );
}
