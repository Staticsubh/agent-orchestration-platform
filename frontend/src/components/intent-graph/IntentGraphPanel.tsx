"use client";

/**
 * Intent Graph panel (frontend-plan.md §3, §5, §7.5).
 *
 * Container for the durable artifact: handles the async lifecycle, the
 * structured-view <-> raw-JSON-edit toggle (the human-editing requirement
 * from docs/mvp.md), the staleness banner, and triggering interpretation /
 * prompt generation.
 *
 * Editing approach for the MVP: a raw-JSON editor. It is the simplest robust
 * way to make the whole graph editable without building a bespoke form per
 * section shape (the schema is not frozen — see §6.1). Per-section inline
 * editing is a deferred enhancement. Invalid JSON is rejected with an inline
 * message; valid edits dispatch `graph/edited`, which marks the prompt stale.
 */

import { useEffect, useState } from "react";

import type { IntentGraph } from "@/types/intent";
import { Panel } from "@/components/common/Panel";
import { Button } from "@/components/common/Button";
import { AsyncBoundary } from "@/components/common/AsyncBoundary";
import { EmptyState } from "@/components/common/EmptyState";
import { useWorkspaceSelector, useWorkspaceDispatch } from "@/state/WorkspaceProvider";
import { canGeneratePrompt, isGraphStale } from "@/state/selectors";
import { useGenerateIntentGraph, useGeneratePrompt } from "@/state/hooks";
import { IntentGraphView } from "./IntentGraphView";

export function IntentGraphPanel() {
  const dispatch = useWorkspaceDispatch();
  const graphSlice = useWorkspaceSelector((s) => s.intentGraph);
  const stale = useWorkspaceSelector(isGraphStale);
  const promptReady = useWorkspaceSelector(canGeneratePrompt);

  const interpret = useGenerateIntentGraph();
  const generatePrompt = useGeneratePrompt();

  const [editing, setEditing] = useState(false);

  return (
    <Panel
      title="Intent Graph"
      headerSlot={
        graphSlice.data ? (
          <div className="panel__actions">
            <Button
              variant="ghost"
              onClick={() => setEditing((v) => !v)}
              aria-pressed={editing}
            >
              {editing ? "View" : "Edit JSON"}
            </Button>
            {graphSlice.edited && !editing ? (
              <span className="badge badge--info">edited</span>
            ) : null}
          </div>
        ) : null
      }
    >
      {stale && graphSlice.data ? (
        <div className="banner banner--warning" role="status">
          <span>This graph is out of date with the diagram or description.</span>
          <Button variant="secondary" onClick={interpret} busy={graphSlice.status === "loading"}>
            Re-interpret
          </Button>
        </div>
      ) : null}

      <AsyncBoundary
        status={graphSlice.status}
        error={graphSlice.error}
        onRetry={interpret}
        keepContentVisible={graphSlice.data != null}
        idle={
          <EmptyState
            title="No Intent Graph yet."
            hint="Draw a diagram and describe the workflow, then interpret it to generate the semantic graph."
          />
        }
        loadingLabel="Interpreting diagram…"
      >
        {graphSlice.data ? (
          editing ? (
            <GraphJsonEditor
              graph={graphSlice.data}
              onCommit={(graph) => {
                dispatch({ type: "graph/edited", graph });
                setEditing(false);
              }}
              onCancel={() => setEditing(false)}
            />
          ) : (
            <IntentGraphView graph={graphSlice.data} />
          )
        ) : null}
      </AsyncBoundary>

      {graphSlice.data && !editing ? (
        <div className="panel__footer">
          <Button
            variant="primary"
            onClick={generatePrompt}
            disabled={!promptReady}
          >
            Generate prompt
          </Button>
        </div>
      ) : null}
    </Panel>
  );
}

/**
 * Raw-JSON editor for the whole graph. Parses on commit; rejects invalid JSON
 * and graphs missing the required `goal`. Re-seeds when the upstream graph
 * changes (e.g. a re-interpret) so the editor never shows stale text.
 */
function GraphJsonEditor({
  graph,
  onCommit,
  onCancel,
}: {
  graph: IntentGraph;
  onCommit: (graph: IntentGraph) => void;
  onCancel: () => void;
}) {
  const [text, setText] = useState(() => JSON.stringify(graph, null, 2));
  const [error, setError] = useState<string | null>(null);

  // Keep the editor text in sync if the source graph is replaced.
  useEffect(() => {
    setText(JSON.stringify(graph, null, 2));
    setError(null);
  }, [graph]);

  function handleCommit() {
    let parsed: unknown;
    try {
      parsed = JSON.parse(text);
    } catch {
      setError("Invalid JSON. Fix the syntax and try again.");
      return;
    }
    if (
      typeof parsed !== "object" ||
      parsed === null ||
      typeof (parsed as { goal?: unknown }).goal !== "string"
    ) {
      setError('The graph must be an object with a string "goal".');
      return;
    }
    // Ensure the version discriminator stays present.
    const next = { version: "v0", ...(parsed as object) } as IntentGraph;
    onCommit(next);
  }

  return (
    <div className="graph-editor">
      <textarea
        className="graph-editor__input"
        value={text}
        onChange={(e) => setText(e.target.value)}
        spellCheck={false}
        aria-label="Intent Graph JSON"
        rows={16}
      />
      {error ? (
        <p className="graph-editor__error" role="alert">
          {error}
        </p>
      ) : null}
      <div className="graph-editor__actions">
        <Button variant="primary" onClick={handleCommit}>
          Save changes
        </Button>
        <Button variant="ghost" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </div>
  );
}
