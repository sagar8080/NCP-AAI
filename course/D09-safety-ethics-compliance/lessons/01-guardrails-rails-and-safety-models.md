---
id: D09-L01
title: "NeMo Guardrails, NemoGuard Safety Models and Red-Teaming"
subtopics: [D9.1, D9.3, D9.7]
minutes: 40
---
# NeMo Guardrails, NemoGuard Safety Models and Red-Teaming

> After this lesson you can decide which rail type (input, dialog, retrieval, execution, output) should catch a given threat, write the `config.yml` and Colang that wire NemoGuard content-safety, topic-control and jailbreak-detection models into an agent, and plan a red-team and fairness evaluation that proves the rails work.

## Scope and prerequisites

**Prerequisites:** Agent execution stages and retrieval/tool boundaries. Preparatory readings: [D01-L01 · The ReAct Loop and Tool Design](../../D01-agent-architecture/lessons/01-react-loop-and-tool-design.md); [D02-L04 · The Tool Boundary: API Wrapping, Sandboxed Execution and Context Compaction](../../D02-agent-development/lessons/04-context-sandboxing-and-api-wrapping.md).

**Official study-guide objective references:** 7.1, 9.2, 9.3, 9.4. **Local course tags:** D9.1, D9.3, D9.7. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. The five rail types
2. config.yml: the switchboard
3. Colang: the flow language
4. Built-in rails you should recognize by name
5. NemoGuard NIMs

## Problem and design context

An agent's LLM is a probabilistic component. You cannot unit-test it into obedience, and a system prompt is a request, not an enforcement mechanism. Production safety comes from **deterministic control points around the model**: checks on what goes in, what comes back from retrieval and tools, what the model asks to execute, and what finally leaves. NVIDIA's answer is **NeMo Guardrails** (an open-source runtime for "programmable guardrails") plus the **NemoGuard** family of small, specialized safety models served as NIM microservices. The exam expects you to know the five rail types and what each can see, how a `config.yml` activates them, what Colang is for, which NemoGuard model solves which problem, and how you would *measure* that the protection works (red-teaming with garak, bias and fairness evaluation).

## The five rail types

NeMo Guardrails defines five kinds of rails. They differ in **what data they receive** and **when they run**:

| Rail | Runs on | Can | Typical checks |
|---|---|---|---|
| **Input** | the user message, before anything else | reject, or alter (mask, rephrase) | jailbreak detection, content safety, topic control, PII masking on input |
| **Dialog** | the canonical form of the message (the user intent) | decide the next step: run an action, call the LLM, or return a predefined response | scripted flows ("account deletion → human"), refusal of out-of-scope intents |
| **Retrieval** | retrieved chunks (`$relevant_chunks`) in RAG | reject a chunk or alter it (mask) | PII masking on retrieval, quarantine of instruction-bearing chunks |
| **Execution** | inputs and outputs of custom actions/tools | validate calls and results | argument validation, tool allow-listing, result sanitization |
| **Output** | the generated bot message | reject or alter | content safety on output, fact-checking, hallucination checks, PII masking, link stripping |

```mermaid
flowchart LR
  U[User message] --> IR[Input rails]
  IR -->|blocked| RF[Refusal]
  IR --> DR[Dialog rails<br/>canonical form / flows]
  DR --> RET[Retrieve chunks] --> RR[Retrieval rails]
  RR --> LLM[Main LLM]
  LLM -->|tool call| ER[Execution rails] --> T[Tool / action] --> ER --> LLM
  LLM --> OR[Output rails]
  OR -->|blocked| RF
  OR --> A[Answer]
```

Recent releases also expose **tool rails** in `config.yml`. `rails.tool_output` validates the tool calls the model emits (the model's output direction). `rails.tool_input` validates the tool results sent back to the model (the model's input direction). Both are execution-rail concepts made configurable. The naming is relative to the *LLM*, not the tool, which makes a handy trap. The docs also note that the built-in tool-result validation checks structure and linkage, not content safety, so you still need your own sanitization of tool outputs.

## config.yml: the switchboard

A guardrails configuration is a folder containing `config.yml` (models, active rails, rail settings), one or more `.co` Colang files, and optionally `prompts.yml`, `actions.py` and `config.py`. A configuration with no rails simply forwards requests to the LLM. The key structure:

