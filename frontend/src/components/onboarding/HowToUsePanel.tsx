"use client";

/**
 * HowToUsePanel — the in-app onboarding / help overlay.
 *
 * A controlled, dismissible modal that explains the four-step flow, lists the
 * node-kind legend, and walks through one fully worked example (Competitor
 * Monitoring). It is presentation-only: it reads from `./content` and renders
 * with the existing design-system CSS variables and `.panel` / `.btn`
 * conventions, plus a small set of `onboarding-`-prefixed classes defined in
 * `./onboarding.css`.
 *
 * Visibility is owned by the parent via `{ open, onClose }`, so the integration
 * agent can mount it anywhere and trigger it from a "How to use" button.
 *
 * First-run helpers (`useFirstRun`, `hasSeenOnboarding`, `markOnboardingSeen`)
 * are exported separately and are side-effect-free on import — nothing touches
 * localStorage unless you call it.
 */

import {
  useCallback,
  useEffect,
  useId,
  useRef,
  useState,
  type KeyboardEvent,
} from "react";

import { Button } from "@/components/common/Button";
import {
  EXAMPLE_WALKTHROUGH,
  NODE_KIND_HELP,
  NODE_KIND_ORDER,
  TUTORIAL_STEPS,
} from "./content";

/* -------------------------------------------------------------------------- */
/* First-run persistence (optional, opt-in, no import-time side effects)      */
/* -------------------------------------------------------------------------- */

const STORAGE_KEY = "aop.hasSeenOnboarding";

/** True if the user has previously dismissed onboarding. SSR-safe. */
export function hasSeenOnboarding(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "1";
  } catch {
    // Private mode / storage disabled — treat as "not seen" but never throw.
    return false;
  }
}

/** Record that the user has seen onboarding. Safe to call repeatedly. */
export function markOnboardingSeen(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(STORAGE_KEY, "1");
  } catch {
    /* ignore storage failures */
  }
}

/**
 * Hook for auto-opening onboarding on a user's first visit.
 *
 * Returns `{ open, dismiss }`. `open` starts false on the server and during
 * first paint (avoids hydration mismatch), then flips true after mount if the
 * user has not seen onboarding before. `dismiss` closes it and persists the
 * "seen" flag.
 *
 * Usage:
 *   const { open, dismiss } = useFirstRun();
 *   <HowToUsePanel open={open} onClose={dismiss} />
 */
export function useFirstRun(): { open: boolean; dismiss: () => void } {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!hasSeenOnboarding()) setOpen(true);
  }, []);

  const dismiss = useCallback(() => {
    markOnboardingSeen();
    setOpen(false);
  }, []);

  return { open, dismiss };
}

/* -------------------------------------------------------------------------- */
/* Panel                                                                      */
/* -------------------------------------------------------------------------- */

export interface HowToUsePanelProps {
  /** Whether the overlay is visible. Controlled by the parent. */
  open: boolean;
  /** Called when the user dismisses the overlay (button, backdrop, Escape). */
  onClose: () => void;
}

