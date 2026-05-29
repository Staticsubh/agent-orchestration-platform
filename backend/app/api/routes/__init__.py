"""Route modules, one per resource (backend-plan.md §5).

Each module exposes a ``router`` that ``app.api.router`` aggregates. Keeping one
router per resource (system, diagrams, intent_graphs) keeps the aggregator thin
and is the seam where a future ``/v1`` prefix would attach (§4.4).
"""
