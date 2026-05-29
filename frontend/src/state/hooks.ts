"use client";

/**
 * Async action-creator hooks (frontend-plan.md §5.5).
 *
 * Reducers stay pure, so all side effects live here. Each hook:
 *   1. reads current state and builds the request (via serialize.ts),
 *   2. dispatches the "generateRequested" action,
 *   3. calls the typed API client (lib/api/endpoints),
 *   4. dispatches the "generateSucceeded" or "generateFailed" action.
 *
 * This is the single side-effecting seam, keeping data flow one-directional
 * and the reducer unit-testable.
 */

import { useCallback, useEffect, useRef } from "react";

import type { ApiError } from "@/types/api";
import { generatePrompt, interpretDiagram } from "@/lib/api-client";
import { serializeDiagram } from "@/lib/diagram/serialize";
import { useWorkspaceDispatch, useWorkspaceState } from "./WorkspaceProvider";

function asApiError(error: unknown): ApiError {
  if (
    typeof error === "object" &&
    error !== null &&
    "code" in error &&
    "message" in error
  ) {
    return error as ApiError;
  }
  return {
    code: "unknown_error",
    message: error instanceof Error ? error.message : "Something went wrong.",
  };
}

/**
 * Interpret the current diagram + description into an Intent Graph.
 *
 * Holds an AbortController so a stale in-flight request is cancelled if the
 * user triggers interpretation again before the first resolves (§7.2).
 */
export function useGenerateIntentGraph(): () => Promise<void> {
  const state = useWorkspaceState();
  const dispatch = useWorkspaceDispatch();
  const abortRef = useRef<AbortController | null>(null);

  // Cancel any in-flight request when the component using this hook unmounts.
  useEffect(() => () => abortRef.current?.abort(), []);

  return useCallback(async () => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    const diagram = serializeDiagram(state.diagram.nodes, state.diagram.edges);
    dispatch({ type: "graph/generateRequested" });

    try {
      const { intentGraph } = await interpretDiagram(
        { diagram, description: state.description.text },
        { signal: controller.signal }
      );
      if (controller.signal.aborted) return;
      dispatch({ type: "graph/generateSucceeded", graph: intentGraph });
    } catch (error) {
      const apiError = asApiError(error);
      // A cancelled request is not a user-facing failure; ignore it.
      if (apiError.code === "aborted" || controller.signal.aborted) return;
      dispatch({ type: "graph/generateFailed", error: apiError });
    }
  }, [state.diagram.nodes, state.diagram.edges, state.description.text, dispatch]);
}

/** Generate a workflow prompt from the current (possibly edited) graph. */
export function useGeneratePrompt(): () => Promise<void> {
  const state = useWorkspaceState();
  const dispatch = useWorkspaceDispatch();
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => () => abortRef.current?.abort(), []);

  return useCallback(async () => {
    const graph = state.intentGraph.data;
    if (!graph) return;

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    dispatch({ type: "prompt/generateRequested" });

    try {
      const { prompt } = await generatePrompt(
        { intentGraph: graph },
        { signal: controller.signal }
      );
      if (controller.signal.aborted) return;
      dispatch({ type: "prompt/generateSucceeded", prompt });
    } catch (error) {
      const apiError = asApiError(error);
      if (apiError.code === "aborted" || controller.signal.aborted) return;
      dispatch({ type: "prompt/generateFailed", error: apiError });
    }
  }, [state.intentGraph.data, dispatch]);
}
