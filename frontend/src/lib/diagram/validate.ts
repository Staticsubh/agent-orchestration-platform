/**
 * Client-side diagram validation (frontend-plan.md §4.3).
 *
 * Validation is advisory and surfaced in the toolbar. Warnings never block;
 * `errors` are "blocking" only in the sense that `canInterpret` (selectors)
 * requires zero of them before allowing interpretation. Rules are kept small
 * and obvious for the MVP — just enough to keep the diagram meaningful.
 */

import type { DiagramEdge, DiagramNode } from "@/types/diagram";

export interface ValidationIssue {
  /** Stable code for tests/telemetry, e.g. "empty_label". */
  code: string;
  message: string;
  /** The offending node/edge id, when the issue is element-specific. */
  elementId?: string;
}

export interface ValidationResult {
  errors: ValidationIssue[];
  warnings: ValidationIssue[];
}

/**
 * Run all MVP validation rules over the current diagram.
 *
 * Errors (block interpretation):
 *   - empty_label:   a node has no label text.
 * Warnings (advisory only):
 *   - no_nodes:      canvas is empty.
 *   - orphan_node:   a node has no connected edges (only when >1 node).
 *   - no_start:      every node has an incoming edge (no clear entry point).
 */
export function validateDiagram(
  nodes: DiagramNode[],
  edges: DiagramEdge[]
): ValidationResult {
  const errors: ValidationIssue[] = [];
  const warnings: ValidationIssue[] = [];

  if (nodes.length === 0) {
    warnings.push({
      code: "no_nodes",
      message: "The canvas is empty. Add a node to describe a workflow step.",
    });
    return { errors, warnings };
  }

  // Error: empty labels make the node semantically meaningless.
  for (const node of nodes) {
    if (!node.data.label || node.data.label.trim().length === 0) {
      errors.push({
        code: "empty_label",
        message: "A node is missing a label.",
        elementId: node.id,
      });
    }
  }

  // Connectivity-derived warnings, only meaningful with more than one node.
  if (nodes.length > 1) {
    const connected = new Set<string>();
    const hasIncoming = new Set<string>();
    for (const edge of edges) {
      connected.add(edge.source);
      connected.add(edge.target);
      hasIncoming.add(edge.target);
    }

    for (const node of nodes) {
      if (!connected.has(node.id)) {
        warnings.push({
          code: "orphan_node",
          message: `"${node.data.label || node.id}" is not connected to anything.`,
          elementId: node.id,
        });
      }
    }

    const hasStart = nodes.some((node) => !hasIncoming.has(node.id));
    if (!hasStart) {
      warnings.push({
        code: "no_start",
        message:
          "No clear starting step: every node has an incoming connection.",
      });
    }
  }

  return { errors, warnings };
}
