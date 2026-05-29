"use client";

/**
 * Uniform async lifecycle renderer (frontend-plan.md §7.5).
 *
 * Renders idle / loading / error / success consistently for every async
 * surface (Intent Graph, prompt). On error it shows the ApiError message with
 * a retry affordance and, per §7.5, the caller decides whether to keep
 * previously successful data visible.
 */

import type { ReactNode } from "react";

import type { ApiError, AsyncStatus } from "@/types/api";
import { Button } from "./Button";
import { EmptyState } from "./EmptyState";

interface AsyncBoundaryProps {
  status: AsyncStatus;
  error?: ApiError | null;
  /** Rendered when status is "idle". */
  idle?: ReactNode;
  /** Rendered when status is "loading" (and no overrideable success content). */
  loadingLabel?: string;
  /** Retry handler shown on error. */
  onRetry?: () => void;
  /**
   * Whether content (children) should still render even while loading/error,
   * because the caller retains the last successful data. Defaults to false.
   */
  keepContentVisible?: boolean;
  children: ReactNode;
}

export function AsyncBoundary({
  status,
  error,
  idle,
  loadingLabel = "Working…",
  onRetry,
  keepContentVisible = false,
  children,
}: AsyncBoundaryProps) {
  if (status === "idle") {
    return <>{idle ?? <EmptyState title="Nothing here yet." />}</>;
  }

  if (status === "loading" && !keepContentVisible) {
    return (
      <div className="async-loading" role="status" aria-live="polite">
        <span className="spinner" aria-hidden="true" />
        <span>{loadingLabel}</span>
      </div>
    );
  }

  if (status === "error" && !keepContentVisible) {
    return (
      <div className="async-error" role="alert">
        <p className="async-error__message">
          {error?.message ?? "Something went wrong."}
        </p>
        {onRetry ? (
          <Button variant="secondary" onClick={onRetry}>
            Try again
          </Button>
        ) : null}
      </div>
    );
  }

  // success, or any state when keepContentVisible is set.
  return <>{children}</>;
}
