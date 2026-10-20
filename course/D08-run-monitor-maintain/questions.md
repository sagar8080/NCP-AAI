---
id: bank-D08
title: "D8 Question Bank"
theme: "Run, Monitor, and Maintain — intermediate to hard"
---

### Q1
- domain: D8
- subtopic: D8.1
- objective: 8.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

Toolkit must send workflow spans to an existing OpenTelemetry Collector. Which configuration location owns the exporter?

A. The NIM model profile definition
B. Toolkit general.telemetry.tracing
C. The function’s model-facing JSON Schema
D. The Triton model repository’s version directory

#### Explanation
Toolkit tracing exporters observe the workflow and can send events to the collector. Keep collector reachability and sensitive-data controls explicit.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **A:** The profile configures inference, not Toolkit workflow exporters.
- **C:** Tool argument schemas do not configure telemetry exporters.
- **D:** Model artifacts do not configure Toolkit tracing.

### Q2
- domain: D8
- subtopic: D8.2
- objective: 8.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

An expense-audit agent's dashboard shows "LLM cost per request" falling 15% after a release, yet finance reports total spend up 10% at flat traffic. Investigation shows the new release fails more often, and users resubmit the same audit two or three times. Which metric would have shown the regression directly?

A. Average input tokens per LLM call
B. Requests per second at the agent's API gateway
C. Cost per successfully completed audit
D. Mean latency of the LLM span

#### Explanation
Normalizing cost by *successful* outcomes captures the cost of failed attempts and resubmissions, which cost per request hides. If each request is cheaper but more of them are needed per success, cost per successful task goes up even though cost per request goes down.

- **A:** Tokens per call can fall while the number of calls needed per success rises, which is exactly this case.
- **B:** Request rate goes up with resubmissions, but on its own it cannot tell repeat attempts from new demand.
- **D:** Latency per call does not reflect how many attempts each successful audit needs.

### Q3
- domain: D8
- subtopic: D8.12
- objective: 8.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

GPU allocation remains 95% after load falls, but NIM active cache occupancy and pending requests approach zero. Which alert is least justified by this evidence?

A. A latency-SLO alert when actual user latency breaches
B. An alert for sustained serving request failures
C. A queue-pressure alert when pending requests stay high
D. A leak page based only on allocated memory

#### Explanation
Inference engines may reserve most device memory. Allocation alone does not establish a leak; compare active use, errors, and user-visible performance.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/observability.html).

- **A:** Observed latency is an appropriate user-impact signal.
- **B:** Serving failures indicate availability problems.
- **C:** Persistent queue pressure is a valid capacity signal.

### Q4
- domain: D8
- subtopic: D8.4
- objective: 8.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A Triton deployment loads several models from a repository. One model version is unavailable while the server process is alive. Which health distinction matters?

A. Model readiness in addition to server liveness
B. Treat server liveness as proof every model version is loaded
C. Use only GPU utilization as the model readiness signal
D. Send requests to an arbitrary loaded model with the same tensor rank

#### Explanation
Triton exposes health/readiness and model lifecycle information. Route against the specific required model/version’s availability.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_management.html).

- **B:** A live server can have an unavailable model.
- **C:** Low or high utilization does not identify loaded versions.
- **D:** Shape similarity does not establish functional equivalence.

### Q5
- domain: D8
- subtopic: D8.5
- objective: 8.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A healthcare scheduling agent stores full traces, including patient messages, and engineers only look at raw traces while debugging recent incidents. Capacity planning needs 18 months of usage trends. Which retention design BEST fits these needs?

A. Keep full-content traces for 18 months so both debugging and trend analysis use one store
B. Keep content traces briefly with restricted access, and keep aggregated metrics for 18 months
C. Delete all traces after 24 hours and rebuild usage trends from billing invoices
D. Keep full-content traces indefinitely, but encrypt them at rest with a customer-managed key

#### Explanation
Tiered retention matches each data type to its purpose. Sensitive, full-fidelity traces are needed only briefly for debugging, while trend analysis needs aggregates that contain no patient content. This minimizes stored PHI without losing capacity-planning data.

- **A:** Keeping patient content for 18 months to answer questions that aggregates can answer violates data minimization.
- **C:** 24 hours is too short for incident debugging, and invoices lack per-workflow detail.
- **D:** Encryption does not reduce how much data is kept or how long, and keeping it indefinitely conflicts with minimization.

### Q6
- domain: D8
- subtopic: D8.6
- objective: 8.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A profiler reports long GPU kernel gaps in a custom inference path. The team needs a system timeline of CPU/GPU activity rather than only agent spans. Which NVIDIA tool is appropriate?

A. NeMo Guardrails dialog-flow tracing alone
B. A NIM model-profile listing alone
C. NVIDIA Nsight Systems
D. An embedding similarity benchmark alone

#### Explanation
Nsight Systems provides system-level performance tracing. Correlate it with request/workflow measurements to avoid optimizing an irrelevant stage.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nsight-systems/).

- **A:** Dialog decisions do not expose the full CPU/GPU system timeline.
- **B:** Profiles list capabilities, not executed kernel timing.
- **D:** Retrieval quality is not a system activity timeline.

### Q7
- domain: D8
- subtopic: D8.7
- objective: 8.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A mortgage-FAQ agent has a thumbs-up/down widget, but only 0.4% of sessions are rated, and most ratings come from very happy or very angry users. The team wants a broader quality signal from production without adding survey prompts. What should they add?

A. A pop-up that requires a rating before the user can close the chat
B. Weekly review of the ten longest conversations by a product manager
C. Twice as many prominent rating buttons, placed on every message
D. Implicit signals: rephrased questions, abandonment, escalation

#### Explanation
Implicit signals are recorded for every session and are less skewed toward extreme experiences. A user asking the same question again in different words, abandoning a task or escalating to a human are strong signs of failure. They can be computed from logs and traces without adding friction.

