---
id: D08-LAB02
title: "Production monitor: KPIs, drift, burn-rate alerts, kill switch and rollback"
subtopics: [D8.2, D8.3, D8.4, D8.6, D8.8, D8.9]
minutes: 55
live: optional
---
# Lab 2 · Production monitor: KPIs, drift, burn-rate alerts, kill switch and rollback

## Goal
Turn per-run records (what you roll up from traces) into the numbers and decisions an agent on-call rotation uses. You compute task success, tool-error rate, steps, tokens and cost per task. You stop runaway loops inside the run and flag cost anomalies with a robust detector. You measure topic drift with PSI and triage failures into infra, dependency and model. You page on multi-window SLO burn and ticket on drift. Finally you respond automatically with the right lever: a kill switch, a tool feature flag, or a rollback of the component that regressed.

## Exam mapping
- **D8.2** Which denominators matter: tool errors per *tool call*, cost per *successful* task, p95 rather than mean latency.
- **D8.3** Input or topic drift measured with PSI, and why drift is a ticket rather than a page.
- **D8.4** A kill switch (a runtime flag that needs no redeploy), per-tool feature flags, and rollback of prompt, model or tool versions with an audit trail.
- **D8.6** SLO burn-rate alerting (long and short windows) and telling infra failures apart from model failures, so you do not "fix" a 503 by rolling back a prompt.
- **D8.8** Upstream API or schema changes (HTTP 4xx, validation errors) classified as dependency failures, where the right move is to disable or pin the tool.
- **D8.9** Runaway loops caught by an in-loop guard (steps, token budget, repeated identical calls) and cost spikes caught by a median/MAD modified z-score.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
cd D08-run-monitor-maintain/labs/lab02_production_monitor
```

## Steps
1. **TODO 1 · `compute_metrics`**: success rate; `tool_error_rate = tool_errors / tool_calls`; steps, tokens and cost per task; `cost_per_successful_task` (infinite when nothing succeeded); p50 and p95 latency through `percentile()`.
2. **TODO 2 · `LoopGuard.check`**: count the step, then check the step budget, the token budget, and whether the same tool+args signature appears `repeat_limit` times inside a sliding `window`.
3. **TODO 3 · `is_cost_anomaly`**: return no verdict when history is too short. Otherwise alert when `modified_z(history, value) > threshold`, which only fires upward.
4. **TODO 4 · `psi`**: Population Stability Index over the union of categories, with an `eps` floor so a brand-new intent does not divide by zero.
5. **TODO 5 · `classify_failure`**: `infra` (timeouts, 5xx, 429, OOM), then `dependency` (4xx, schema or validation errors), otherwise `model`.
6. **TODO 6 · `burn_rate_alert`**: fire only when both the long and the short window burn at ≥ `threshold` (14.4 is the SRE-workbook value for spending 2% of a 30-day budget in one hour).
7. **TODO 7 · `Monitor.evaluate`**: produce pages for SLO burn, tool errors, runaway loops and cost anomalies, and a ticket for input drift.
8. **TODO 8 · `FlagStore.rollback`**: re-activate the previous version and write an audit entry. With no previous version, raise.
9. **TODO 9 · `respond`**: map alerts to actions. Loop or cost goes to the kill switch. Infra pages the platform on-call. Dependency disables the failing tool. Model rolls back the component whose active version regressed against its predecessor. Tickets become tickets.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D08-run-monitor-maintain/labs/lab02_production_monitor
python -m pytest D08-run-monitor-maintain/labs/lab02_production_monitor
cd D08-run-monitor-maintain/labs/lab02_production_monitor && PYTHONPATH=../../.. python solution.py
```
The demo replays six incidents: healthy traffic, a prompt regression during a canary, an upstream schema change, NIM overload, a runaway loop with a cost spike, and a topic shift after a launch. It prints the KPIs, the alerts and the automated actions for each.

## Live mode
With `NVIDIA_API_KEY` or a local `NIM_BASE_URL`, the demo also asks a real model to draft a five-line incident summary from the alerts. The model *assists the human* and takes no remediation action. That split matters: the automated levers here are deterministic rules, and the LLM only writes prose. Check whether the summary keeps the infra/dependency/model classification or smooths it into "the AI failed".

## Checkpoints
1. In the "upstream CRM API changed its schema" run, success drops to 0% but the monitor does **not** roll back the prompt. Which signal prevents that, and what would go wrong if it did roll back?
2. Why does `burn_rate_alert` need both windows? Describe one false page that the short window alone would cause, and one slow recovery that the long window alone would cause.
3. PSI on topics is 0.88 after a product launch while task success is still 100%. Is this an incident? What do you do with it this week? (Hint: eval set, retrieval corpus, routing.)
4. The cost detector uses median/MAD instead of mean/stddev. Which test proves why?
5. The kill switch disables autonomous tools. What should the agent do while it is off, so users are not stranded?

## Stretch goals
- Add a model-version drift check: alert when `versions["model"]` changes without a matching deploy entry in `FlagStore.audit` (silent upstream model swap on a hosted endpoint).
- Add a capacity input (queue depth, KV-cache utilization from NIM `/v1/metrics`) and suppress model-quality pages while the platform is saturated.
- Replace the per-window PSI with a rolling daily PSI and add hysteresis so the ticket does not flap.
- Emit the alerts as Prometheus alerting-rule YAML (see Lesson 2) instead of Python objects.