export function HowToUsePanel({ open, onClose }: HowToUsePanelProps) {
  const titleId = useId();
  const descId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);

  // Move focus into the dialog when opened (basic focus management). We focus
  // the dialog container (tabIndex -1) rather than a specific control so this
  // stays robust regardless of which buttons are present.
  useEffect(() => {
    if (open) dialogRef.current?.focus();
  }, [open]);

  const onKeyDown = useCallback(
    (event: KeyboardEvent<HTMLDivElement>) => {
      if (event.key === "Escape") {
        event.stopPropagation();
        onClose();
      }
    },
    [onClose],
  );

  if (!open) return null;

  return (
    <div
      className="onboarding-overlay"
      role="presentation"
      onClick={onClose}
      onKeyDown={onKeyDown}
    >
      <div
        ref={dialogRef}
        className="panel onboarding-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={descId}
        tabIndex={-1}
        // Stop backdrop click from closing when interacting inside the dialog.
        onClick={(event) => event.stopPropagation()}
      >
        <header className="panel__header onboarding-modal__header">
          <div>
            <p className="eyebrow">Getting started</p>
            <h2 id={titleId} className="panel__title onboarding-modal__title">
              How to use the Intent Graph Workspace
            </h2>
          </div>
          <Button variant="ghost" onClick={onClose} aria-label="Close help">
            Close
          </Button>
        </header>

        <div className="panel__body onboarding-modal__body">
          <p id={descId} className="onboarding-lead">
            Turn a workflow diagram and a plain-language description into a
            structured Intent Graph, then a ready-to-use Workflow Prompt. Here is
            the whole flow.
          </p>

          {/* Step-by-step flow */}
          <section
            className="onboarding-section"
            aria-label="Steps to follow"
          >
            <ol className="onboarding-steps">
              {TUTORIAL_STEPS.map((step) => (
                <li key={step.id} className="onboarding-step">
                  <h3 className="onboarding-step__title">{step.title}</h3>
                  <p className="onboarding-step__body">{step.body}</p>
                </li>
              ))}
            </ol>
          </section>

          {/* Node-kind legend */}
          <section className="onboarding-section" aria-label="Node kinds">
            <h3 className="onboarding-section__title">Node kinds</h3>
            <p className="onboarding-section__hint">
              Each node has a kind that tells the interpreter what it means.
            </p>
            <ul className="onboarding-legend">
              {NODE_KIND_ORDER.map((kind) => {
                const help = NODE_KIND_HELP[kind];
                return (
                  <li key={kind} className="onboarding-legend__item">
                    <span
                      className={`onboarding-legend__glyph onboarding-legend__glyph--${kind}`}
                      aria-hidden="true"
                    >
                      {help.glyph}
                    </span>
                    <div className="onboarding-legend__text">
                      <p className="onboarding-legend__title">{help.title}</p>
                      <p className="onboarding-legend__desc">
                        {help.description}
                      </p>
                      <p className="onboarding-legend__example">
                        e.g. {help.example}
                      </p>
                    </div>
                  </li>
                );
              })}
            </ul>
          </section>

          {/* Worked example */}
          <section className="onboarding-section" aria-label="Worked example">
            <h3 className="onboarding-section__title">
              Worked example: {EXAMPLE_WALKTHROUGH.title}
            </h3>
            <p className="onboarding-section__hint">
              {EXAMPLE_WALKTHROUGH.summary}
            </p>

            <div className="onboarding-example">
              <div className="onboarding-example__block">
                <p className="onboarding-example__label">1. Draw these nodes</p>
                <ul className="onboarding-example__nodes">
                  {EXAMPLE_WALKTHROUGH.nodes.map((node) => (
                    <li key={node.id} className="onboarding-example__node">
                      <span className="badge badge--info">
                        {NODE_KIND_HELP[node.kind].title}
                      </span>
                      <span className="onboarding-example__node-label">
                        {node.label}
                      </span>
                      {node.note ? (
                        <span className="onboarding-example__node-note">
                          {node.note}
                        </span>
                      ) : null}
                    </li>
                  ))}
                </ul>
                <p className="onboarding-example__flow">
                  Connect them:{" "}
                  {EXAMPLE_WALKTHROUGH.nodes.map((n) => n.label).join(" → ")}
                </p>
              </div>

              <div className="onboarding-example__block">
                <p className="onboarding-example__label">2. Describe it</p>
                <p className="onboarding-example__quote">
                  {EXAMPLE_WALKTHROUGH.description}
                </p>
              </div>

              <div className="onboarding-example__block">
                <p className="onboarding-example__label">
                  3. Expect this Intent Graph
                </p>
                <ul className="onboarding-example__graph">
                  {EXAMPLE_WALKTHROUGH.expectedGraph.map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
              </div>

              <div className="onboarding-example__block">
                <p className="onboarding-example__label">
                  4. Generate this prompt
                </p>
                <pre className="onboarding-example__prompt">
                  {EXAMPLE_WALKTHROUGH.expectedPrompt}
                </pre>
              </div>
            </div>
          </section>
        </div>

        <footer className="panel__footer onboarding-modal__footer">
          <Button variant="primary" onClick={onClose}>
            Got it
          </Button>
        </footer>
      </div>
    </div>
  );
}
