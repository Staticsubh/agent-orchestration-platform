/**
 * Node type registry (frontend-plan.md §4.2).
 *
 * React Flow requires `nodeTypes` to be referentially STABLE — defining it
 * inline on every render causes node remounts and console warnings. So this is
 * a module-level constant. Keys match DiagramNodeKind and the `type` field set
 * on nodes in the store (workspaceStore.makeNode).
 */

import type { NodeTypes } from "@xyflow/react";

import { AgentNode } from "./AgentNode";
import { DataNode } from "./DataNode";
import { DecisionNode } from "./DecisionNode";
import { HumanNode } from "./HumanNode";
import { StartEndNode } from "./StartEndNode";
import { StepNode } from "./StepNode";
import { SystemNode } from "./SystemNode";
import { ToolNode } from "./ToolNode";
import { TriggerNode } from "./TriggerNode";

export const nodeTypes: NodeTypes = {
  step: StepNode,
  decision: DecisionNode,
  human: HumanNode,
  system: SystemNode,
  data: DataNode,
  // Start and End share one terminal component; it branches on data.kind.
  start: StartEndNode,
  end: StartEndNode,
  agent: AgentNode,
  tool: ToolNode,
  trigger: TriggerNode,
};
