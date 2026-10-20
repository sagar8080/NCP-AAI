---
id: D09
domain: D9
title: "Safety, Ethics, and Compliance"
weight: 5
hours: 4
---
# D9 · Safety, Ethics, and Compliance

## Domain structure: Security boundaries and governance

**Prerequisites:** Tool authorization; retrieval provenance; data lifecycle.

| Layer | Core terminology and mechanisms | Required technical capability |
|---|---|---|
| Policy enforcement | Input/output/dialog/retrieval/execution rails; Colang; safety models | Place a control before the risk becomes an effect. |
| Threat model | Direct/indirect injection; tool poisoning; egress; least privilege; tenancy | Separate content trust, resource authority and component provenance. |
| Evaluation | Toxicity; jailbreaks; bias slices; red-teaming; false positives/negatives | Measure both unsafe passes and inappropriate blocking. |
| Governance | PII minimization; erasure; risk classification; licensing; model cards | Trace obligations to uses, data copies, artifacts and documented evidence. |

```mermaid
flowchart LR
  Input["User input"] --> IR["Input / dialog rails"]
  IR --> Agent["Agent"]
  Evidence["Untrusted retrieved content"] --> RR["Retrieval controls"]
  RR --> Agent
  Agent --> Gate["Execution authorization + egress"]
  Gate --> Tool["Scoped tool effect"]
  Agent --> Out["Output controls + provenance"]
```

## Official exam objectives and course coverage

