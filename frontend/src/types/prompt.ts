/**
 * Workflow prompt contract (frontend-plan.md §6.3).
 *
 * The prompt is the MVP's final artifact: `Diagram + Description -> Intent
 * Graph -> Generated Workflow Prompt`. Rendering both a copyable `text` and
 * an optional structured `sections` breakdown lets the UI show a usable
 * prompt now and a traceable, section-anchored view as the backend enriches
 * output — without a later type change.
 */

import type { SourceRef } from "./intent";

/** One labeled chunk of a generated prompt, optionally traceable to the graph. */
export interface PromptSection {
  /** e.g. "Roles", "Execution Order", "Rules". */
  title: string;
  body: string;
  /** Which graph elements produced this section (explainability). */
  sourceRefs?: SourceRef[];
}

/** A generated workflow prompt. */
export interface WorkflowPrompt {
  /** The full generated prompt, ready to copy. Always present. */
  text: string;
  /** Optional structured breakdown for traceability/anchored rendering. */
  sections?: PromptSection[];
}