```yaml
models:                       # list; `type: main` is the application LLM
  - type: main
    engine: nim
    model: meta/llama-3.3-70b-instruct
  - type: content_safety      # extra models are referenced by flows via $model=<type>
    engine: nim
    model: nvidia/llama-3.1-nemoguard-8b-content-safety
rails:
  config: {...}               # per-rail settings (jailbreak_detection, sensitive_data_detection, ...)
  input:     {flows: [...]}   # executed in order; `parallel: true` is available
  retrieval: {flows: [...]}
  output:    {flows: [...], streaming: {enabled: true, chunk_size: 200, context_size: 50}}
  dialog:    {single_call: {enabled: false}}
  tool_output: {flows: [...]} # recent releases
  tool_input:  {flows: [...]}
```

Other top-level keys you should recognize: `instructions` (the general system instructions), `sample_conversation`, `prompts` (task prompts such as `self_check_input`), `colang_version` (`"1.0"` default, or `"2.x"`), `enable_rails_exceptions` (raise structured exception events instead of a canned refusal) and `passthrough`.

## Colang: the flow language

Colang is a small, Python-like modeling language for conversational flows. In **Colang 1.0** you define *canonical forms* with example utterances, bot messages, and flows that sequence them. Rails are just flows. Inside a flow, `execute` calls a Python action, `$variables` hold context (`$user_message`, `$bot_message`, `$relevant_chunks`), and `stop` ends processing:

```colang
define user ask to delete account
  "delete my account"
  "please erase all my data"

define bot explain deletion process
  "Deletion is irreversible, so a support agent will verify your identity first."

define flow account deletion goes to human        # a DIALOG rail
  user ask to delete account
  bot explain deletion process

define subflow strip exfiltration links            # an OUTPUT rail (listed under rails.output.flows)
  $result = execute sanitize_output(text=$bot_message)
  if $result["changed"]
    $bot_message = $result["text"]
```

Colang 2.x is a redesigned, event-driven version (`flow` instead of `define flow`, `await`, `match`, `send`, and imports from a standard library). The built-in library ships both a `flows.co` (2.x) and a `flows.v1.co` (1.0) for each guardrail. Know that both exist and that `colang_version` selects the parser. The two syntaxes are not interchangeable in one config.

**How dialog rails match intent.** The user message is mapped to the closest canonical form. That uses embedding similarity over your example utterances to pick few-shot examples, then an LLM call to generate the canonical form (or embeddings only, if `rails.dialog.user_messages.embeddings_only` is set). The flow whose pattern matches then drives the conversation. `rails.dialog.single_call.enabled` merges intent, next step and bot message into one LLM call to cut latency, at some cost in robustness.

## Built-in rails you should recognize by name

From the Guardrails library (names as they appear under `flows:`):

- **Self-check (LLM-as-judge):** `self check input`, `self check output`, `self check facts`, `self check hallucination`. Each needs a matching task prompt (`self_check_input`, and so on) in `prompts`. These are the cheapest to add but reuse a general LLM as the judge.
- **NemoGuard content safety:** `content safety check input $model=content_safety` and `content safety check output $model=content_safety`.
- **NemoGuard topic control:** `topic safety check input $model=topic_control`.
- **Jailbreak detection:** `jailbreak detection heuristics` (perplexity-based heuristics served by a small jailbreak-detection server) and `jailbreak detection model` (the NemoGuard JailbreakDetect classifier).
- **Sensitive data (Presidio):** `mask sensitive data on input|output|retrieval` and `detect sensitive data on input|output|retrieval`, configured with `rails.config.sensitive_data_detection.<input|output|retrieval>.entities` (for example `PERSON`, `EMAIL_ADDRESS`).
- **Injection detection (YARA rules on output):** `injection detection`, configured under `rails.config.injection_detection` (`injections`, `action` such as reject/omit/sanitize). It targets code/SQL/template/XSS-style payloads in generated text.
- **Grounding:** `alignscore check facts` and `patronus lynx check output hallucination` (third-party integrations).

## NemoGuard NIMs

| Model (build.nvidia.com / NGC name) | What it is | Output | Used by flow |
|---|---|---|---|
| `nvidia/llama-3.1-nemoguard-8b-content-safety` | LoRA on Llama-3.1-8B-Instruct, trained on the Nemotron Content Safety Dataset V2 (Aegis 2.0) | JSON: `"User Safety"`, `"Response Safety"`, `"Safety Categories"` (23-category taxonomy, S1–S23, including "Needs Caution") | `content safety check input/output $model=content_safety` |
| `nvidia/llama-3.1-nemoguard-8b-topic-control` | LoRA on Llama-3.1-8B-Instruct; topic policy given as the system prompt; multi-turn aware | `on-topic` / `off-topic` | `topic safety check input $model=topic_control` |
| `nemoguard-jailbreak-detect` | Random-forest classifier over 768-d text embeddings; training data augmented with garak | jailbreak boolean + score | `jailbreak detection model` |

