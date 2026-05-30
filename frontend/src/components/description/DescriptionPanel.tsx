"use client";

/**
 * Workflow description panel (frontend-plan.md §2, §3).
 *
 * The natural-language intent input. Together with the diagram it forms the
 * interpretation request (`InterpretDiagramRequest`). Editing it marks any
 * existing Intent Graph stale (handled in the store via `description/setText`).
 *
 * Guidance text steers users toward describing MEANING (goals, rules, who does
 * what, where humans review) rather than restating the diagram boxes — that is
 * what produces a good Intent Graph (see docs/examples.md "User Description").
 */

import { Panel } from "@/components/common/Panel";
import { useWorkspaceDispatch, useWorkspaceSelector } from "@/state/WorkspaceProvider";

const PROMPTS = [
  "What is the workflow trying to accomplish?",
  "Who or what performs each step?",
  "What rules or conditions drive decisions?",
  "Where is human review or approval required?",
];

export function DescriptionPanel() {
  const dispatch = useWorkspaceDispatch();
  const text = useWorkspaceSelector((s) => s.description.text);

  return (
    <Panel
      title="Workflow description"
      headerSlot={
        <span className="char-count" aria-live="polite">
          {text.trim().length} chars
        </span>
      }
    >
      <p className="panel__hint">
        Describe the business workflow in plain language. Focus on intent, not
        layout — the diagram already captures structure.
      </p>

      <label className="field">
        <span className="sr-only">Workflow description</span>
        <textarea
          className="description-input"
          value={text}
          onChange={(e) => dispatch({ type: "description/setText", text: e.target.value })}
          placeholder="e.g. Monitor competitor pricing daily. Validate extracted pricing before comparison. Notify the sales team if pricing changes exceed 10%."
          aria-describedby="description-prompts"
          rows={8}
        />
      </label>

      <details id="description-prompts" className="description-prompts">
        <summary className="description-prompts__summary">Consider covering</summary>
        <ul>
          {PROMPTS.map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
      </details>
    </Panel>
  );
}
