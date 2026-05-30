"use client";

/**
 * Lightweight, dependency-free tooltip primitive.
 *
 * A hover/focus popover with no portal and no third-party library — just CSS
 * and a tiny bit of local state. Designed to be attached to toolbar buttons
 * and node-kind chips elsewhere in the app.
 *
 * Accessibility:
 *   - The popover is linked to its trigger via `aria-describedby`, so screen
 *     readers announce the description when the trigger is focused.
 *   - It opens on both hover (mouseenter) and keyboard focus, and closes on
 *     blur or Escape — so it is reachable without a mouse.
 *   - A native `title` attribute is set as a graceful fallback for any context
 *     where the styled popover is suppressed.
 *
 * The trigger MUST be a single focusable element (e.g. a <button>). We don't
 * inject tabindex onto arbitrary children to avoid surprising focus behavior.
 *
 * Styles live in `src/components/onboarding/onboarding.css` under the
 * `.tooltip` / `.tooltip__bubble` classes (imported once by the integration
 * agent).
 */

import {
  cloneElement,
  isValidElement,
  useCallback,
  useId,
  useState,
  type KeyboardEvent,
  type ReactElement,
  type ReactNode,
} from "react";

type Placement = "top" | "bottom" | "left" | "right";

interface TooltipProps {
  /** The content shown inside the popover. Plain text is recommended. */
  content: ReactNode;
  /**
   * The trigger. Must be a single focusable React element (e.g. a button).
   * We clone it to wire up `aria-describedby` and a `title` fallback.
   */
  children: ReactElement;
  /** Which side the bubble appears on. Defaults to "top". */
  placement?: Placement;
  /** Optional extra class on the wrapper. */
  className?: string;
}

/** Best-effort plain-text version of the content for the `title` fallback. */
function toTitle(content: ReactNode): string | undefined {
  return typeof content === "string" || typeof content === "number"
    ? String(content)
    : undefined;
}

export function Tooltip({
  content,
  children,
  placement = "top",
  className,
}: TooltipProps) {
  const [open, setOpen] = useState(false);
  const bubbleId = useId();

  const show = useCallback(() => setOpen(true), []);
  const hide = useCallback(() => setOpen(false), []);
  const onKeyDown = useCallback((event: KeyboardEvent) => {
    if (event.key === "Escape") setOpen(false);
  }, []);

  if (!isValidElement(children)) {
    // Fail soft: render whatever was passed without tooltip behavior rather
    // than throwing in the render path.
    return <>{children}</>;
  }

  const childProps = children.props as {
    "aria-describedby"?: string;
    title?: string;
  };

  // Merge our describedby with any the child already had.
  const describedBy = [childProps["aria-describedby"], open ? bubbleId : null]
    .filter(Boolean)
    .join(" ");

  const trigger = cloneElement(children, {
    "aria-describedby": describedBy || undefined,
    title: childProps.title ?? toTitle(content),
  } as Partial<typeof childProps>);

  return (
    <span
      className={["tooltip", className].filter(Boolean).join(" ")}
      onMouseEnter={show}
      onMouseLeave={hide}
      onFocus={show}
      onBlur={hide}
      onKeyDown={onKeyDown}
    >
      {trigger}
      <span
        role="tooltip"
        id={bubbleId}
        className={[
          "tooltip__bubble",
          `tooltip__bubble--${placement}`,
          open ? "is-open" : "",
        ]
          .filter(Boolean)
          .join(" ")}
        // Hidden from the a11y tree when closed; aria-describedby handles
        // announcement when the trigger is focused.
        aria-hidden={open ? undefined : true}
      >
        {content}
      </span>
    </span>
  );
}
