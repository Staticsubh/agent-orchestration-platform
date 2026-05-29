"use client";

/**
 * Prompt panel — the "Generate" stage output (frontend-plan.md §3, §7.5).
 *
 * Renders the generated workflow prompt with a copy affordance and, when the
 * backend supplies them, structured section anchors (traceability). Shows a
 * staleness banner when the underlying graph changed after generation.
 */

import { useCallback, useState } from "react";

import { Panel } from "@/components/common/Panel";
import { Button } from "@/components/common/Button";
import { AsyncBoundary } from "@/components/common/AsyncBoundary";
import { EmptyState } from "@/components/common/EmptyState";
import { useWorkspaceSelector } from "@/state/WorkspaceProvider";
import { isPromptStale } from "@/state/selectors";
import { useGeneratePrompt } from "@/state/hooks";

export function PromptPanel() {
  const promptSlice = useWorkspaceSelector((s) => s.prompt);
  const stale = useWorkspaceSelector(isPromptStale);
  const generatePrompt = useGeneratePrompt();

  const [copied, setCopied] = useState(false);

  const handleCopy = useCallback(async () => {
    const text = promptSlice.data?.text;
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard can be unavailable (insecure context); fail quietly.
      setCopied(false);
    }
  }, [promptSlice.data]);

  return (
    <Panel
      title="Workflow prompt"
      headerSlot={
        promptSlice.data ? (
          <div className="panel__actions">
            <Button variant="secondary" onClick={handleCopy}>
              {copied ? "Copied" : "Copy"}
            </Button>
            <Button
              variant="ghost"
              onClick={generatePrompt}
              busy={promptSlice.status === "loading"}
            >
              Regenerate
            </Button>
          </div>
        ) : null
      }
    >
      {stale && promptSlice.data ? (
        <div className="banner banner--warning" role="status">
          <span>This prompt is out of date with the Intent Graph.</span>
          <Button
            variant="secondary"
            onClick={generatePrompt}
            busy={promptSlice.status === "loading"}
          >
            Regenerate
          </Button>
        </div>
      ) : null}

      <AsyncBoundary
        status={promptSlice.status}
        error={promptSlice.error}
        onRetry={generatePrompt}
        keepContentVisible={promptSlice.data != null}
        idle={
          <EmptyState
            title="No prompt yet."
            hint="Generate an Intent Graph first, then create a workflow prompt from it."
          />
        }
        loadingLabel="Generating prompt…"
      >
        {promptSlice.data ? (
          promptSlice.data.sections?.length ? (
            <div className="prompt-sections">
              {promptSlice.data.sections.map((section, i) => (
                <section key={`${section.title}-${i}`} className="prompt-section">
                  <h4 className="prompt-section__title">{section.title}</h4>
                  <pre className="prompt-section__body">{section.body}</pre>
                </section>
              ))}
            </div>
          ) : (
            <pre className="prompt-text">{promptSlice.data.text}</pre>
          )
        ) : null}
      </AsyncBoundary>
    </Panel>
  );
}