- **A:** Forced ratings add friction, and ratings given under pressure are unreliable, which the team explicitly wanted to avoid.
- **B:** Ten conversations a week is too few, and the longest ones are a biased sample.
- **C:** More buttons may add a few ratings but keep the same self-selection bias.

### Q8
- domain: D8
- subtopic: D8.8
- objective: 8.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A payments provider announces that its v1 refunds API will be retired in 60 days in favour of v2, which renames several fields. A support agent's `issue_refund` tool calls v1. The team wants the migration to leave the agent's tool-calling behaviour unchanged. What approach BEST achieves this?

A. Keep the tool's LLM-facing name, description and schema, and change only the adapter that calls v2
B. Rename the tool's parameters to match v2's new field names so that the schema mirrors the upstream API
C. Register a second `issue_refund_v2` tool alongside v1 and let the model choose between them
D. Wait for v1 to return errors and then patch the tool, since the agent retries failed calls

#### Explanation
The model's behaviour depends on the tool interface it sees: name, description and argument schema. Keeping that interface stable and changing only the adapter underneath means v2 changes don't reach the LLM. Contract tests and the regression suite then confirm the mapping.

- **B:** Changing parameter names alters what the model sees, which can shift argument quality and tool selection.
- **C:** Two near-identical tools create selection ambiguity and double the attack surface for a refund action.
- **D:** Waiting for failures turns a scheduled change into an incident.

### Q9
- domain: D8
- subtopic: D8.9
- objective: 8.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A research agent occasionally gets stuck calling `web_search` with exactly the same query over and over, because each result page looks new to it. Max iterations is 50, so a stuck run burns many tokens before stopping. Which additional guard catches this pattern EARLIEST?

A. Lower the model temperature to make search queries more deterministic
B. Detect repeated identical tool calls within a run and stop the run or force a replan
C. Alert when the workflow's daily token total exceeds last week's daily average by more than 20%
D. Increase max iterations so that runs have enough steps to finish naturally

#### Explanation
Calling the same tool with the same arguments several times in a row is a cheap, specific signature of a loop. The orchestrator can detect it after a few repeats (for example three) and stop the run or force a replan, long before 50 iterations.

- **A:** Lower temperature makes identical repeats *more* likely, not less.
- **C:** A daily aggregate alert comes hours late and caps nothing per run.
- **D:** More iterations increase the cost of each stuck run.

### Q10
- domain: D8
- subtopic: D8.10
- objective: 8.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

Riva ASR transcribes an equipment code incorrectly, and every later tool call faithfully uses that transcript. Which Riva-specific intervention should be evaluated first?

A. Increase the NIM reasoning budget only
B. Rebuild the retrieval vector index only
C. Riva word boosting with critical-code confirmation
D. Increase TTS speaking rate

#### Explanation
Riva word boosting can favor domain vocabulary without retraining. Validate false substitutions as well as corrected recognition.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/deeplearning/riva/user-guide/docs/).

- **A:** Reasoning over the wrong transcript does not fix the upstream recognition bias.
- **B:** The search input itself is wrong.
- **D:** Output speech speed does not improve ASR recognition.

### Q11
- domain: D8
- subtopic: D8.11
- objective: 8.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

An updated NIM profile passes /v1/health/ready. Which additional release gate is needed for a tool-using agent?

A. No additional gate because readiness grades task quality
B. Only a successful image pull
C. Only an idle GPU memory sample
D. Workflow regressions against the deployed profile

#### Explanation
NIM readiness proves the model can serve according to its health contract. Toolkit/end-to-end evaluation tests application behavior across the release.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/api-reference.html).

- **A:** Readiness is a service state, not a behavioral benchmark.
- **B:** Artifact access says nothing about agent quality.
- **C:** Resource allocation does not evaluate tool behavior.

### Q12
- domain: D8
- subtopic: D8.12
- objective: 8.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A platform team is adding a self-hosted NIM for LLMs 1.x to its Prometheus stack. It wants the NIM's own serving metrics, including the fraction of KV cache in use. Which setup is correct?

A. Scrape the NIM's `/v1/health/ready` endpoint and use its response time as the KV-cache usage signal
B. Scrape the NIM's `/v1/metrics` endpoint, where KV-cache usage appears as `gpu_cache_usage_perc`
C. Scrape node-exporter on the GPU node, whose memory metrics include KV-cache occupancy
D. Parse the NIM container logs for "KV cache" lines and turn them into a metric

#### Explanation
NIM for LLMs exposes Prometheus metrics at `/v1/metrics`. In NIM 1.x they include `gpu_cache_usage_perc` (KV-cache usage, where 1 means 100%) and request gauges such as `num_requests_running` and `num_requests_waiting`. NIM 2.x serves the same endpoint but passes the vLLM backend's native metrics through unchanged, so the equivalents carry a `vllm:` prefix (for example `vllm:kv_cache_usage_perc`). Check your container's `/v1/metrics` output for the exact names.