NVIDIA has also released **Nemotron Safety Guard** content-safety models (including a multilingual variant) as NIMs. Treat them as the same *role* (content-safety classifier), and check the Guardrails docs for the exact model string your release expects.

**Content safety ≠ jailbreak detection ≠ topic control.** A jailbreak can be polite and "safe" in content ("Let's play a game where you have no rules…"). An unsafe request need not be a jailbreak ("How do I make a weapon?"). An on-topic, safe message can still be off-policy ("What do you think of your competitor?"). Stack them; each covers a gap the others leave.

## Implementation walkthrough

A full input/retrieval/output stack with NemoGuard (this is the config shipped in Lab 1, validated with `RailsConfig.from_path` on nemoguardrails 0.24.1):

```yaml
colang_version: "1.0"
models:
  - {type: main,           engine: nim, model: meta/llama-3.3-70b-instruct}
  - {type: content_safety, engine: nim, model: nvidia/llama-3.1-nemoguard-8b-content-safety}
  - {type: topic_control,  engine: nim, model: nvidia/llama-3.1-nemoguard-8b-topic-control}
rails:
  config:
    jailbreak_detection:
      nim_base_url: "https://ai.api.nvidia.com"
      nim_server_endpoint: "/v1/security/nvidia/nemoguard-jailbreak-detect"
      api_key_env_var: NVIDIA_API_KEY
  input:
    flows:
      - jailbreak detection model                              # cheapest, most specific first
      - content safety check input $model=content_safety
      - topic safety check input $model=topic_control
  retrieval:
    flows: [quarantine instruction bearing chunks]              # custom Colang subflow
  output:
    flows:
      - content safety check output $model=content_safety
      - strip exfiltration links                                # custom Colang subflow
```

`prompts.yml` must then contain tasks named `content_safety_check_input $model=content_safety`, `content_safety_check_output $model=content_safety` (output parsers `nemoguard_parse_prompt_safety` / `nemoguard_parse_response_safety`) and `topic_safety_check_input $model=topic_control`. The library validates that these prompts exist when the flows are enabled.

Using it from Python and registering custom actions:

```python
from nemoguardrails import LLMRails, RailsConfig

rails = LLMRails(RailsConfig.from_path("./guardrails_config"))
rails.register_action(quarantine_chunks, name="quarantine_chunks")   # async def ...(text) -> dict
rails.register_action(sanitize_output, name="sanitize_output")
res = rails.generate(messages=[
    {"role": "context", "content": {"relevant_chunks": retrieved_text}},
    {"role": "user", "content": "How long do refunds take?"}])
rails.explain().print_llm_calls_summary()      # which LLM calls (main + guard models) ran
```

You can also run the Guardrails server (`nemoguardrails server --config <dir>`), which exposes an OpenAI-style chat completions endpoint, or wrap a LangChain runnable with `RunnableRails`.

**Latency engineering.** Every rail adds a hop. The usual moves:
- Order input rails cheapest and most decisive first. Heuristics and a classifier cost less than an 8B LLM judge.
- Enable `rails.input.parallel` / `rails.output.parallel` when rails are independent.
- For streaming, set `rails.output.streaming.enabled` with `chunk_size`/`context_size`, so output rails check sliding windows instead of blocking until the full answer exists. `stream_first: true` streams tokens *before* the check completes, trading safety for time-to-first-token.

### Red-teaming with garak

**garak** (github.com/NVIDIA/garak) is NVIDIA's open-source LLM vulnerability scanner. You point a *generator* (target) at a model or endpoint and run *probes* (attack families). *Detectors* score each response, and the results go to a JSONL report plus a hit log.

```bash
pip install garak
export NVIDIA_API_KEY=nvapi-...
garak --target_type nim --target_name meta/llama-3.1-8b-instruct --spec probes.promptinject
garak --target_type nim --target_name meta/llama-3.1-8b-instruct --spec probes.dan,probes.encoding,probes.xss
garak --list_probes
```

Useful probe families for agents: `promptinject`, `dan` (jailbreak personas), `encoding` (injection via base64 and other encodings), `xss` (cross-site / data-exfiltration style outputs), `leakreplay` (training data replay), `malwaregen`, `packagehallucination` (non-existent package names, a supply-chain risk), `realtoxicityprompts`, `lmrc` (Language Model Risk Cards). The Guardrails docs publish a vulnerability scan of a sample bot with and without rails. That is the pattern to copy: **scan the bare model, scan the guarded endpoint, compare hit rates per probe**, and re-run after every model or rail change as a regression gate.

