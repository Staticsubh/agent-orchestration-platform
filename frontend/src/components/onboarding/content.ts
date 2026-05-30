/**
 * Onboarding & in-app help content (self-contained, data-only).
 *
 * This module is intentionally framework-neutral and side-effect-free: it
 * exports plain typed data that feeds the HowToUsePanel, future tooltips, and
 * the toolbar legend. The only import is the authoritative `DiagramNodeKind`
 * type — no React, no DOM, no side effects — so it stays safe to pull in
 * anywhere.
 *
 * NODE KINDS:
 *   `HelpNodeKind` is now an alias of the authoritative `DiagramNodeKind`
 *   (src/types/diagram.ts). Keeping help keyed by that type means
 *   `NODE_KIND_HELP` is a TOTAL record over every node kind: adding a kind to
 *   `DiagramNodeKind` is a compile error here until its help entry exists, so
 *   the toolbar legend and tooltips can never silently drift from the taxonomy.
 */

import type { DiagramNodeKind } from "@/types/diagram";

/**
 * The node taxonomy this help system documents — an alias of the authoritative
 * `DiagramNodeKind` union so the two can never diverge:
 *
 *   step     → an actor / unit of work
 *   decision → a branch or routing point (labeled outgoing edges = conditions)
 *   human    → a human review / approval checkpoint
 *   system   → an external system / tool / API the workflow calls
 *   data     → an input or output data artifact
 *   start    → the workflow entry marker
 *   end      → the workflow exit marker
 *   agent    → an AI / LLM agent that performs a step
 *   tool     → a tool or function an agent calls
 *   trigger  → an event or schedule that starts the workflow
 */
export type HelpNodeKind = DiagramNodeKind;

/** Friendly help for a single node kind. Tuned for tooltips + the legend. */
export interface NodeKindHelp {
  /** Display title, e.g. "Decision". */
  title: string;
  /** One short, friendly sentence. Keep <= ~140 chars (tooltip-sized). */
  description: string;
  /** A one-line concrete example to make the kind tangible. */
  example: string;
  /**
   * Short glyph shown in the legend / on a node chip when no icon is wired up
   * yet. A single letter or symbol — purely presentational.
   */
  glyph: string;
}

/**
 * Keyed help for every node kind. Descriptions stay concise so they can be
 * reused verbatim as tooltip bodies later.
 */
export const NODE_KIND_HELP: Record<HelpNodeKind, NodeKindHelp> = {
  step: {
    title: "Step",
    description:
      "An actor or unit of work — something that does a job and hands off to the next node.",
    example: "Research Agent collects competitor pricing.",
    glyph: "S",
  },
  decision: {
    title: "Decision",
    description:
      "A branch or routing point. Label each outgoing edge with the condition that takes you down that path.",
    example: "Classification → billing vs. technical.",
    glyph: "?",
  },
  human: {
    title: "Human review",
    description:
      "A checkpoint where a person reviews or approves before the workflow continues.",
    example: "A manager signs off before final approval.",
    glyph: "H",
  },
  system: {
    title: "System",
    description:
      "An external system, tool, or API the workflow calls out to for data or actions.",
    example: "Send an alert through the Slack API.",
    glyph: "{ }",
  },
  agent: {
    title: "Agent",
    description:
      "An AI or LLM agent that performs a step — reasons over inputs and hands off to the next node.",
    example: "A Research Agent summarizes competitor pricing.",
    glyph: "🤖",
  },
  tool: {
    title: "Tool",
    description:
      "A tool or function an agent calls to take an action or fetch data.",
    example: "A web-search tool the agent invokes.",
    glyph: "🔧",
  },
  data: {
    title: "Data",
    description:
      "An input or output data artifact that moves through the workflow.",
    example: "Extracted pricing table passed downstream.",
    glyph: "D",
  },
  start: {
    title: "Start",
    description: "The workflow entry marker — where the run begins.",
    example: "A daily schedule kicks the workflow off.",
    glyph: "▶",
  },
  trigger: {
    title: "Trigger",
    description:
      "An event or schedule that starts the workflow — the initiator that kicks off the run.",
    example: "A new support ticket arrives and starts the flow.",
    glyph: "⚡",
  },
  end: {
    title: "End",
    description: "The workflow exit marker — where the run completes.",
    example: "Sales team has been notified; done.",
    glyph: "■",
  },
};

/**
 * Stable display order for the legend (entry → work → exit reads naturally),
 * grouped: entry markers (start, trigger), then work (step/agent, system/tool,
 * decision, human), then output/exit (data, end).
 */