NVIDIA implementation reference: [Toolkit observability](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **A:** The readiness endpoint reports whether the service can take traffic. It does not report cache occupancy.
- **C:** Node-exporter reports host metrics. The KV cache lives in GPU memory, which the model engine manages.
- **D:** Deriving metrics from logs is brittle when a metrics endpoint already exists.

### Q13
- domain: D8
- subtopic: D8.1
- objective: 8.1
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: A, D

A team runs several prompt versions and two model versions at once behind feature flags. When a bad answer is reported, they want to filter traces to find every run that used the same configuration. Which TWO attributes should be recorded on the agent's spans? (Choose two.)

A. The model identifier and version used for each LLM call
B. The user's full email address, so that traces can be searched by customer
C. The CPU architecture of the pod that served the request
D. The prompt template version (or configuration bundle ID) for the run
E. The complete API key used for the upstream LLM provider

#### Explanation
Recording configuration identity on spans (model version and prompt or bundle version) lets engineers slice traces by release. They can then compare the error rates of configurations running side by side and pull every run affected by a bad version.

- **B:** A raw email address is PII. Use a pseudonymous user ID if customer lookup is needed.
- **C:** CPU architecture doesn't affect which prompt or model produced an answer.
- **E:** Secrets must never be written to telemetry.

### Q14
- domain: D8
- subtopic: D8.2
- objective: 8.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A team is building a health dashboard for a procurement agent that files purchase requests through several tools. Which metric is LEAST useful for judging whether the agent is doing its job well?

A. Task success rate, verified against whether the purchase request was actually created correctly
B. Tool error rate per tool, broken down by error class
C. Average CPU utilization of the API gateway in front of the agent
D. Distribution of steps and tokens per completed task

#### Explanation
The API gateway's CPU is a generic infrastructure metric that changes with traffic and has almost no relationship to whether the agent completes purchase requests correctly or efficiently.

- **A:** Verified task success is the main outcome metric.
- **B:** Tool errors by class show which dependency or model behaviour is failing.
- **D:** Steps and tokens per task show efficiency and loop behaviour.

### Q15
- domain: D8
- subtopic: D8.4
- objective: 8.5
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A legal-research agent stores prompts in a prompt registry. Production reads whichever version carries the `prod` label. An hour after the team moved `prod` from v6 to v7 (a prompt-only change: no tool, model or code changes), citation errors jumped. What should on-call do FIRST?

A. Edit v7 in place to add stricter citation instructions
B. Trip a kill switch to disable the legal-research agent completely
C. Roll back the container image to last week's build
D. Move the `prod` label back to v6, then investigate v7 offline

#### Explanation
Only the prompt changed, and v6 is a known-good version. Moving the label back is an immediate, low-risk mitigation with a predictable result. v7 can then be diagnosed and its failures added to the eval set.

- **A:** Editing a version in place destroys the record of what ran and ships an untested fix.
- **B:** A full shutdown is disproportionate when a known-good version is one pointer change away.
- **C:** The image didn't change, so rolling it back doesn't undo the prompt change and may revert unrelated fixes.

### Q16
- domain: D8
- subtopic: D8.5
- objective: 8.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A consumer-banking agent's analysts need to group traces by customer to study repeat-contact patterns. Policy forbids storing customer IDs or emails in the observability backend. Which approach BEST meets both needs?

A. Replace the customer ID with a keyed hash (HMAC), using a key held in a secrets manager
B. Replace the customer ID with an unsalted SHA-256 hash of the customer's email
C. Store the customer ID in the trace, but restrict dashboard and query access to the analyst group only
D. Drop all customer identifiers, then group traces by IP address instead

#### Explanation
A keyed hash gives a stable pseudonym, so the same customer always maps to the same value and grouping still works. Without the key it cannot be reversed or looked up in a dictionary, and the key stays outside the observability system.

- **B:** An unsalted hash of an email can be reversed by hashing a list of known emails.
- **C:** Access controls don't change the fact that the forbidden identifier is stored.
- **D:** IP addresses are also personal data in many regimes, and they are a poor proxy for a customer.

### Q17
- domain: D8
- subtopic: D8.6
- objective: 8.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

An agent's availability SLO alert fires whenever the 5-minute error rate crosses the burn-rate threshold. It pages several times a week for brief blips that recover on their own, but the team does not want to miss sustained outages. Which change BEST reduces the noise?

A. Replace the 5-minute window with a 24-hour window
B. Page only when both a 1 h and a 5 min window exceed the burn-rate threshold
C. Suppress all pages between midnight and 6 a.m., when blips are most common, and review them in the morning
D. Double the error-rate threshold

#### Explanation
Multi-window burn-rate alerting requires the error budget to be burning fast over a meaningful period (the long window) *and* still burning now (the short window). Brief blips fail the long-window condition, while sustained outages meet both conditions quickly.

- **A:** A 24-hour window alone detects real outages far too slowly.
- **C:** Outages at night go unnoticed.
- **D:** A higher threshold also delays or misses moderate sustained outages.

### Q18
- domain: D8
- subtopic: D8.7
- objective: 8.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

For three months, a tax-assistant team has added every user-reported failure to its eval set and tuned prompts until the whole set passes. The eval score climbed from 71% to 96%, but production escalation rates have not moved. What is the BEST change to the process?

A. Stop collecting user reports, since the eval set is now large enough
B. Replace the eval set with a public tax-QA benchmark
C. Gate on a held-out split of failure cases never used for tuning
D. Raise the pass threshold from 96% to 99%

#### Explanation
Tuning against the same cases the team measures on overfits the prompt to the suite. The score goes up while generalization doesn't. A held-out split of failure-derived cases gives an honest estimate of whether fixes carry over to unseen failures.

- **A:** New failure modes will keep appearing, and the suite would go stale.
- **B:** A public benchmark doesn't reflect this product's real failure distribution.
- **D:** A higher target on an overfit suite makes the overfitting worse.

### Q19
- domain: D8
- subtopic: D8.9
- objective: 8.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A Toolkit ReAct agent repeatedly calls a functioning search tool. Operations needs a hard per-run tool-call ceiling in addition to semantic no-progress detection. Which agent setting is relevant?

A. The agent’s max_tool_calls
B. max_tokens on one NIM request
C. The NIM model cache size
D. The embedding batch size

#### Explanation
Toolkit agent execution limits are distinct from provider token limits. Use both where needed, and define a safe termination/escalation outcome.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **B:** Per-call generation tokens do not directly cap total tool calls.
- **C:** Artifact storage does not bound workflow iterations.
- **D:** Retrieval throughput does not bound agent actions.

### Q20
- domain: D8
- subtopic: D8.12
- objective: 8.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A NIM version exposes inference metrics at /v1/metrics. The Prometheus target instead scrapes /v1/models and reports a parse error. What is the direct correction?

A. Convert the model list into one fake utilization metric
B. Send a chat completion on every scrape
C. Read the readiness Boolean as KV-cache occupancy
D. The documented metrics endpoint

#### Explanation
NIM API endpoints have distinct contracts. Verify the metrics path and metric names for the deployed release before wiring dashboards.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/observability.html).