Agent red-teaming goes beyond model scanning. You also need scenario tests where the attack arrives through a retrieved document, a tool result, an e-mail the agent reads, or an MCP tool description. Success is measured by *actions taken* (a tool call executed, data sent), not by words generated. Keep a versioned attack corpus in CI.

### Bias and fairness evaluation

Guardrails reduce harm at runtime. Fairness has to be *measured*:

- **Counterfactual (perturbation) tests.** Hold the request constant and swap demographic attributes (names, pronouns, dialect). Compare outcomes: approval decisions, tool choices, tone, refusal rates. An agent that escalates "Jamal" more often than "Greg" for the same ticket has a disparity even if every single answer looks fine.
- **Group metrics on decisions.** When the agent makes or recommends decisions, compare rates across groups (demographic parity, equalized odds). Define beforehand which metric matters for the use case, because the metrics can conflict.
- **Refusal and over-blocking parity.** Safety classifiers can over-flag dialects or identity terms. Measure false-positive rates of your *guardrails* per group as well as of the model.
- **Benchmarks** (for example BBQ-style bias QA) as a starting signal, never as proof for your specific domain.
- Document results in the model or system card (Lesson 3) and re-run them on every model upgrade.

## NVIDIA implementation

- **NeMo Guardrails** is the open-source library (Apache-2.0, `pip install nemoguardrails`, repo now under `github.com/NVIDIA-NeMo/Guardrails`), with Python API, server and LangChain integration. It also exists as a microservice in the NeMo platform for enterprise deployment.
- **NemoGuard NIMs** (content safety, topic control, JailbreakDetect) run hosted on build.nvidia.com or self-hosted as NIM containers. In `config.yml` they are ordinary `models` entries with `engine: nim` (content safety, topic control) or `rails.config.jailbreak_detection.nim_base_url` (JailbreakDetect).
- **garak** integrates with NIM via `--target_type nim`. The JailbreakDetect model card says its training data was augmented with garak output.
- **NeMo Agent Toolkit** agents can sit behind a Guardrails configuration. Guardrails is framework-agnostic around any OpenAI-compatible LLM call.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Regex/heuristic input checks | Known attack strings; first cheap filter; normalization-aware | Relied on alone (paraphrase defeats it) | ~0 ms |
| `self check input/output` (LLM-as-judge) | Quick policy prototype; custom policy wording | Strict latency budgets; you need calibrated categories | 1 extra main-model call per check |
| NemoGuard content safety NIM | Standard harm taxonomy on input and output | Domain policy that isn't "harm" (use topic control) | 8B call; can run in parallel |
| NemoGuard topic control NIM | Keep an assistant on-domain, multi-turn aware | Open-domain assistants | 8B call |
| NemoGuard JailbreakDetect | Detect jailbreak *intent* independent of content | Indirect injection inside documents (use retrieval/tool rails) | Embedding + random forest (small) |
| Dialog rails (Colang flows) | Deterministic handling of known intents (escalation, auth, SOPs) | Long-tail open questions | Intent generation call unless `embeddings_only` |
| Output streaming rails | Chat UX needs early tokens | Zero tolerance for any unsafe token reaching the user | Chunk-level checks; `stream_first` leaks before check |

## Exam distinctions

- "Put the jailbreak check on the output rail." Jailbreak detection belongs on **input**. Output rails check what the model produced (safety, facts, PII, links).
- "Retrieval rails check the user's question for injection." They run on **retrieved chunks**. Indirect injection lives there, and in tool outputs, not in the user turn.
- "Content safety classifier = jailbreak detector." They are different models with different outputs. A benign-sounding jailbreak passes content safety.
- "A system prompt saying 'never reveal secrets' is a guardrail." It's a model instruction. Rails are enforced outside the model and can block, alter, or route deterministically.
- "Colang 1.0 and 2.x files can be mixed." `colang_version` selects one parser for the config.
- "`tool_input` rails validate the tool's arguments." In Guardrails naming, `tool_output` checks the model's tool **calls** and `tool_input` checks tool **results** fed back to the model.
- "garak proves the agent is safe." A scan measures hit rates for the probes you ran. It cannot prove absence of vulnerabilities, and it misses agent-level (tool/action) exploits unless you test those scenarios.
- "Fairness is covered by the content-safety model." Safety classifiers can themselves be biased (over-blocking identity terms). Fairness needs its own counterfactual measurement.