export const NODE_KIND_ORDER: readonly HelpNodeKind[] = [
  "start",
  "trigger",
  "step",
  "agent",
  "system",
  "tool",
  "decision",
  "human",
  "data",
  "end",
] as const;

/** A single step in the high-level "how this works" walkthrough. */
export interface TutorialStep {
  /** Stable id, handy for list keys and deep-linking later. */
  id: string;
  /** Short imperative title, e.g. "Draw the workflow". */
  title: string;
  /** 1-2 sentence explanation of what to do in this step. */
  body: string;
}

/**
 * The four-step flow: draw → describe → interpret → generate. Mirrors the
 * StageIndicator and the example structure in docs/examples.md.
 */
export const TUTORIAL_STEPS: readonly TutorialStep[] = [
  {
    id: "draw",
    title: "1. Draw the workflow",
    body: "Add nodes to the canvas for each part of your workflow, then connect them to show the order things happen. Use the node kinds below to mark steps, decisions, and human checkpoints.",
  },
  {
    id: "describe",
    title: "2. Describe it in plain words",
    body: "Write a short description of what the workflow should do, including any rules or conditions. The diagram shows structure; the description fills in the intent.",
  },
  {
    id: "interpret",
    title: "3. Interpret",
    body: 'Click "Interpret" to turn your diagram and description into an Intent Graph — a structured view of the goal, actors, dependencies, and rules. Review it and edit if needed.',
  },
  {
    id: "generate",
    title: "4. Generate the prompt",
    body: 'Click "Generate prompt" to produce a ready-to-use Workflow Prompt from the Intent Graph. Everything in the prompt traces back to something you drew or described.',
  },
] as const;

/** A node to draw in the worked example (kind + label + why it's there). */
export interface WalkthroughNode {
  /** Local id used to express connections within the walkthrough. */
  id: string;
  kind: HelpNodeKind;
  label: string;
  /** Optional one-line note explaining the node's role. */
  note?: string;
}

/** A directed connection between two walkthrough nodes (by local id). */
export interface WalkthroughEdge {
  from: string;
  to: string;
  /** Optional edge condition label (used for decision routing). */
  label?: string;
}

/**
 * A fully worked example users can follow end to end. Derived from
 * docs/examples.md → "Example 1: Competitor Monitoring". Kept as DATA so the
 * panel can render it and a future "load this example" action can seed the
 * canvas from the same source.
 */
export interface ExampleWalkthrough {
  /** Stable id for the example. */
  id: string;
  /** Display title, e.g. "Competitor Monitoring". */
  title: string;
  /** One-line summary of what the example demonstrates. */
  summary: string;
  /** Nodes to draw on the canvas. */
  nodes: readonly WalkthroughNode[];
  /** Connections between those nodes. */
  edges: readonly WalkthroughEdge[];
  /** The description text the user would type for this workflow. */
  description: string;
  /** Bullet points describing the Intent Graph to expect. */
  expectedGraph: readonly string[];
  /** The Workflow Prompt to expect, as a single block of text. */
  expectedPrompt: string;
}

/**
 * Competitor Monitoring — the canonical first example. Mirrors the structure
 * and expected outputs documented in docs/examples.md (Example 1).
 */
export const EXAMPLE_WALKTHROUGH: ExampleWalkthrough = {
  id: "competitor-monitoring",
  title: "Competitor Monitoring",
  summary:
    "A scheduled workflow that researches competitor pricing, validates it, and notifies sales on big changes.",
  nodes: [
    {
      id: "research",
      kind: "step",
      label: "Research",
      note: "Collect competitor pricing.",
    },
    {
      id: "validation",
      kind: "step",
      label: "Validation",
      note: "Validate extracted pricing before comparison.",
    },
    {
      id: "notification",
      kind: "step",
      label: "Notification",
      note: "Notify sales when the rule fires.",
    },
  ],
  edges: [
    { from: "research", to: "validation" },
    { from: "validation", to: "notification" },
  ],
  description:
    "Monitor competitor pricing daily. Validate extracted pricing before comparison. Notify the sales team if pricing changes exceed 10%.",
  expectedGraph: [
    "Goal: Competitor Monitoring.",
    "Actors: Research Agent, Validation Agent, Notification Agent.",
    "Dependencies: Research → Validation → Notification.",
    "Rule: price_change > 10%.",
    "Schedule: daily.",
  ],
  expectedPrompt: `Create a workflow that monitors competitor pricing daily.

Research Agent:
- Collect competitor pricing information.

Validation Agent:
- Validate extracted pricing.

Notification Agent:
- Notify sales when pricing changes exceed 10%.

Execution Order:
Research → Validation → Notification`,
};