- **A:** A model inventory is not inference telemetry.
- **B:** A synthetic request is not a metrics exposition endpoint.
- **C:** Service readiness and cache utilization are different signals.

### Q21
- domain: D8
- subtopic: D8.1
- objective: 8.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Toolkit workflow calls several functions but NIM metrics expose only model requests. Which additional instrumentation provides agent-stage visibility?

A. A second scrape of the same NIM metrics at a shorter interval
B. Only the GPU utilization exporter
C. Only load-balancer access logs
D. Correlated Toolkit model and function spans

#### Explanation
NIM serving telemetry and Toolkit workflow telemetry observe different boundaries. Correlate both rather than inferring agent behavior from model health.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **A:** Sampling frequency cannot create absent workflow spans.
- **B:** GPU activity does not identify business-tool stages.
- **C:** Access logs lack the internal function/model hierarchy.

### Q22
- domain: D8
- subtopic: D8.1
- objective: 8.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Toolkit function performs internal Python work before calling a NIM. The profiler attributes all time to the function. How can the author expose the inner helper’s contribution?

A. Supported helper-function tracing
B. Rename the function’s model alias to the helper name
C. Increase the Prometheus scrape frequency only
D. Add more tool examples to the prompt

#### Explanation
Use Toolkit instrumentation at the missing code boundary. Keep this distinct from system/GPU profiling of model execution.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **B:** Naming an inference model does not instrument Python calls.
- **C:** Scraping cannot reveal a span that was never emitted.
- **D:** Examples guide model behavior, not profiler instrumentation.

### Q23
- domain: D8
- subtopic: D8.1
- objective: 8.1
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, B

A team builds a NeMo Agent Toolkit workflow. During development they view traces in a local Phoenix instance and keep a local file of spans. In production, the same workflow must also send spans to the corporate OpenTelemetry Collector, and the platform lead worries that tracing will add latency to every request. Which TWO statements are accurate? (Choose two.)

A. Several tracing exporters, each with its own `_type`, can be configured at once under `general.telemetry.tracing`
B. Telemetry exporters process workflow events asynchronously in the background, off the request path
C. Only one tracing exporter can be active, so the team needs separate configurations for Phoenix and the Collector
D. Each registered function must be decorated by hand before any spans are produced for its tool calls
E. Spans are produced only while `nat eval` is running with the profiler enabled

#### Explanation
The toolkit's observability system is plugin-based. The `tracing` section can hold several named exporters (for example `phoenix`, `otelcollector` and `file`) that run at the same time. Exporters subscribe to the workflow's event stream and process events asynchronously, which keeps telemetry off the hot path.

NVIDIA implementation reference: [Toolkit observability](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **C:** The docs show several exporters running at once in one configuration.
- **D:** LLM and tool calls are captured by the toolkit's built-in instrumentation, with no manual decorators needed.
- **E:** Tracing works for `nat run` and `nat serve` as well. It is not tied to evaluation.

### Q24
- domain: D8
- subtopic: D8.2
- objective: 8.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NIM-backed workflow has good model throughput but poor completed-task throughput. Which NVIDIA tool can expose redundant LLM/tool steps in the workflow?

A. The NIM profile list alone
B. NeMo Agent Toolkit profiler
C. The NIM readiness endpoint alone
D. The NGC container catalog alone

#### Explanation
Toolkit profiles the composition above inference. Its per-step data can reveal repeated calls that serving-only metrics miss.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/improve-workflows/profiler.html).

- **A:** Compatibility listings do not trace executed task steps.
- **C:** Readiness does not measure workflow step count.
- **D:** Artifact discovery does not observe live workflows.

### Q25
- domain: D8
- subtopic: D8.2
- objective: 8.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

After release 3.2 of a data-analysis agent, mean steps per task rose only from 7.1 to 7.8, well inside the alert tolerance. A week later, users complain that some analyses "take forever". Traces show that about 5% of tasks now take 25 or more steps, up from almost none. Which monitoring view would have caught this at release time?

A. Mean tokens per task, with a tighter alert tolerance
B. Total daily LLM calls for the workflow, compared day over day
C. p95 and p99 of steps per task, segmented by release version
D. Median end-to-end latency per task

#### Explanation
A regression in a small tail barely moves the mean or the median. Tail percentiles (or a histogram) of steps per task, split by release, show the new cluster of 25-step runs right away and attribute it to 3.2.

- **A:** Tokens per task follows steps, so its mean is diluted by the 95% of normal tasks in the same way.
- **B:** Total daily calls grow with traffic too, so a 10% rise is ambiguous.
- **D:** The median is by definition insensitive to what happens in the slowest 5% of tasks.

### Q26
- domain: D8
- subtopic: D8.3
- objective: 8.5
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A telecom's support agent routes queries with a closed-set intent classifier (12 labels). After a competitor launched eSIM-only plans, many customers began asking about eSIM transfers, an intent the agent was never designed for. The label distribution looks normal, yet complaints rose. Which drift detector would have surfaced the new intent?

A. Out-of-distribution rate of query embeddings versus reference clusters, then cluster the outliers
B. Monitor the intent classifier's predicted-label distribution daily with a chi-square test against the baseline
C. Monitor average query length in tokens against the baseline
D. Monitor the classifier's average softmax confidence for the top label

#### Explanation
A closed-set classifier forces eSIM questions into existing labels, so the label distribution can look unchanged. Measuring how far new query embeddings lie from the reference data, and clustering the outliers, exposes an emerging intent even when no label captures it.

- **B:** The whole problem is that new intents are hidden inside existing labels, so the label distribution barely shifts.
- **C:** eSIM questions need not differ in length.
- **D:** Classifiers are often confidently wrong on unseen inputs, so softmax confidence is an unreliable out-of-distribution signal.

