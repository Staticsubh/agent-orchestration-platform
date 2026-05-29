/**
 * Mock API adapter (frontend-plan.md §7.2).
 *
 * Returns deterministic fixtures so the full UI loop (loading -> graph render
 * -> edit -> prompt) is exercisable end-to-end BEFORE the backend exists.
 * This is the default adapter for the MVP (NEXT_PUBLIC_API_MODE defaults to
 * "mock"), and it doubles as living fixtures for the eventual real contract.
 *
 * The fixtures are the EXACT example graphs/prompts from docs/examples.md,
 * already normalized to the frontend camelCase IntentGraph shape. A simple
 * keyword heuristic on the description picks which example to return, with a
 * generic fallback synthesized from the diagram so any drawn workflow still
 * produces a sensible result.
 *
 * NOTE: This is a stand-in, not real interpretation. The backend is out of
 * scope for the MVP (see CLAUDE.md / docs/mvp.md).
 */

import type {
  GeneratePromptRequest,
  GeneratePromptResponse,
  InterpretDiagramRequest,
  InterpretDiagramResponse,
} from "@/types/api";
import type { IntentGraph } from "@/types/intent";
import type { WorkflowPrompt } from "@/types/prompt";

/** Simulated latency so loading states are visible during development. */
const MOCK_LATENCY_MS = 600;

interface MockExample {
  /** Lowercased keywords matched against the description. */
  keywords: string[];
  graph: IntentGraph;
}

/** Fixtures transcribed from docs/examples.md (camelCase-normalized). */
const EXAMPLES: MockExample[] = [
  {
    // Example 1: Competitor Monitoring
    keywords: ["competitor", "pricing", "monitor", "sales"],
    graph: {
      version: "v0",
      goal: "Competitor Monitoring",
      actors: [
        { name: "Research Agent", responsibility: "Collect competitor pricing" },
        { name: "Validation Agent", responsibility: "Validate extracted pricing" },
        { name: "Notification Agent", responsibility: "Notify sales team" },
      ],
      dependencies: [
        { from: "Research Agent", to: "Validation Agent" },
        { from: "Validation Agent", to: "Notification Agent" },
      ],
      rules: ["price_change > 10%"],
      schedule: "daily",
    },
  },
  {
    // Example 2: Customer Support Routing
    keywords: ["support", "route", "routing", "billing", "technical", "classify"],
    graph: {
      version: "v0",
      goal: "Customer Support Routing",
      actors: [
        { name: "Classification Agent" },
        { name: "Billing Agent" },
        { name: "Technical Agent" },
      ],
      routingRules: [
        { condition: "billing", target: "Billing Agent" },
        { condition: "technical", target: "Technical Agent" },
      ],
      constraints: ["urgent_requests_prioritized"],
    },
  },
  {
    // Example 3: Compliance Review
    keywords: ["compliance", "document", "review", "approval", "approve"],
    graph: {
      version: "v0",
      goal: "Compliance Review",
      actors: [{ name: "Review Agent" }, { name: "Human Approver" }],
      humanCheckpoints: [{ stage: "Approval" }],
      workflowSteps: ["Document Upload", "Review", "Approval"],
    },
  },
  {
    // Example 4: Research and Reporting
    keywords: ["research", "fact", "summary", "report", "executive", "trends"],
    graph: {
      version: "v0",
      goal: "Industry Research Reporting",
      actors: [
        { name: "Research Agent" },
        { name: "Fact Checking Agent" },
        { name: "Reporting Agent" },
      ],
      output: { type: "Executive Summary" },
    },
  },
];

function delay<T>(value: T, ms = MOCK_LATENCY_MS): Promise<T> {
  return new Promise((resolve) => setTimeout(() => resolve(value), ms));
}

/** Score an example by how many of its keywords appear in the description. */
function scoreExample(example: MockExample, description: string): number {
  const text = description.toLowerCase();
  return example.keywords.reduce(
    (score, kw) => (text.includes(kw) ? score + 1 : score),
    0
  );
}

/**
 * Build a generic graph from the diagram when no example matches, so an
 * arbitrary drawn workflow still yields something inspectable. Each diagram
 * node becomes an actor; each edge becomes a dependency; decision/human
 * nodes contribute routing rules / human checkpoints.
 */