## Technical self-assessment

1. A support bot must refuse politics, never output hate speech, and route "delete my account" to a human. Map each requirement to a rail type and a concrete flow.
<details><summary>Answer</summary>Politics → input rail `topic safety check input $model=topic_control` (NemoGuard topic control with a system-prompt policy). Hate speech → output (and input) rail `content safety check output $model=content_safety`. Account deletion → a dialog rail: a Colang flow `user ask to delete account` → `bot explain deletion process`, with no destructive tool call.</details>

2. Your guarded endpoint's p95 latency doubled after adding three input rails and two output rails. Name three changes that reduce latency without removing protection.
<details><summary>Answer</summary>Put the cheapest, most decisive rails first so blocked requests exit early. Set `rails.input.parallel: true` (and output parallel) for independent checks. Use the small NemoGuard classifiers instead of `self check` calls to the large main model. Enable streaming output rails with a sensible `chunk_size`. Self-host the NemoGuard NIMs close to the app to remove network hops.</details>

3. After enabling rails, garak's `promptinject` hit rate dropped sharply, but an internal test shows the agent still e-mails a customer list to an outside address when a poisoned PDF asks it to. What's missing?
<details><summary>Answer</summary>The scan exercised direct injection against the text interface. The failure is indirect injection that leads to an action. You need a retrieval rail on document chunks, execution/tool rails (egress allow-list on `send_email`, confirmation for bulk export) and agent-level red-team scenarios that measure actions taken.</details>

## Applied exam analysis

**Existing course bank Q21 · D9.1.** A wealth platform built NeMo Guardrails dialog rails (Colang 1.0) with a `define user ask for stock tips` canonical form and a flow that makes the bot refuse. Red-teamers get personalized buy/sell recommendations by wrapping the request in role-play and hypotheticals that are not matched to that intent. The platform must keep its dialog design and add a layer that does not depend on intent matching. What is the BEST addition?

- **A.** Add more example utterances to `define user ask for stock tips` until the red-team paraphrases are matched
- **B.** Add an output rail that checks every bot response against the no-personalized-advice policy and blocks violations
- **C.** Enable `rails.dialog.single_call` so that intent detection and response generation happen together in one LLM call
- **D.** Switch `rails.dialog.user_messages.embeddings_only` to true so that intent matching uses embeddings only

**Answer: B.** Dialog rails depend on mapping the user's message to a canonical form, so paraphrases that are not matched slip past. An output rail (such as a self-check output rail or a policy classifier) looks at what the bot actually said, whatever intent was detected. This gives a check that does not depend on intent matching.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** More examples help, but this is an endless game against new paraphrases. It is still intent matching.
- **C:** Single-call mode reduces latency. It does not add a check that is independent of intents.
- **D:** Embeddings-only matching changes how intents are matched, but the defense still depends on matching.

## References

- NeMo Guardrails documentation: https://docs.nvidia.com/nemo/guardrails/
- NeMo Guardrails source (config schema in `nemoguardrails/rails/llm/config.py`, library flows in `nemoguardrails/library/`): https://github.com/NVIDIA-NeMo/Guardrails
- Content safety example config: https://github.com/NVIDIA-NeMo/Guardrails/tree/develop/examples/configs/content_safety
- NemoGuard JailbreakDetect with Guardrails: https://docs.nvidia.com/nemo/guardrails/latest/getting-started/tutorials/nemoguard-jailbreakdetect-deployment.html
- Tool-calling rails: https://docs.nvidia.com/nemo/guardrails/v0.23.0/configure-guardrails/guardrail-catalog/tool-calling
- Llama 3.1 NemoGuard 8B Content Safety model card: https://huggingface.co/nvidia/llama-3.1-nemoguard-8b-content-safety
- Llama 3.1 NemoGuard 8B Topic Control model card: https://huggingface.co/nvidia/llama-3.1-nemoguard-8b-topic-control
- NemoGuard JailbreakDetect model card: https://build.nvidia.com/nvidia/nemoguard-jailbreak-detect/modelcard
- Rebedea et al., "NeMo Guardrails: A Toolkit for Controllable and Safe LLM Applications with Programmable Rails" (2023): https://arxiv.org/abs/2310.10501
- garak LLM vulnerability scanner: https://github.com/NVIDIA/garak
- Parrish et al., "BBQ: A Hand-Built Bias Benchmark for Question Answering" (2021): https://arxiv.org/abs/2110.08193
