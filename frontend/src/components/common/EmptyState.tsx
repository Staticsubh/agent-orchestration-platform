"use client";

/**
 * Empty-state primitive (frontend-plan.md §3, §7.5).
 *
 * Shown in the "idle" lifecycle state to guide the user toward the next
 * action, e.g. "Draw a diagram and describe it to generate an Intent Graph".
 */

import type { ReactNode } from "react";

interface EmptyStateProps {
  title: string;
  hint?: string;
  /** Optional action affordance (e.g. a Button). */
  action?: ReactNode;
}

export function EmptyState({ title, hint, action }: EmptyStateProps) {
  return (
    <div className="empty-state" role="status">
      <p className="empty-state__title">{title}</p>
      {hint ? <p className="empty-state__hint">{hint}</p> : null}
      {action ? <div className="empty-state__action">{action}</div> : null}
    </div>
  );
}