The objective numbers below refer to [NVIDIA's linked study guide](https://dam-cdn.nvd.orangelogic.com/AssetLink/64tei188l3tt132l265u1ipjoexdl1p5.pdf#page=12). The mapping is a course-author interpretation of which readings support each objective. A requirement can span several course modules; the cross-domain readings are part of this domain's coverage.

| Official objective | Technical readings |
|---|---|
| 9.1 | [D09-L02 · Securing the Agent Loop: Injection, Least Privilege, Exfiltration, Supply Chain and Tenancy](lessons/02-agent-attack-surface-injection-privilege-exfiltration.md); [D08-L01 · Tracing Agent Runs, Redacted Telemetry and Root-Cause Analysis](../D08-run-monitor-maintain/lessons/01-tracing-redaction-rca.md); [D10-L01 · Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails](../D10-human-ai-oversight/lessons/01-risk-tiered-oversight-and-approval-gates.md) |
| 9.2 | [D09-L01 · NeMo Guardrails, NemoGuard Safety Models and Red-Teaming](lessons/01-guardrails-rails-and-safety-models.md); [D09-L03 · Privacy, Grounding and Compliance: GDPR Erasure, EU AI Act, Citations and Model Cards](lessons/03-privacy-grounding-and-compliance.md) |
| 9.3 | [D09-L01 · NeMo Guardrails, NemoGuard Safety Models and Red-Teaming](lessons/01-guardrails-rails-and-safety-models.md) |
| 9.4 | [D09-L01 · NeMo Guardrails, NemoGuard Safety Models and Red-Teaming](lessons/01-guardrails-rails-and-safety-models.md); [D09-L02 · Securing the Agent Loop: Injection, Least Privilege, Exfiltration, Supply Chain and Tenancy](lessons/02-agent-attack-surface-injection-privilege-exfiltration.md); [D10-L02 · Handoffs, Clarifying Questions, Override and Feedback Loops](../D10-human-ai-oversight/lessons/02-handoff-clarification-override-feedback.md) |
| 9.5 | [D09-L03 · Privacy, Grounding and Compliance: GDPR Erasure, EU AI Act, Citations and Model Cards](lessons/03-privacy-grounding-and-compliance.md); [D07-L04 · NeMo microservices for customization and evaluation, Riva voice agents, NVIDIA AI Enterprise and NGC](../D07-nvidia-platform/lessons/04-nemo-microservices-riva-enterprise.md) |

The `D`-prefixed tags used by the app and banks are the course's finer-grained taxonomy, not NVIDIA's objective numbers. They are retained for progress and question compatibility.

| Local course tags | Primary lesson |
|---|---|
| D9.1, D9.3, D9.7 | [D09-L01 · NeMo Guardrails, NemoGuard Safety Models and Red-Teaming](lessons/01-guardrails-rails-and-safety-models.md) |
| D9.2, D9.4, D9.9, D9.10, D9.11 | [D09-L02 · Securing the Agent Loop: Injection, Least Privilege, Exfiltration, Supply Chain and Tenancy](lessons/02-agent-attack-surface-injection-privilege-exfiltration.md) |
| D9.5, D9.6, D9.8, D9.12 | [D09-L03 · Privacy, Grounding and Compliance: GDPR Erasure, EU AI Act, Citations and Model Cards](lessons/03-privacy-grounding-and-compliance.md) |

## Learning objectives

- Map a threat to the right rail type and write the `config.yml` / Colang 1.0 flows that implement it, including custom actions registered from Python (D9.1)
- Explain why indirect prompt injection bypasses input rails, and layer spotlighting, retrieval/tool-result quarantine, privilege separation and execution controls against it (D9.2, D9.9)
- Distinguish content-safety classification, jailbreak detection and topic control, and configure the corresponding NemoGuard NIMs with fail-closed handling (D9.3)
- Design tool permissions with allow-lists, per-session scoped credentials, egress restrictions and risk-tiered human confirmation (D9.4)
- Build an erasure workflow that reaches conversation memory, derived summaries, embeddings, logs, caches and backups, and produces a minimized, tamper-evident audit record (D9.5, D9.6)
- Classify agent use cases into EU AI Act tiers and list the engineering artifacts each needs: transparency notice, event logging, human oversight, technical documentation (D9.6)
- Plan red-team (garak probes plus agent-level scenarios) and counterfactual fairness evaluations, and read their results critically (D9.7)
- Reduce hallucination with grounding, abstention, mechanically verified citations and fact-check rails (D9.8)
- Vet third-party MCP servers and tools against tool poisoning, rug pulls and token passthrough; enforce tenant isolation in retrieval, memory, caches and credentials (D9.10, D9.11)
- Write a system card and a disclosure process covering intended use, limits, safety testing and AI-specific vulnerability reports (D9.12)

## Lessons and reading order

1. [NeMo Guardrails, NemoGuard Safety Models and Red-Teaming](lessons/01-guardrails-rails-and-safety-models.md) (40 min)
2. [Securing the Agent Loop: Injection, Least Privilege, Exfiltration, Supply Chain and Tenancy](lessons/02-agent-attack-surface-injection-privilege-exfiltration.md) (40 min)
3. [Privacy, Grounding and Compliance: GDPR Erasure, EU AI Act, Citations and Model Cards](lessons/03-privacy-grounding-and-compliance.md) (40 min)

Each lesson separates prerequisite knowledge, its technical syllabus, mechanisms, implementation code/configuration, NVIDIA details, trade-offs, exam distinctions and assessment. Definitions, formulas, APIs and failure semantics remain in the main reading.

## Domain completion criteria

1. Explain every item in the technical-layer table using its standard terminology.
2. Trace the lesson implementations, including state changes, error paths and resource limits.
3. Resolve the trade-off questions without omitting a stated constraint.
4. Complete the cross-domain readings mapped above; use the two-week syllabus to locate their scheduled days.

The Labs, Flashcards and Question bank tabs remain available. The active 56-hour schedule concerns the course readings and their technical exercises; lab completion is not required by that reading schedule.

## Official references

- NeMo Guardrails documentation: https://docs.nvidia.com/nemo/guardrails/
- NeMo Guardrails source and example configs: https://github.com/NVIDIA-NeMo/Guardrails
- NemoGuard JailbreakDetect with Guardrails: https://docs.nvidia.com/nemo/guardrails/latest/getting-started/tutorials/nemoguard-jailbreakdetect-deployment.html
- Llama 3.1 NemoGuard 8B Content Safety (model card): https://build.nvidia.com/nvidia/llama-3_1-nemoguard-8b-content-safety/modelcard
- Llama 3.1 NemoGuard 8B Topic Control (model card): https://huggingface.co/nvidia/llama-3.1-nemoguard-8b-topic-control
- NemoGuard JailbreakDetect (model card): https://build.nvidia.com/nvidia/nemoguard-jailbreak-detect/modelcard
- garak LLM vulnerability scanner: https://github.com/NVIDIA/garak
- NVIDIA Trustworthy AI (Model Card++): https://github.com/NVIDIA/Trustworthy-AI
- Rebedea et al., NeMo Guardrails paper: https://arxiv.org/abs/2310.10501
- OWASP Top 10 for LLM Applications: https://genai.owasp.org/llm-top-10/
- MCP Security Best Practices: https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices
- EU AI Act (Regulation (EU) 2024/1689): https://eur-lex.europa.eu/eli/reg/2024/1689/oj
- GDPR (Regulation (EU) 2016/679): https://eur-lex.europa.eu/eli/reg/2016/679/oj
