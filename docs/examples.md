# Workflow Examples

This document contains canonical examples used to validate Intent Graph generation.

The purpose of these examples is to help define:

- Intent Graph structure
- Semantic extraction behavior
- Prompt generation quality
- Future workflow compilation behavior

These examples are not framework-specific.

They should remain independent of LangGraph, CrewAI, AutoGen, Langflow, Flowise, or any future orchestration target.

---

# Example 1: Competitor Monitoring

## Diagram

```text
Research
↓
Validation
↓
Notification
```

## User Description

Monitor competitor pricing daily.

Validate extracted pricing before comparison.

Notify the sales team if pricing changes exceed 10%.

## Expected Semantic Understanding

The system should understand:

- The workflow is scheduled.
- Research happens before validation.
- Validation happens before notification.
- Notification depends on a business rule.
- Pricing data moves through the workflow.
- The goal is competitor monitoring.

## Expected Intent Graph

```json
{
  "goal": "Competitor Monitoring",

  "actors": [
    {
      "name": "Research Agent",
      "responsibility": "Collect competitor pricing"
    },
    {
      "name": "Validation Agent",
      "responsibility": "Validate extracted pricing"
    },
    {
      "name": "Notification Agent",
      "responsibility": "Notify sales team"
    }
  ],

  "dependencies": [
    {
      "from": "Research Agent",
      "to": "Validation Agent"
    },
    {
      "from": "Validation Agent",
      "to": "Notification Agent"
    }
  ],

  "rules": [
    "price_change > 10%"
  ],

  "schedule": "daily"
}
```

## Expected Prompt

```text
Create a workflow that monitors competitor pricing daily.

Research Agent:
- Collect competitor pricing information.

Validation Agent:
- Validate extracted pricing.

Notification Agent:
- Notify sales when pricing changes exceed 10%.

Execution Order:
Research → Validation → Notification
```

---

# Example 2: Customer Support Routing

## Diagram

```text
Customer Query
↓
Classification
↙           ↘
Billing     Technical
```

## User Description

Incoming customer requests should be classified.

Billing issues should be routed to finance.

Technical issues should be routed to engineering.

Urgent requests should receive higher priority.

## Expected Semantic Understanding

The system should understand:

- A classification step exists.
- Routing occurs after classification.
- Multiple workflow paths exist.
- Priority is an independent concern.
- The workflow goal is request routing.

## Expected Intent Graph

```json
{
  "goal": "Customer Support Routing",

  "actors": [
    {
      "name": "Classification Agent"
    },
    {
      "name": "Billing Agent"
    },
    {
      "name": "Technical Agent"
    }
  ],

  "routing_rules": [
    {
      "condition": "billing",
      "target": "Billing Agent"
    },
    {
      "condition": "technical",
      "target": "Technical Agent"
    }
  ],

  "constraints": [
    "urgent_requests_prioritized"
  ]
}
```

## Expected Prompt

```text
Create a customer support workflow.

Classification Agent:
- Categorize incoming requests.

Billing Agent:
- Handle finance and billing requests.

Technical Agent:
- Handle technical issues.

Rules:
- Route billing issues to Billing Agent.
- Route technical issues to Technical Agent.
- Prioritize urgent requests.
```

---

# Example 3: Compliance Review

## Diagram

```text
Document Upload
↓
Review
↓
Approval
```

## User Description

Uploaded compliance documents must be reviewed.

Documents with issues should be flagged.

Approved documents move to final approval.

Human approval is required before completion.

## Expected Semantic Understanding

The system should understand:

- Review is mandatory.
- Human approval exists.
- Approval depends on review results.
- Compliance validation is the workflow goal.

## Expected Intent Graph

```json
{
  "goal": "Compliance Review",

  "actors": [
    {
      "name": "Review Agent"
    },
    {
      "name": "Human Approver"
    }
  ],

  "human_checkpoints": [
    {
      "stage": "Approval"
    }
  ],

  "workflow_steps": [
    "Document Upload",
    "Review",
    "Approval"
  ]
}
```

## Expected Prompt

```text
Create a compliance review workflow.

Review Agent:
- Review uploaded documents.
- Flag compliance issues.

Human Approver:
- Review approved documents.
- Provide final approval.

Workflow:
Upload → Review → Human Approval
```

---

# Example 4: Research and Reporting

## Diagram

```text
Research
↓
Fact Check
↓
Summary
```

## User Description

Research industry trends.

Validate findings against reliable sources.

Generate an executive summary.

The final output should be concise and business-focused.

## Expected Semantic Understanding

The system should understand:

- Research precedes validation.
- Validation precedes summarization.
- Data quality matters.
- Executive communication is the final objective.

## Expected Intent Graph

```json
{
  "goal": "Industry Research Reporting",

  "actors": [
    {
      "name": "Research Agent"
    },
    {
      "name": "Fact Checking Agent"
    },
    {
      "name": "Reporting Agent"
    }
  ],

  "output": {
    "type": "Executive Summary"
  }
}
```

## Expected Prompt

```text
Create a research workflow.

Research Agent:
- Gather industry information.

Fact Checking Agent:
- Validate findings against trusted sources.

Reporting Agent:
- Produce an executive summary.

Output Requirements:
- Concise
- Business-focused
- Reliable
```

---

# Example Design Principles

These examples intentionally focus on meaning rather than implementation.

The Intent Graph should describe:

- Goals
- Actors
- Dependencies
- Decisions
- Constraints
- Human involvement
- Outputs

The Intent Graph should not assume:

- LangGraph
- CrewAI
- AutoGen
- Flowise
- Langflow
- Runtime-specific execution models

Those concerns belong in later compilation phases.

---

# Future TODO

- Add healthcare workflow examples.
- Add financial operations examples.
- Add legal review examples.
- Add multi-branch workflow examples.
- Add workflows with memory/state requirements.
- Add workflows with external tool dependencies.
- Add evaluation criteria for graph quality.