---
id: D10
domain: D10
title: "Human-AI Interaction and Oversight"
weight: 5
hours: 5
---
# D10 · Human-AI Interaction and Oversight

## Domain structure: Interaction state, oversight and calibrated trust

**Prerequisites:** Durable execution; action risk; evidence and evaluation.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Oversight policy | Human-in/on/out-of-the-loop; reversibility × impact | Choose supervision based on the consequences and ability to recover. |
| Approval state | Proposal identity; interrupts; resume; audit trail; approval fatigue | Bind a decision to exact action parameters before an external effect. |
| Recovery and feedback | Clarification; escalation payload; cancellation; undo; adjudication | Preserve verified state and make feedback useful to later evaluation. |
| Interaction design | Decision traceability; confidence calibration; accessibility; voice | Expose evidence and execution status while supporting correction and interruption. |

```mermaid
stateDiagram-v2
  [*] --> Proposed
  Proposed --> AwaitingApproval: risk requires review
  Proposed --> Executing: within authorized low-risk scope
  AwaitingApproval --> Executing: exact proposal approved
  AwaitingApproval --> Proposed: material change
  Executing --> Completed: authoritative success
  Executing --> Reconciling: uncertain outcome
  Reconciling --> Completed: success confirmed
  Reconciling --> Escalated: unresolved
  Completed --> [*]
  Escalated --> [*]
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=13). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 10.1 | [D10-L01 · Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails](lessons/01-risk-tiered-oversight-and-approval-gates.md); [D10-L03 · Calibrated Trust: Explainability, Confidence, Expectations and Voice/Accessible UX](lessons/03-calibrated-trust-explainability-voice.md) |
| 10.2 | [D10-L02 · Handoffs, Clarifying Questions, Override and Feedback Loops](lessons/02-handoff-clarification-override-feedback.md); [D08-L03 · Drift, Incident Response, Feedback Loops and Regression Evals](../D08-run-monitor-maintain/lessons/03-drift-incidents-maintenance.md) |
| 10.3 | [D10-L03 · Calibrated Trust: Explainability, Confidence, Expectations and Voice/Accessible UX](lessons/03-calibrated-trust-explainability-voice.md); [D08-L01 · Tracing Agent Runs, Redacted Telemetry and Root-Cause Analysis](../D08-run-monitor-maintain/lessons/01-tracing-redaction-rca.md) |
| 10.4 | [D10-L01 · Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails](lessons/01-risk-tiered-oversight-and-approval-gates.md); [D10-L02 · Handoffs, Clarifying Questions, Override and Feedback Loops](lessons/02-handoff-clarification-override-feedback.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D10.1, D10.2, D10.10, D10.11 | [D10-L01 · Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails](lessons/01-risk-tiered-oversight-and-approval-gates.md) |
| D10.3, D10.6, D10.7, D10.8 | [D10-L02 · Handoffs, Clarifying Questions, Override and Feedback Loops](lessons/02-handoff-clarification-override-feedback.md) |
| D10.4, D10.5, D10.9, D10.12 | [D10-L03 · Calibrated Trust: Explainability, Confidence, Expectations and Voice/Accessible UX](lessons/03-calibrated-trust-explainability-voice.md) |

## Learning objectives

- Choose human-in-the-loop, on-the-loop or out-of-the-loop oversight *per action class* from reversibility × impact, with argument-dependent escalation and fail-closed defaults (D10.2, D10.10)
- Implement an approval gate as interrupt → durable checkpoint → resume with approve/edit/reject, without replaying side effects. Explain LangGraph `interrupt()`/`Command(resume=…)` and NeMo Agent Toolkit's `prompt_user_input` (D10.1)
- Reduce approval fatigue with risk tiers, batching and reviewer metrics instead of more friction (D10.10)
- Design an audit trail that names the decider, binds the approved payload by hash, and is tamper-evident (D10.11)
- Define escalation triggers and a structured, PII-redacted handoff packet so humans never re-ask the customer (D10.3)
- Decide when to ask a clarifying question and when to assume and disclose, and design stop/undo/override controls around safe boundaries and compensating actions (D10.7, D10.8)
- Capture explicit and implicit feedback linked to traces, and turn it into labeled, deduplicated eval cases (D10.6)
- Show plans, tool calls, citations and progress. Communicate calibrated confidence and counter automation bias (D10.4, D10.5)
- Set user expectations of capabilities and limits, and design accessible and voice (Riva ASR/TTS) interactions (D10.9, D10.12)

## Lessons and reading order

1. [Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails](lessons/01-risk-tiered-oversight-and-approval-gates.md) (40 min, D10.1, D10.2, D10.10, D10.11)
2. [Handoffs, Clarifying Questions, Override and Feedback Loops](lessons/02-handoff-clarification-override-feedback.md) (40 min, D10.3, D10.6, D10.7, D10.8)
3. [Calibrated Trust: Explainability, Confidence, Expectations and Voice/Accessible UX](lessons/03-calibrated-trust-explainability-voice.md) (40 min, D10.4, D10.5, D10.9, D10.12)

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NeMo Agent Toolkit: Interactive Workflows Guide (human-in-the-loop prompts): https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/advanced/interactive-workflows.html
- NeMo Agent Toolkit: HTTP Interactive Execution: https://docs.nvidia.com/nemo/agent-toolkit/latest/reference/rest-api/http-interactive-execution.html
- NeMo Agent Toolkit: Observe with Weave: https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe-workflow-with-weave.html
- NeMo Agent Toolkit HITL examples (`simple_calculator_hitl`, `por_to_jiratickets`): https://github.com/NVIDIA/NeMo-Agent-Toolkit/tree/develop/examples/HITL
- NVIDIA Riva ASR overview: https://docs.nvidia.com/deeplearning/riva/user-guide/docs/asr/asr-overview.html
- NVIDIA Riva TTS SSML customization: https://docs.nvidia.com/deeplearning/riva/user-guide/docs/tutorials/tts-basics-customize-ssml.html
- LangGraph Interrupts: https://docs.langchain.com/oss/python/langgraph/interrupts
- LangChain Human-in-the-loop middleware: https://docs.langchain.com/oss/python/langchain/human-in-the-loop
- EU AI Act Article 14 (Human oversight): https://artificialintelligenceact.eu/article/14/
- Amershi et al., Guidelines for Human-AI Interaction (CHI 2019): https://www.microsoft.com/en-us/research/publication/guidelines-for-human-ai-interaction/
