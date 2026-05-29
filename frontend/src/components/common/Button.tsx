"use client";

/**
 * Minimal button primitive (frontend-plan.md §3).
 *
 * This is NOT a design system — just the few variants the MVP needs. A real
 * component library is deferred until there is enough UI to justify it (§8).
 */

import type { ButtonHTMLAttributes, ReactNode } from "react";

type Variant = "primary" | "secondary" | "ghost" | "danger";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  /** Renders a busy state and disables the button. */
  busy?: boolean;
  children: ReactNode;
}

export function Button({
  variant = "secondary",
  busy = false,
  disabled,
  children,
  className,
  ...rest
}: ButtonProps) {
  const classes = ["btn", `btn--${variant}`, className].filter(Boolean).join(" ");
  return (
    <button
      type="button"
      className={classes}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      {...rest}
    >
      {busy ? "Working…" : children}
    </button>
  );
}