function synthesizeGraph(req: InterpretDiagramRequest): IntentGraph {
  const { diagram, description } = req;
  const labelById = new Map(diagram.nodes.map((n) => [n.id, n.label]));

  const actors = diagram.nodes
    .filter((n) => n.kind === "step")
    .map((n) => ({ name: n.label, responsibility: n.notes }));

  const dependencies = diagram.edges
    .map((e) => ({
      from: labelById.get(e.source) ?? e.source,
      to: labelById.get(e.target) ?? e.target,
    }))
    .filter((d) => d.from && d.to);

  const routingRules = diagram.nodes
    .filter((n) => n.kind === "decision")
    .flatMap((decision) =>
      diagram.edges
        .filter((e) => e.source === decision.id)
        .map((e) => ({
          condition: e.label ?? "case",
          target: labelById.get(e.target) ?? e.target,
        }))
    );

  const humanCheckpoints = diagram.nodes
    .filter((n) => n.kind === "human")
    .map((n) => ({ stage: n.label, note: n.notes }));

  // First sentence of the description, used as a readable goal fallback.
  const firstSentence = description.split(/[.\n]/)[0]?.trim();

  const graph: IntentGraph = {
    version: "v0",
    goal: firstSentence && firstSentence.length > 0 ? firstSentence : "Untitled Workflow",
  };
  if (actors.length) graph.actors = actors;
  if (dependencies.length) graph.dependencies = dependencies;
  if (routingRules.length) graph.routingRules = routingRules;
  if (humanCheckpoints.length) graph.humanCheckpoints = humanCheckpoints;
  return graph;
}

/** Mock interpretation: pick the best-matching example, else synthesize. */
export function mockInterpretDiagram(
  req: InterpretDiagramRequest
): Promise<InterpretDiagramResponse> {
  let best: MockExample | null = null;
  let bestScore = 0;
  for (const example of EXAMPLES) {
    const score = scoreExample(example, req.description);
    if (score > bestScore) {
      best = example;
      bestScore = score;
    }
  }

  const intentGraph = best ? best.graph : synthesizeGraph(req);
  return delay({ intentGraph });
}

/**
 * Mock prompt generation: render the Intent Graph into a structured,
 * copyable prompt. Mirrors the prompt style shown in docs/examples.md and
 * produces traceable `sections` alongside the flat `text`.
 */
export function mockGeneratePrompt(
  req: GeneratePromptRequest
): Promise<GeneratePromptResponse> {
  const g = req.intentGraph;
  const sections: WorkflowPrompt["sections"] = [];

  sections.push({
    title: "Goal",
    body: `Create a workflow for: ${g.goal}.`,
  });

  if (g.schedule) {
    sections.push({ title: "Schedule", body: `Run ${g.schedule}.` });
  }

  if (g.actors?.length) {
    const body = g.actors
      .map((a) =>
        a.responsibility ? `${a.name}:\n- ${a.responsibility}` : `${a.name}`
      )
      .join("\n\n");
    sections.push({ title: "Roles", body });
  }

  if (g.dependencies?.length) {
    const order = g.dependencies.map((d) => `${d.from} → ${d.to}`).join("\n");
    sections.push({ title: "Execution Order", body: order });
  }

  if (g.workflowSteps?.length) {
    sections.push({
      title: "Workflow",
      body: g.workflowSteps.join(" → "),
    });
  }

  if (g.routingRules?.length) {
    const body = g.routingRules
      .map((r) => `- If ${r.condition}, route to ${r.target}.`)
      .join("\n");
    sections.push({ title: "Routing Rules", body });
  }

  if (g.rules?.length) {
    sections.push({
      title: "Rules",
      body: g.rules.map((r) => `- ${r}`).join("\n"),
    });
  }

  if (g.constraints?.length) {
    sections.push({
      title: "Constraints",
      body: g.constraints.map((c) => `- ${c}`).join("\n"),
    });
  }

  if (g.humanCheckpoints?.length) {
    const body = g.humanCheckpoints
      .map((h) => (h.note ? `- ${h.stage}: ${h.note}` : `- ${h.stage}`))
      .join("\n");
    sections.push({ title: "Human Checkpoints", body });
  }

  if (g.output) {
    const body = g.output.notes
      ? `${g.output.type}\n- ${g.output.notes}`
      : g.output.type;
    sections.push({ title: "Output", body });
  }

  const text = sections.map((s) => `${s.title}\n${s.body}`).join("\n\n");
  return delay({ prompt: { text, sections } });
}
