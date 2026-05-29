/**
 * Edge type registry (frontend-plan.md §4.2).
 *
 * The MVP uses React Flow's built-in default edge, so this registry starts
 * empty. It exists to reserve the seam for labeled/conditional edges when
 * routing rules need them (branch conditions). Like nodeTypes, it must be a
 * stable module-level constant.
 *
 * TODO(routing): add a custom labeled edge type here when branch conditions
 * are authored on edges (see DiagramEdgeData.label).
 */

import type { EdgeTypes } from "@xyflow/react";

export const edgeTypes: EdgeTypes = {};