### Q27
- domain: D8
- subtopic: D8.3
- objective: 8.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

The NIM public model alias remains unchanged after an image rollout, but agent behavior shifts. Which serving detail should the trace metadata include?

A. Only the alias already recorded
B. Actual NIM image, model, and profile identities
C. Only the latest user-visible response
D. Only the load balancer’s IP address

#### Explanation
Correlating actual NIM artifacts with workflow outcomes distinguishes serving changes from input drift.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/profiles.html).

- **A:** It can conceal changes behind the stable endpoint contract.
- **C:** Response content is not a reproducible artifact identifier.
- **D:** Network identity does not establish model/profile identity.

### Q28
- domain: D8
- subtopic: D8.3
- objective: 8.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

Toolkit evaluations regress only when a newly discovered remote MCP tool version is used. What should be versioned alongside the NIM image?

A. Only the NIM model alias
B. Only the GPU driver checksum
C. Only the user’s language setting
D. Tool schemas, metadata, and server/package identities

#### Explanation
Toolkit integrates external capabilities whose contracts can drift independently of inference. Preserve the tool interface and deployment identities needed to reproduce a run.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/mcp-client.html).

- **A:** The model alias cannot identify the changed tool interface.
- **B:** The observed regression is tied to the remote capability version.
- **C:** It does not capture the changed integration.

### Q29
- domain: D8
- subtopic: D8.4
- objective: 8.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

NIM readiness fails during a rollout while liveness remains healthy. What should the service routing policy do?

A. Route requests because liveness already proves model availability
B. Restart the pod immediately on every readiness failure
C. Admit traffic only after model readiness succeeds
D. Switch the agent to a different prompt only

#### Explanation
NIM separates liveness from readiness. Use readiness for traffic admission and appropriate startup/liveness budgets for process recovery.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/api-reference.html).

- **A:** Live process and ready model are different conditions.
- **B:** Startup/model loading may legitimately take time.
- **D:** Prompt changes cannot make an unready model serve.

### Q30
- domain: D8
- subtopic: D8.4
- objective: 8.4
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, E

A wealth-management agent release changed the prompt, updated two tool schemas and migrated long-term memory records to a new format. When quality dropped, the rollback to the previous release failed: the old code crashed reading the new-format memories, and nobody could say which prompt text had been live. Which TWO practices would have made the rollback reliable? (Choose two.)

A. Rebuild the previous release from Git and redeploy it through the normal pipeline
B. Release prompt, tool schemas, model pin and config as one immutable, versioned bundle whose ID is recorded on every trace
C. Store the live prompt as a mutable row in a database and overwrite it on each release
D. Ask the model provider to roll back its model to the date of the previous release
E. Keep state and memory schema changes backward-compatible, or ship them with tested reversible migrations

#### Explanation
Rollback needs two things: an exact, addressable previous configuration (a versioned bundle that traces reference) and state the old code can still read (backward-compatible schemas or reversible migrations). This incident broke both.

- **A:** Rebuilding from Git is slow, and it still crashes on new-format memories.
- **C:** Overwriting a mutable prompt row is exactly why nobody knew which text was live.
- **D:** The model didn't change, and provider rollbacks are outside the team's control.

### Q31
- domain: D8
- subtopic: D8.5
- objective: 8.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Toolkit tracing exporter includes full prompts and tool results. Production policy permits timings and correlation IDs but excludes customer text. Where should minimization happen?

A. Only in the final response shown to the user
B. Only in the NIM model artifact cache
C. Only in the retention job after export
D. The telemetry path before export

#### Explanation
Toolkit observability can expose rich intermediate content. Configure or wrap the supported telemetry path to export only permitted data.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **A:** Traces can already contain the raw intermediate data.
- **B:** Artifact caching is unrelated to exported workflow payloads.
- **C:** Later deletion does not prevent the initial disclosure.

### Q32
- domain: D8
- subtopic: D8.5
- objective: 8.2
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A European e-commerce agent keeps full traces, including user messages, for 90 days for debugging. The company must honour GDPR erasure requests within 30 days. Today, finding one user's data means scanning every trace, which the backend can't do efficiently. Which design BEST satisfies both needs?

A. Shorten trace retention to 7 days so erasure requests become unnecessary
B. Index traces by a pseudonymous user key so one user's traces can be found and deleted, and keep only aggregated metrics beyond the retention window
C. Encrypt each trace with a per-day key and discard a day's key after 90 days
D. Keep traces as they are and answer erasure requests by removing the user from the CRM only

#### Explanation
Erasure requires locating one person's data. Indexing traces by a pseudonymous user key makes targeted deletion practical within 30 days, while the 90-day debugging window stays. Aggregates without personal data can be kept longer.

- **A:** Seven days may not cover debugging needs, and an erasure obligation still applies to data held during that window.
- **C:** Per-day keys make a whole day's data unreadable after 90 days, but they can't erase a single user within 30 days.
- **D:** Erasure covers all copies of personal data, including telemetry.

### Q33
- domain: D8
- subtopic: D8.6
- objective: 8.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

NIM request waiting and cache occupancy rise together, while running sequences maintain normal inter-token latency. What is the first serving-capacity hypothesis?

A. Sequence/KV admission pressure
B. Every tool has become slower by the same amount
C. The model artifact registry is downloading weights on each token
D. The embedding model changed its vector dimension

#### Explanation
NIM queue and cache metrics can distinguish admission pressure from slow active decoding. Confirm with representative context lengths and serving limits.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/observability.html).

- **B:** These serving metrics do not establish tool latency.
- **C:** Artifact loading is not per-token decode behavior.
- **D:** That would not directly explain the stated serving queue/cache pattern.

### Q34
- domain: D8
- subtopic: D8.6
- objective: 8.2
- type: multi
- difficulty: hard
- focus: foundation
- answer: C, E

An SRE team is deciding which conditions should *page* the on-call engineer for a customer-facing loan-servicing agent. Everything else will go to dashboards or tickets. Which TWO conditions belong on the pager? (Choose two.)

