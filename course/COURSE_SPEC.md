# NCP-AAI Course — authoring spec (all modules follow this exactly)

Read `../BLUEPRINT.md` first: it holds the 10 domains, weights, and the **120-subtopic map (D1.1 … D10.12)** that every artifact below must tag against.

## Module folders

| Folder | Domain | Weight | Lessons | Labs | Flashcards | Bank Qs |
|---|---|---|---|---|---|---|
| `D01-agent-architecture` | D1 Agent Architecture and Design | 15% | 5 | 4 | 60 | 50 |
| `D02-agent-development` | D2 Agent Development | 15% | 5 | 4 | 60 | 50 |
| `D03-evaluation-tuning` | D3 Evaluation and Tuning | 13% | 5 | 4 | 60 | 50 |
| `D04-deployment-scaling` | D4 Deployment and Scaling | 13% | 5 | 3 | 60 | 50 |
| `D05-cognition-planning-memory` | D5 Cognition, Planning, and Memory | 10% | 4 | 3 | 50 | 50 |
| `D06-knowledge-integration` | D6 Knowledge Integration and Data Handling | 10% | 4 | 4 | 50 | 50 |
| `D07-nvidia-platform` | D7 NVIDIA Platform Implementation | 7% | 4 | 3 | 50 | 50 |
| `D08-run-monitor-maintain` | D8 Run, Monitor, and Maintain | 5% | 3 | 2 | 40 | 50 |
| `D09-safety-ethics-compliance` | D9 Safety, Ethics, and Compliance | 5% | 3 | 2 | 40 | 50 |
| `D10-human-ai-oversight` | D10 Human-AI Interaction and Oversight | 5% | 3 | 2 | 40 | 50 |

Every one of the domain's 12 subtopics must be taught in ≥1 lesson, covered by ≥3 flashcards and ≥3 bank questions.

```
course/
  COURSE_SPEC.md  README.md (syllabus)  conftest.py  pytest.ini
  labs_common/    llm.py (ScriptedLLM, NIMClient, HashEmbedder, NIMEmbedder)  testing.py (load_target)
  D01-agent-architecture/
    README.md                 module overview
    lessons/01-<slug>.md …    reading material
    labs/lab01_<slug>/        README.md  starter.py  solution.py  test_lab.py  [extra files]
    flashcards.md
    questions.md              50-question bank
```

## 1. Module `README.md`

```markdown
---
id: D01
domain: D1
title: "Agent Architecture and Design"
weight: 15
hours: 9
---
# D1 · Agent Architecture and Design
One paragraph: what the exam expects in this domain.
## Learning objectives            (6–10 bullets, each ending with the subtopic tags, e.g. "… (D1.2, D1.7)")
## Lessons                        (numbered links to lessons/*.md with minutes)
## Labs                           (links to labs/*/README.md with minutes and one-line goal)
## Study sequence                 (read → lab → flashcards → bank; how to use the bank's intermediate vs hard)
## Exit criteria                  (e.g. ≥80% on bank, all labs green with LAB_TARGET=starter, can explain X/Y/Z unaided)
## Official references            (NVIDIA docs/courses/papers — real URLs only)
```

## 2. Lessons: technical depth with conceptual organization

Retain stable IDs and local subtopic tags. Map official study-guide objectives separately; never imply that the course's 120-item taxonomy is NVIDIA's numbered outline.

Each lesson contains specific prerequisites, a technical syllabus, definitions/mechanisms, implementation code or configuration, NVIDIA integration, trade-offs, exam distinctions and assessment. Expose substantive topic headings in navigation. Teach technical terminology in context rather than removing it. Preserve equations, API contracts, data structures, state transitions, error semantics and version qualifications.

Use diagrams where they explain information flow, control, topology, state or resource behavior. Use the appropriate diagram type and meaningful technical labels; no diagram-count quota, generic four-box substitute for an algorithm, or annotations such as “read the arrows.” Avoid repetitive coaching prose. Keep the substantive lesson visible; answer disclosures may be used for self-assessment.

A scenario illustrates or tests the technical explanation; it does not replace that explanation. Identify copied course-bank questions as existing practice. Keep source links and distinguish stable mechanisms from release-specific implementation details. Structure should make complex material navigable without reducing required knowledge to a list of slogans.

## 3. Labs `labs/labNN_<slug>/`

Hands-on, runnable **offline**. Real-model "live mode" optional through `labs_common.llm.get_llm()` (build.nvidia.com key or a local NIM).

