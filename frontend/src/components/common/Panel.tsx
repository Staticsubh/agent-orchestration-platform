"use client";

/**
 * Titled panel frame (frontend-plan.md §3).
 *
 * A labeled <section> with a header row (title + optional actions/badge) and a
 * scrollable body. Used by every panel in the three-panel workspace so they
 * share structure and accessible labeling.
 */

import { useId, type ReactNode } from "react";

interface PanelProps {
  title: string;
  /** Optional content rendered on the right of the header (badge, actions). */
  headerSlot?: ReactNode;
  /** Optional non-scrolling sub-header beneath the title row (e.g. a toolbar). */
  subHeader?: ReactNode;
  children: ReactNode;
  className?: string;
  /** When true, the body does not scroll (e.g. the canvas manages its own). */
  bodyFill?: boolean;
}

export function Panel({
  title,
  headerSlot,
  subHeader,
  children,
  className,
  bodyFill = false,
}: PanelProps) {
  const titleId = useId();
  return (
    <section
      className={["panel", className].filter(Boolean).join(" ")}
      aria-labelledby={titleId}
    >
      <header className="panel__header">
        <h2 id={titleId} className="panel__title">
          {title}
        </h2>
        {headerSlot ? <div className="panel__header-slot">{headerSlot}</div> : null}
      </header>
      {subHeader ? <div className="panel__subheader">{subHeader}</div> : null}
      <div className={bodyFill ? "panel__body panel__body--fill" : "panel__body"}>
        {children}
      </div>
    </section>
  );
}