A. GPU utilization on any model server node above 85% for 10 minutes
B. A single golden-set case failing in the nightly regression run
C. Fast burn of the task-success SLO error budget, over both the long and the short window
D. Daily token consumption 15% above the trailing weekly average
E. Fast burn of the availability or end-to-end latency SLO error budget

#### Explanation
Pages should mean "users are being hurt now and a human must act". Fast error-budget burn on outcome SLOs (task success) and on service SLOs (availability or latency) meets that bar. The other signals are causes or early warnings that are better handled during working hours.

- **A:** High GPU utilization can be healthy. It is a capacity-planning signal, not user harm.
- **B:** One failed eval case needs triage, not a 3 a.m. page.
- **D:** A 15% daily cost rise deserves a ticket or a cost alert, but it is not urgent user impact.

### Q35
- domain: D8
- subtopic: D8.7
- objective: 8.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A user flags an incorrect answer in a Toolkit UI. Engineers need to reproduce the model/tool path for that answer. Which linkage is most useful?

A. Only the final thumbs-down total
B. Run/trace identity and versioned workflow configuration
C. Only the GPU serial number
D. Only the reranker model’s marketing name

#### Explanation
Toolkit traces provide execution context. Link feedback to that context while minimizing sensitive data and preserving relevant configuration versions.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **A:** An aggregate count cannot identify the failing execution.
- **C:** Hardware identity does not reconstruct prompt/tool inputs.
- **D:** Model family alone cannot identify a particular run.

### Q36
- domain: D8
- subtopic: D8.7
- objective: 8.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

An insurance-claims agent has built up 1,200 escalated conversations that were never turned into eval cases. Two annotators are available for one week, enough to label about 250 cases. Escalations span many failure types, and a few involve incorrect payout amounts. How should the team spend the labelling budget?

A. Label the 250 most recent escalations, since they best reflect current behaviour
B. Label 250 escalations chosen uniformly at random from the 1,200
C. Cluster escalations by failure mode, sample within each cluster, and over-weight high-severity clusters such as payout errors
D. Label the 250 longest conversations, since they contain the most information per case

#### Explanation
Paying down eval debt with a limited budget works best with stratified sampling. Clustering covers each failure mode instead of letting common, low-impact issues dominate, and over-weighting severe clusters makes sure the costly failures (wrong payouts) get regression coverage.

- **A:** Recency sampling can miss whole failure modes and ignores severity.
- **B:** Uniform random sampling under-represents rare but severe failures.
- **D:** Length is a poor proxy for importance, and long conversations cost more to label.

### Q37
- domain: D8
- subtopic: D8.8
- objective: 8.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

After upgrading a Toolkit MCP integration, tool aliases no longer match the names in the workflow’s tool list. NIM generation remains healthy. Which configuration boundary should be checked?

A. Only the NIM quantization profile
B. Only the GPU driver version
C. Only the vector index distance function
D. Discovered MCP names, overrides, and workflow references

#### Explanation
Toolkit builds its callable tool set from registered functions and function groups. Verify discovered names and overrides before changing the model provider.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/mcp-client.html).

- **A:** Inference precision does not resolve a missing function name.
- **B:** The symptom concerns application tool registration.
- **C:** Vector scoring does not repair MCP aliases.

### Q38
- domain: D8
- subtopic: D8.8
- objective: 8.2
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A procurement agent loads its tools from a third-party MCP server run by a supplier. One morning, the server renamed `create_po` to `submit_purchase_order`, added a required `cost_center` argument and reworded several descriptions. The agent began failing or choosing the wrong tools, and nobody on the team knew anything had changed. Which TWO controls would detect or prevent this? (Choose two.)

A. Pin the MCP server to a specific version or image digest instead of a floating "latest"
B. Tell the model in the system prompt to adapt to renamed tools automatically
C. Increase tool-call retries so that failed calls are attempted again with the same arguments
D. Snapshot the server's advertised tool list and schemas, and alert or fail closed when they differ from the approved snapshot
E. Cache the previous day's tool results so the agent can answer from the cache when calls fail

#### Explanation
Tool definitions from an external MCP server are an upstream dependency that can drift. Pinning the version turns changes into deliberate upgrades. Diffing the advertised tools and schemas against an approved snapshot detects any change that still gets through (including rewording, which is also a tool-poisoning vector) before it reaches users.

- **B:** Silent adaptation hides the change and can't supply a missing required argument correctly.
- **C:** Retrying with the same arguments against a changed schema fails the same way.
- **E:** Cached results for a purchase-order action are wrong. It is a side-effecting call, not a lookup.

### Q39
- domain: D8
- subtopic: D8.8
- objective: 8.2
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A field-service agent's tools share one pool of 64 worker threads. The CRM that one tool calls becomes slow (p99 of 30 s) but doesn't fail. Within minutes, the parts-inventory and scheduling tools, whose own dependencies are healthy, also start timing out. What is the BEST architectural fix?

A. Increase the shared worker pool to 256 threads
B. Set per-dependency timeouts and bulkheads (a separate concurrency pool per dependency), with a circuit breaker on the CRM
C. Move the CRM tool to the end of the tool list so the model calls it less often
D. Remove timeouts on the CRM tool so its requests eventually complete

#### Explanation
One slow dependency filled the shared pool with blocked threads and starved the unrelated tools. A cascading failure. Bulkheads isolate each dependency's concurrency, per-dependency timeouts limit how long each call can hold a slot, and a circuit breaker fails CRM calls fast while the CRM is slow.

- **A:** A bigger shared pool only delays exhaustion when the CRM stays slow.
- **C:** Tool order in the prompt is not a reliable way to control load, and the CRM tool is still needed.
- **D:** Removing timeouts makes threads block longer and worsens the exhaustion.

