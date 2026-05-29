"use client";

/**
 * Workspace context provider (frontend-plan.md §5.1).
 *
 * State and dispatch are exposed through SEPARATE contexts so components that
 * only dispatch (e.g. the toolbar) don't re-render when state changes. With
 * three panels and a modest store this split, plus narrow selector usage,
 * keeps re-renders a non-issue. If profiling later shows pressure, that is the
 * trigger to adopt a selector-based external store — explicitly deferred.
 */

import {
  createContext,
  useContext,
  useMemo,
  useReducer,
  type Dispatch,
  type ReactNode,
} from "react";

import {
  createInitialState,
  workspaceReducer,
  type WorkspaceAction,
  type WorkspaceState,
} from "./workspaceStore";

const WorkspaceStateContext = createContext<WorkspaceState | null>(null);
const WorkspaceDispatchContext = createContext<Dispatch<WorkspaceAction> | null>(
  null
);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(workspaceReducer, undefined, createInitialState);

  // dispatch is stable across renders; memoizing state context value avoids
  // an unnecessary extra object identity churn.
  const stateValue = useMemo(() => state, [state]);

  return (
    <WorkspaceStateContext.Provider value={stateValue}>
      <WorkspaceDispatchContext.Provider value={dispatch}>
        {children}
      </WorkspaceDispatchContext.Provider>
    </WorkspaceStateContext.Provider>
  );
}

/** Read the full workspace state. */
export function useWorkspaceState(): WorkspaceState {
  const ctx = useContext(WorkspaceStateContext);
  if (ctx === null) {
    throw new Error("useWorkspaceState must be used within a WorkspaceProvider.");
  }
  return ctx;
}

/** Read a derived slice via a selector; keeps component code declarative. */
export function useWorkspaceSelector<T>(selector: (state: WorkspaceState) => T): T {
  return selector(useWorkspaceState());
}

/** Get the dispatch function (stable identity). */
export function useWorkspaceDispatch(): Dispatch<WorkspaceAction> {
  const ctx = useContext(WorkspaceDispatchContext);
  if (ctx === null) {
    throw new Error("useWorkspaceDispatch must be used within a WorkspaceProvider.");
  }
  return ctx;
}