- `README.md`:
  ```markdown
  ---
  id: D01-LAB01
  title: "Build a bounded ReAct loop"
  subtopics: [D1.1, D2.10]
  minutes: 45
  live: optional          # optional | none
  ---
  # Lab 1 · Build a bounded ReAct loop
  ## Goal            ## Exam mapping (which exam decisions this builds intuition for)
  ## Setup           (cd course && pip install -r labs_common/requirements.txt)
  ## Steps           (numbered; each maps to a TODO in starter.py)
  ## Run & grade     (LAB_TARGET=starter python -m pytest <this dir>; python solution.py for a demo)
  ## Live mode       (how to run against a real NIM if live: optional; what to observe)
  ## Checkpoints     (questions to answer after finishing)
  ## Stretch goals
  ```
- `solution.py`: complete, clean, typed, commented reference implementation + `if __name__ == "__main__":` demo that runs offline (uses ScriptedLLM / HashEmbedder) and in live mode when `live_mode()` is true.
- `starter.py`: same public API as solution with the key bodies replaced by `raise NotImplementedError("TODO n: …")` and TODO comments matching README steps.
- `test_lab.py`: pytest, offline only, deterministic, fast (<2 s). Must start with:
  ```python
  from labs_common.testing import load_target
  lab = load_target(__file__)
  ```
  Test behaviour that matters for the exam concept (e.g. loop stops at max steps, retries use backoff+jitter, rerank changes order, guardrail blocks injection), not trivia. ≥4 tests per lab.
- Imports allowed: stdlib, numpy, pydantic, `labs_common.*`. Anything else (nemoguardrails, nvidia-nat, langgraph) only inside live-mode code paths behind a lazy import, never needed by tests.
- NeMo Agent Toolkit config labs may ship a `workflow.yml`; tests then validate its structure with a YAML-free check (parse with a tiny loader you write, or ship JSON alongside) — do not require `nat` to be installed for tests. Only use config keys you verified in NeMo Agent Toolkit docs/source.
- Verify: `cd course && python -m pytest D0X-…/labs` passes (solution), and `LAB_TARGET=starter python -m pytest …` FAILS with NotImplementedError (proves the starter is actually a starter).

## 4. `flashcards.md`

```markdown
---
id: cards-D01
domain: D1
title: "D1 Flashcards"
---

### C1
- subtopic: D1.1
- tags: concept           # any of: concept, nvidia, trade-off, trap, number, definition

**Q:** What three elements repeat in each ReAct step?

**A:** Thought (reasoning), Action (tool call with args), Observation (tool result appended to context). The next thought is conditioned on the observation.
```

Fronts are questions or cloze prompts; backs are ≤60 words, precise, and say *why* when useful. At least 25% tagged `nvidia` (D7: 60%+), at least 20% `trap` or `trade-off`.

## 5. `questions.md` — 50-question bank

Same format as the mocks (see BLUEPRINT "Markdown format") with this frontmatter:

```markdown
---
id: bank-D01
title: "D1 Question Bank"
theme: "Agent Architecture and Design — intermediate to hard"
---
```

- Q1..Q50, every question `- domain:` = this domain, `- subtopic:` = a subtopic of this domain.
- Difficulty: **20 `intermediate`, 30 `hard`** (field `- difficulty: intermediate|hard`). Order: roughly progressive (intermediate first half, hard second half) so the bank works as a ramp.
- 7–10 multiple-response ("(Choose two.)"/"(Choose three.)", options A–E); 3–5 NOT/EXCEPT/LEAST stems; single-answer keys balanced A–D (each 20–30%); correct option not systematically the longest (≤35% of single-answer questions).
- Every question: explanation of why the key wins + `- **X:**` line for every wrong option.
- **Must be different from the mocks.** Before writing, read every question of this domain in `../../mocks/mock-0*.md` (grep `- domain: D<n>$`). Do not reuse a scenario, the same decision, or near-identical stems. Aim for the angles the mocks did not test.
- Intermediate = one concept applied to a concrete case. Hard = scenario with a discriminating constraint, all distractors plausible.
- Do not use "- " at the start of stem lines (the parser treats them as metadata); use "1." or "(i)".

## Accuracy rules (all artifacts)

- NVIDIA facts (product names, `nat` commands, YAML keys, `_type` values, NIM env vars/endpoints, Guardrails config) must be verified against docs.nvidia.com or github.com/NVIDIA/* (raw GitHub files are reliable when docs pages render empty). If you cannot verify, teach the concept without the exact name.
- Don't invent benchmark numbers, version numbers or pricing.
- Keep references to real, existing URLs.
