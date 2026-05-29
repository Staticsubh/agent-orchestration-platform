/**
 * Node type registry (frontend-plan.md §4.2).
 *
 * React Flow requires `nodeTypes` to be referentially STABLE — defining it
 * inline on every render causes node remounts and console warnings. So this is
 * a module-level constant. Keys match DiagramNodeKind and the `type` field set
 * on nodes in the store (workspaceStore.makeNode).
 */

import type { NodeTypes } from "@xyflow/react";

import { DecisionNode } from "./DecisionNode";
import { HumanNode } from "./HumanNode";
import { StepNode } from "./StepNode";

export const nodeTypes: NodeTypes = {
  step: StepNode,
  decision: DecisionNode,
  human: HumanNode,
};