### Q40
- domain: D8
- subtopic: D8.9
- objective: 8.2
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A B2B document-drafting agent serves 400 tenants through per-tenant API keys. Overnight, total LLM spend rose 5×. Per-run step counts and tokens per task are normal, and per-run budget guards never fired. What would have detected and contained this FASTEST?

A. Per-tenant usage metrics with anomaly alerts and enforced quotas
B. A lower per-run token budget for all tenants
C. A loop detector that stops runs with repeated identical tool calls
D. A weekly spend report broken down by workflow

#### Explanation
Normal per-run behaviour with a 5× total rise means *volume*: for example, one tenant's integration stuck in a retry loop, or a leaked key. Attributing usage per tenant exposes which key is responsible, anomaly alerts fire quickly, and quotas cap the damage automatically.

- **B:** Each run was already within budget. The problem is the number of runs.
- **C:** There are no repeated tool calls within a run to detect.
- **D:** A weekly report arrives days too late and doesn't attribute usage to tenants.

### Q41
- domain: D8
- subtopic: D8.9
- objective: 8.2
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A team is hardening an autonomous research agent against runaway runs that loop or grow context without bound. All of the following are effective runaway guards EXCEPT:

A. A per-run cap on total tokens that ends the run and returns a partial result
B. A max-iterations limit enforced by the orchestrator
C. Raising the per-call `max_tokens` so that the model can finish in fewer steps
D. Detecting repeated identical tool calls or observations and forcing a stop or replan

#### Explanation
A larger per-call output limit doesn't bound anything about the run. It lets each call produce more tokens, and a looping agent keeps looping with bigger calls. The other three put hard limits on the run from outside the model or detect loop signatures directly.

- **A:** A per-run token budget directly caps the cost of any run.
- **B:** An iteration cap bounds the number of steps whatever the model decides.
- **D:** Loop-signature detection catches stuck runs early.

### Q42
- domain: D8
- subtopic: D8.10
- objective: 8.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A Triton ensemble invokes preprocessing and inference. Inference-only benchmarks pass, but the ensemble fails on input dimensions. Where should diagnosis begin?

A. Only the downstream agent’s system prompt
B. Ensemble tensor mappings and component contracts
C. Only the NIM served-model alias
D. Only the vector retrieval threshold

#### Explanation
Triton ensembles connect model outputs to model inputs. Names, shapes, dtypes, and batching semantics must align across the steps.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/ensemble_models.html).

- **A:** The reported error occurs in model tensor integration.
- **C:** An unrelated alias does not repair ensemble mappings.
- **D:** Retrieval relevance is not the failed tensor contract.

### Q43
- domain: D8
- subtopic: D8.10
- objective: 8.2
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A UK customer asked a multinational bank's policy agent about overdraft fees and got the EU fee schedule. The trace shows:

1. Retriever span: query "overdraft fees", metadata filter `region=EU`, top-5 chunks all from the EU schedule
2. The UK schedule exists in the index with `region=UK`
3. LLM span: the answer accurately summarizes the retrieved EU chunks

Where is the root cause?

A. Generation: the LLM should have noticed from the chat that the user was British
B. Embedding: the embedding model can't tell UK and EU fee documents apart
C. Index freshness: the UK schedule was not ingested
D. Retrieval: the metadata filter value was derived incorrectly for this user

