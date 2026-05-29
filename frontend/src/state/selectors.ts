/**
 * Derived state (frontend-plan.md §5.4).
 *
 * Pure functions over WorkspaceState so components never recompute ad hoc and
 * the rules live in one place.
 */

import { validateDiagram, type ValidationResult } from "@/lib/diagram/validate";
import type { WorkspaceState } from "./workspaceStore";

/** Client-side validation of the current diagram. */
export function diagramValidation(state: WorkspaceState): ValidationResult {
  return validateDiagram(state.diagram.nodes, state.diagram.edges);
}

/**
 * Can the user interpret the diagram into an Intent Graph?
 * Requires >=1 node, zero blocking validation errors, and no in-flight call.
 */
export function canInterpret(state: WorkspaceState): boolean {
  if (state.diagram.nodes.length === 0) return false;
  if (state.intentGraph.status === "loading") return false;
  return diagramValidation(state).errors.length === 0;
}

/**
 * Can the user generate a prompt? Requires an existing graph and no in-flight
 * prompt call.
 */
export function canGeneratePrompt(state: WorkspaceState): boolean {
  return state.intentGraph.data != null && state.prompt.status !== "loading";
}

/** The graph is out of date relative to the diagram/description. */
export function isGraphStale(state: WorkspaceState): boolean {
  return state.meta.graphStale;
}

/** The prompt is out of date relative to the graph. */
export function isPromptStale(state: WorkspaceState): boolean {
  return state.meta.promptStale;
}

/** The currently selected diagram node, or null. */
export function selectedNode(state: WorkspaceState) {
  const { selectedId, nodes } = state.diagram;
  if (!selectedId) return null;
  return nodes.find((n) => n.id === selectedId) ?? null;
}
