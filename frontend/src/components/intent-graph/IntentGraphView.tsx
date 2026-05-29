"use client";

/**
 * Section-driven Intent Graph renderer (frontend-plan.md §6.1).
 *
 * The graph is rendered as a set of KNOWN sections (each with a real
 * presentation) plus an UnknownSection that shows any unmodeled `extra` keys
 * read-only — so backend additions are never silently dropped. The renderer
 * iterates a known-section list and skips absent ones; this is what makes the
 * view "section-driven" rather than a fixed template.
 *
 * The plan (§3) sketches one file per section. For the MVP these are small and
 * co-located here to avoid premature fragmentation (CLAUDE.md: "No premature
 * abstraction"); split them out when sections grow their own editing UI.
 */

import type { ReactNode } from "react";

import type { IntentGraph } from "@/types/intent";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="graph-section">
      <h4 className="graph-section__title">{title}</h4>
      {children}
    </section>
  );
}

export function IntentGraphView({ graph }: { graph: IntentGraph }) {
  return (
    <div className="graph-view">
      <Section title="Goal">
        <p className="graph-goal">{graph.goal || <em>No goal set.</em>}</p>
      </Section>

      {graph.schedule && (
        <Section title="Schedule">
          <p>{graph.schedule}</p>
        </Section>
      )}

      {graph.actors?.length ? (
        <Section title="Actors">
          <ul className="graph-list">
            {graph.actors.map((actor, i) => (
              <li key={`${actor.name}-${i}`}>
                <strong>{actor.name}</strong>
                {actor.responsibility ? ` — ${actor.responsibility}` : null}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      {graph.dependencies?.length ? (
        <Section title="Dependencies">
          <ul className="graph-list">
            {graph.dependencies.map((dep, i) => (
              <li key={`${dep.from}-${dep.to}-${i}`}>
                {dep.from} <span aria-hidden="true">→</span> {dep.to}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      {graph.workflowSteps?.length ? (
        <Section title="Workflow steps">
          <ol className="graph-list graph-list--ordered">
            {graph.workflowSteps.map((step, i) => (
              <li key={`${step}-${i}`}>{step}</li>
            ))}
          </ol>
        </Section>
      ) : null}

      {graph.routingRules?.length ? (
        <Section title="Routing rules">
          <ul className="graph-list">
            {graph.routingRules.map((rule, i) => (
              <li key={`${rule.condition}-${i}`}>
                <code>{rule.condition}</code> <span aria-hidden="true">→</span>{" "}
                {rule.target}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      {graph.rules?.length ? (
        <Section title="Rules">
          <ul className="graph-list">
            {graph.rules.map((rule, i) => (
              <li key={`${rule}-${i}`}>
                <code>{rule}</code>
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      {graph.constraints?.length ? (
        <Section title="Constraints">
          <ul className="graph-list">
            {graph.constraints.map((c, i) => (
              <li key={`${c}-${i}`}>{c}</li>
            ))}
          </ul>
        </Section>
      ) : null}

      {graph.humanCheckpoints?.length ? (
        <Section title="Human checkpoints">
          <ul className="graph-list">
            {graph.humanCheckpoints.map((h, i) => (
              <li key={`${h.stage}-${i}`}>
                <strong>{h.stage}</strong>
                {h.note ? ` — ${h.note}` : null}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      {graph.output ? (
        <Section title="Output">
          <p>
            <strong>{graph.output.type}</strong>
            {graph.output.notes ? ` — ${graph.output.notes}` : null}
          </p>
        </Section>
      ) : null}

      {/* Forward-compat: render any unmodeled keys read-only (UnknownSection). */}
      {graph.extra && Object.keys(graph.extra).length > 0 ? (
        <Section title="Other (unmapped)">
          <pre className="graph-raw graph-raw--inline">
            {JSON.stringify(graph.extra, null, 2)}
          </pre>
        </Section>
      ) : null}
    </div>
  );
}