#### Explanation
The trace shows the wrong `region` filter applied before similarity search, which excluded the UK document that is in the index. Generation was faithful to what it received. The fix belongs where the filter value comes from (for example, the user's profile rather than a default or an inferred region), plus a regression case.

- **A:** The LLM answered faithfully from its context. It never saw UK content.
- **B:** Filtering happened before any similarity comparison, so the embedding model's quality is irrelevant here.
- **C:** Step 2 confirms the UK schedule is in the index.

### Q44
- domain: D8
- subtopic: D8.10
- objective: 8.2
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, C

A calendar agent told a user "Your meeting with Priya is booked for Thursday 3 pm." No meeting exists. The trace shows:

1. LLM span: tool call `create_event(start="Thursday 3pm", attendees=["priya@corp"])`
2. Tool span: HTTP 400, body `{"error": "start must be ISO-8601 datetime"}`
3. LLM span: final message confirming the booking

Which TWO root causes does the trace support? (Choose two.)

A. The model produced a malformed argument that the tool's schema didn't constrain or illustrate with an example
B. The retriever returned an outdated version of Priya's calendar
C. The agent confirmed success without checking the tool result, so the error observation was ignored
D. The calendar service was down and returned an infrastructure error
E. The model server serving the model was overloaded and truncated the response

#### Explanation
There are two separate defects. First, the argument format was wrong: the fix is a schema with an explicit datetime format and an example, plus validation before the call. Second, the agent told the user the action had succeeded even though the tool failed. The fix is to surface tool errors clearly and add a check that confirmations only follow successful results.

- **B:** No retrieval step appears in the trace.
- **D:** HTTP 400 with a validation message is a client-side argument error. The service was up and responded.
- **E:** The final message was complete. Nothing shows overload or truncation.

### Q45
- domain: D8
- subtopic: D8.10
- objective: 8.2
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A customer-onboarding agent failed on 3,000 of 60,000 runs last month. Leadership wants the team to fix "the biggest problem" first, with two engineers for one sprint. Which approach BEST identifies what to fix?

A. Classify a sample of failed traces into a failure taxonomy (with an LLM judge calibrated by human spot checks), then rank modes by frequency × impact
B. Read the 20 most recent failed traces and fix whatever pattern appears most
C. Switch to a larger model, since that tends to reduce every failure type at once
D. Sort failures by end-to-end latency and fix the slowest runs first

#### Explanation
Root-cause work at scale needs a structured tally: a taxonomy (wrong tool, bad arguments, bad retrieval, bad plan, generation, infrastructure), classification of a representative sample, and a Pareto ranking by frequency and severity. That points the sprint at the fix with the most impact.

- **B:** Twenty recent traces are a small, recency-biased sample and may miss the dominant mode.
- **C:** A bigger model doesn't fix bad retrieval, broken tools or infrastructure failures, and it adds cost without a diagnosis.
- **D:** Latency is not the same as failure impact, and many failures are fast.

### Q46
- domain: D8
- subtopic: D8.11
- objective: 8.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, D

A platform team wants its agent regression suite triggered automatically by the changes that can alter agent behaviour, without running it on every operational event. Which TWO events should trigger the suite? (Choose two.)

A. The HPA scaling the agent deployment from 4 to 9 replicas
B. An update of the LLM serving container image, even when the model name is unchanged
C. Rotation of the NGC API key used to pull images
D. A switch to a new embedding model, followed by re-indexing of the retrieval corpus
E. Changing the application log level from INFO to DEBUG

#### Explanation
A new model server image can change the inference engine, runtime or selected optimized profile, which can shift outputs and tool-call formatting even with the same model name. A new embedding model changes what gets retrieved. Both can change agent behaviour, so both should trigger regression evals.

- **A:** Replica scaling changes capacity, not model outputs.
- **C:** Rotating a credential doesn't change inference behaviour.
- **E:** Log verbosity doesn't affect what the agent does.

### Q47
- domain: D8
- subtopic: D8.11
- objective: 8.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

For a quarterly upgrade, a team moved the agent from model M1 to M2 *and* moved its LLM-as-judge from J1 to J2, because J2 was newer. The regression score fell from 84 to 77, and the team can't agree whether M2 is worse. What should they have done?

A. Use M2 as its own judge, since a newer model judges more accurately
B. Accept the 77 as the new baseline, since newer models change scoring norms
C. Keep the judge (model, prompt and rubric) pinned at J1 while comparing M1 and M2, and upgrade the judge separately
D. Replace the judge with the thumbs-up rate from the first week in production

#### Explanation
Changing the system under test and the measuring instrument at the same time confounds the result. Keeping the judge fixed isolates the effect of the model change. Upgrading the judge is a separate step, validated against human labels.

- **A:** Self-judging introduces self-preference bias, and it still changes the instrument.
- **B:** Accepting the drop without diagnosis may ship a real regression.
- **D:** Production thumbs are sparse, biased, lagging and not comparable to the offline score.

### Q48
- domain: D8
- subtopic: D8.11
- objective: 8.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A team is designing a nightly regression evaluation for a customer-service agent that can issue refunds, send emails and update CRM records. Which design choice is NOT appropriate?

A. Replay last night's real conversations through the agent with its production tool credentials, so results reflect real systems
B. Stub side-effecting tools (refunds, email, CRM writes) or route them to a sandbox, and record every call they receive for assertions
C. Fix the eval dataset and generation settings, and repeat runs often enough to separate real changes from run-to-run noise
D. Gate on preset thresholds for task success, trajectory checks, and cost or steps per task

#### Explanation
Running evals with production credentials against side-effecting tools can issue real refunds, send real emails and corrupt CRM data. Scheduled evals must isolate side effects. The other choices are sound regression-eval practices.

- **B:** Stubbing or sandboxing side effects is exactly how evals should handle them.
- **C:** Fixed data and settings, with repeated runs, make comparisons meaningful given nondeterminism.
- **D:** Preset gates on quality, trajectory and efficiency make the check objective and catch cost regressions too.

### Q49
- domain: D8
- subtopic: D8.12
- objective: 8.1
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, B

A new SRE sees that the NVIDIA DCGM dashboard for an LLM NIM pod shows GPU framebuffer memory at 94% used, even at 03:00 when traffic is almost zero. They propose an alert on "GPU memory > 90%". Which TWO statements are accurate? (Choose two.)

A. High GPU memory use at idle is expected, because the inference engine preallocates most GPU memory for the KV cache at startup
B. The NIM's KV-cache usage metric shows how much of that preallocated cache active requests occupy, which makes it a better saturation signal
C. GPU memory at 94% means the NIM will reject new requests, so the alert is correct
D. Idle-time memory use means a memory leak, and the pod should be restarted nightly
E. DCGM memory metrics include the queue of waiting requests, so they already measure saturation

#### Explanation
LLM serving engines reserve a large block of GPU memory for the KV cache when they start, so framebuffer usage stays high whatever the load. Real saturation shows in how full that cache is (the NIM's KV-cache usage metric), in waiting requests and in TTFT.

NVIDIA implementation reference: [Toolkit observability](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **C:** High memory use alone doesn't mean requests are being rejected. The idle reading proves it.
- **D:** A constant reservation is by design, not a leak.
- **E:** DCGM reports device metrics. Request queues are serving-engine metrics.

### Q50
- domain: D8
- subtopic: D8.12
- objective: 8.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A contract-review agent started stuffing about 20k tokens of retrieved clauses into every prompt, up from about 3k. On the same NIM 1.x replicas and at the same request rate, `num_requests_running` fell from about 60 to about 15 at peak, `num_requests_waiting` climbs steadily, `gpu_cache_usage_perc` sits near 1, and GPU compute utilization is only moderate. What does this pattern indicate?

A. GPU compute is the bottleneck, so the team should move to GPUs with more FLOPS
B. The NIM is misconfigured, because running requests should stay constant whatever the prompt length
C. The embedding NIM is slow and is starving the LLM NIM of requests
D. KV-cache capacity limits concurrency: longer contexts fit fewer sequences, so requests queue

#### Explanation
Each active sequence needs KV cache in proportion to its context length. With prompts about 7× longer, far fewer sequences fit in the cache, so running requests fall, the rest wait, and cache usage stays pinned while compute is under-used. Remedies include trimming context (better reranking, fewer chunks), prefix caching for shared context, or more replicas and memory.

NVIDIA implementation reference: [Toolkit observability](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/observe/observe.html).

- **A:** Only moderate compute utilization shows that FLOPS are not the limit.
- **B:** How many requests can run at once depends on available KV cache, which depends on context length.
- **C:** A starved LLM NIM would have *no* waiting requests. Here the queue grows.

