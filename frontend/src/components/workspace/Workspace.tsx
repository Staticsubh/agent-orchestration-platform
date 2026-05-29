"use client";

/**
 * Workspace shell (frontend-plan.md §3, §4.1).
 *
 * The single-screen, three-stage layout:
 *   - Author column: the React Flow canvas (draw the diagram) plus the
 *     workflow description panel beneath it.
 *   - Output column: the Intent Graph panel and the Workflow Prompt panel.
 *
 * <ReactFlowProvider> wraps the canvas subtree so React Flow hooks
 * (useReactFlow, fitView) are available to the toolbar and inspector without
 * prop drilling (§4.1).
 */

import { ReactFlowProvider } from "@xyflow/react";

import { DiagramCanvas } from "@/components/diagram/DiagramCanvas";
import { DescriptionPanel } from "@/components/description/DescriptionPanel";
import { IntentGraphPanel } from "@/components/intent-graph/IntentGraphPanel";
import { PromptPanel } from "@/components/prompt/PromptPanel";
import { WorkspaceHeader } from "./WorkspaceHeader";

export function Workspace() {
  return (
    <div className="workspace">
      <WorkspaceHeader />

      <div className="workspace__grid">
        <section className="workspace__column workspace__column--author" aria-label="Author">
          <div className="workspace__canvas">
            <ReactFlowProvider>
              <DiagramCanvas />
            </ReactFlowProvider>
          </div>
          <div className="workspace__description">
            <DescriptionPanel />
          </div>
        </section>

        <section className="workspace__column workspace__column--output" aria-label="Output">
          <IntentGraphPanel />
          <PromptPanel />
        </section>
      </div>
    </div>
  );
}
