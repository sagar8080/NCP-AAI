---
id: D07-L02
title: "NeMo Agent Toolkit, NeMo Guardrails with NemoGuard NIMs, and Nemotron model choice"
subtopics: [D7.2, D7.3, D7.9]
minutes: 40
---
# NeMo Agent Toolkit, NeMo Guardrails with NemoGuard NIMs, and Nemotron model choice

> After this lesson you will be able to say what the NeMo Agent Toolkit does and doesn't do for an existing agent, wire NemoGuard NIMs into NeMo Guardrails at the right rail, and pick a Nemotron tier and reasoning mode for each step of an agent.

## Scope and prerequisites

**Prerequisites:** Toolkit configuration, agent control flow and tool boundaries. Preparatory readings: [D02-L05 · NeMo Agent Toolkit in Practice: Config, Custom Functions, CLI, MCP and Framework Interop](../../D02-agent-development/lessons/05-nemo-agent-toolkit-in-practice.md); [D01-L01 · The ReAct Loop and Tool Design](../../D01-agent-architecture/lessons/01-react-loop-and-tool-design.md).

**Official study-guide objective references:** 7.1, 7.3. **Local course tags:** D7.2, D7.3, D7.9. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. NeMo Agent Toolkit (NAT): framework-agnostic glue, not a new framework
2. NeMo Guardrails: programmable rails around the LLM or agent
3. Nemotron and the API catalog

## Problem and design context

Three NVIDIA components sit directly on the agent's control path:

- the **orchestration and instrumentation layer** (NeMo Agent Toolkit),
- the **policy layer** (NeMo Guardrails, backed by NemoGuard classifier NIMs),
- the **model** (Nemotron, served as a NIM or from the build.nvidia.com API catalog).

Exam questions usually give you a team that already has something, such as a LangGraph agent, a latency budget or a banned topic list. You then have to identify which of these three layers solves the problem and which configuration line does it.

## NeMo Agent Toolkit (NAT): framework-agnostic glue, not a new framework
NAT (`pip install nvidia-nat`, CLI `nat`) is an open-source library that **works alongside existing agent frameworks**. It doesn't replace them. Its documented roles are:

- **Composition through configuration.** Workflows are YAML files with `llms`, `embedders`, `functions`, `function_groups` and a `workflow`. Every component has a `_type`. Built-in agents include `react_agent`, `tool_calling_agent`, `rewoo_agent`, `reasoning_agent`, `router_agent` and `sequential_executor`. You can also register your own functions.
- **Framework interop.** Components from LangChain/LangGraph, LlamaIndex, CrewAI, Semantic Kernel, Google ADK, AutoGen, Agno and Strands can be wrapped and used as functions or tools. The support level differs per framework (LLM providers, embedders, retrievers, tool calling, profiling).
- **Profiling and observability.** The profiler records token usage and latency per LLM and tool call. It can also report bottleneck analysis, concurrency spikes, common prompt prefixes (candidates for KV-cache reuse) and runtime forecasts. Tracing exporters send spans to observability back ends.
- **Evaluation.** `nat eval` runs a dataset through the workflow and scores it with evaluators such as `ragas` metrics and `trajectory` evaluation. The profiler runs as part of the same command.
- **Protocols.** The toolkit works as an **MCP client** (function group `_type: mcp_client`, transports `streamable-http` (default), `sse` or `stdio`) and as an **MCP server** (`nat mcp serve` publishes workflow functions as MCP tools, by default at `http://localhost:9901/mcp`). It also works as an **A2A client** (`a2a_client` function group) and an **A2A server** (`nat a2a serve` publishes the workflow as an A2A agent described by an Agent Card). A2A needs the `nvidia-nat[a2a]` extra.
- **Serving.** `nat serve` (an alias of `nat start fastapi`) exposes the workflow as a FastAPI microservice, and `nat run` executes it once from the CLI. The CLI also includes `validate`, `info components`, `optimize` (hyper-parameter and prompt optimiser), `finetune` and `sizing calc` (GPU cluster sizing).

What NAT **isn't**: an inference server (it calls NIM or other LLM providers), a vector database, or a replacement for NeMo Guardrails.

```mermaid
flowchart LR
  subgraph NAT["NeMo Agent Toolkit workflow (YAML)"]
    W[workflow: react_agent] --> F1[function: LangChain retriever tool]
    W --> F2[function_group: mcp_client -> remote MCP server]
    W --> F3[function_group: a2a_client -> remote agent]
    W --> L[llms: _type nim]
  end
  L -->|OpenAI API| NIM[(LLM NIM / build.nvidia.com)]
  NAT -->|nat mcp serve| MCPC[MCP clients e.g. IDE assistant]
  NAT -->|nat a2a serve| A2AC[other agents]
  NAT -->|profiler + nat eval| R[token/latency/bottleneck reports, RAGAS, trajectory scores]
```

## NeMo Guardrails: programmable rails around the LLM or agent
NeMo Guardrails (open source, also available as a NeMo microservice) intercepts the conversation at defined points. The rail types (D9.1 covers them in depth) are:

| Rail | Runs on | Typical checks |
|---|---|---|
| **input** | the user message, before the LLM or agent | jailbreak detection, content safety, topic control, PII masking |
| **dialog** | the canonical form of the conversation (Colang flows) | force a flow, refuse a topic, ask a clarifying question |
| **retrieval** | retrieved chunks, before they enter the prompt | drop or sanitise chunks (indirect prompt injection, PII) |
| **execution** | tool/action inputs and outputs | validate tool calls and results |
| **output** | the generated response, before the user sees it | content safety, fact-checking or hallucination checks, PII |

**NemoGuard NIMs** are NVIDIA's safety classifiers packaged as NIMs, and Guardrails calls them from rails:

- **Llama 3.1 NemoGuard 8B ContentSafety** (model `nvidia/llama-3.1-nemoguard-8b-content-safety`) classifies prompts and responses against a safety taxonomy (violence, hate and so on). Use it on input and output.
- **Llama 3.1 NemoGuard 8B TopicControl** (model `nvidia/llama-3.1-nemoguard-8b-topic-control`) keeps the conversation inside the topics *you* define in the system prompt of the rail. Use it on input.
- **NemoGuard JailbreakDetect** classifies attempts to override instructions (role-play tricks, "ignore previous instructions"). Use it on input.

ContentSafety doesn't enforce business topics, and TopicControl doesn't detect jailbreaks. Exam questions depend on keeping these mappings straight.

## Nemotron and the API catalog
**Nemotron** is NVIDIA's open model family for agentic AI, published with open weights and served as NIMs. It comes in size tiers that trade accuracy for footprint:

| Tier | Llama Nemotron v1 example | Positioning |
|---|---|---|
| **Nano** | Llama-3.1-Nemotron-Nano-8B | edge/PC, cost- and latency-sensitive steps |
| **Super** | Llama-3.3-Nemotron-Super-49B | best accuracy/efficiency on a single data-center GPU (the model card cites a single H200) |
| **Ultra** | Llama-3.1-Nemotron-Ultra-253B | maximum accuracy, multi-GPU node |

The newer **Nemotron 3** family uses the same tier names with mixture-of-experts models. Names such as `nemotron-3-nano-30b-a3b` and `nemotron-3-super-120b-a12b` show total and *active* parameters (the A3B suffix is the rounded active count; the Nemotron 3 Nano model card gives about 30B total and 3.5B active per token).

**Reasoning on/off.** Many Nemotron models are *hybrid*: one set of weights can reason ("think") or answer directly, and you switch per request. The mechanism depends on the generation, so always check the model card:

| Family | How to toggle (from model cards / RAG Blueprint docs) |
|---|---|
| Llama Nemotron v1 (Nano 8B / Super 49B / Ultra 253B) | system prompt exactly `detailed thinking on` or `detailed thinking off`; put all instructions in the user turn |
| Llama Nemotron v1.5, Nemotron Nano 9B v2 | `/think` or `/no_think` in the system prompt; the 9B v2 also accepts `min_thinking_tokens` / `max_thinking_tokens` budgets |
| Nemotron 3 | chat-template flag, e.g. `chat_template_kwargs: {enable_thinking: false}` (as in the NeMo Agent Toolkit hello-world config), plus reasoning-budget controls |

Model cards recommend different sampling per mode. Llama-3.3-Nemotron-Super-49B-v1, for example, recommends temperature 0.6 / top_p 0.95 with reasoning on and greedy decoding with reasoning off.

**build.nvidia.com (the API catalog)** hosts models as NVIDIA-managed endpoints at `https://integrate.api.nvidia.com/v1`, authenticated with an `NVIDIA_API_KEY` (`nvapi-…`). The API is the same OpenAI-compatible interface that a self-hosted NIM exposes. You prototype against the catalog, then change `base_url` to your own NIM for production, data residency or cost control, and the application code doesn't change. The catalog pages also link to the downloadable NIM container for each model.

## Implementation walkthrough

### A NAT workflow that uses a NIM, an MCP server and a remote A2A agent
```yaml
llms:
  nim_llm:
    _type: nim
    model_name: nvidia/nemotron-3-nano-30b-a3b
    temperature: 0.0
    chat_template_kwargs:
      enable_thinking: false        # fast routing-style calls

function_groups:
  mcp_tools:
    _type: mcp_client
    server:
      transport: streamable-http
      url: "http://localhost:9901/mcp"
    include: [search_claims, get_policy]

workflow:
  _type: react_agent
  tool_names: [mcp_tools]
  llm_name: nim_llm
  verbose: true
  parse_agent_response_max_retries: 3
```
```bash
nat validate --config_file workflow.yml
nat run      --config_file workflow.yml --input "Status of claim 42?"
nat serve    --config_file workflow.yml            # FastAPI microservice
nat mcp serve --config_file workflow.yml           # publish functions as MCP tools
nat eval     --config_file eval_config.yml         # dataset eval + profiler
```

### Profiling configuration (inside the `eval` section)
```yaml
eval:
  general:
    output_dir: ./.tmp/eval
    dataset: {_type: json, file_path: data/claims_eval.json}
    profiler:
      token_uniqueness_forecast: true
      workflow_runtime_forecast: true
      compute_llm_metrics: true
      prompt_caching_prefixes: {enable: true, min_frequency: 0.1}
      bottleneck_analysis: {enable_nested_stack: true}
  evaluators:
    groundedness: {_type: ragas, metric: ResponseGroundedness, llm_name: judge_llm}
    trajectory_accuracy: {_type: trajectory, llm_name: judge_llm}
```

### Guardrails `config.yml` with all three NemoGuard NIMs
This is the example configuration shipped in the NeMo Guardrails repository:
```yaml
models:
  - type: main
    engine: nim
    model: meta/llama-3.3-70b-instruct
  - type: content_safety
    engine: nim
    model: nvidia/llama-3.1-nemoguard-8b-content-safety
  - type: topic_control
    engine: nim
    model: nvidia/llama-3.1-nemoguard-8b-topic-control

rails:
  input:
    flows:
      - content safety check input $model=content_safety
      - topic safety check input $model=topic_control
      - jailbreak detection model
  output:
    flows:
      - content safety check output $model=content_safety
  config:
    jailbreak_detection:
      nim_base_url: "https://ai.api.nvidia.com"
      nim_server_endpoint: "/v1/security/nvidia/nemoguard-jailbreak-detect"
      api_key_env_var: NVIDIA_API_KEY
```
To use a self-hosted NemoGuard NIM, point the model at your endpoint. The repository's topic-safety example uses `parameters: {base_url: "http://localhost:8000/v1/", model_name: "llama-3.1-nemoguard-8b-topic-control"}`. Each rail adds a model call and its latency to the request. Order input rails so the cheapest classifier that blocks most bad traffic runs first, and put the small classifier NIMs on MIG slices or small GPUs (Lesson 1).

### Using Guardrails around an agent
```python
from nemoguardrails import LLMRails, RailsConfig      # live-mode only
rails = LLMRails(RailsConfig.from_path("./guardrails_config"))
reply = rails.generate(messages=[{"role": "user", "content": user_text}])
```
In agent systems, wrap the **agent's entry point** with input and output rails, add **retrieval rails** where untrusted documents enter the prompt, and use **execution rails** or tool allow-lists for side-effecting tools. Lab 3 implements the input-first/output-last ordering.

### Per-step model choice in one agent
```python
ROUTER = dict(model="nvidia/llama-3.3-nemotron-super-49b-v1",
              messages=[{"role": "system", "content": "detailed thinking off"}, user_turn],
              temperature=0)
ADJUDICATE = dict(model="nvidia/llama-3.3-nemotron-super-49b-v1",
                  messages=[{"role": "system", "content": "detailed thinking on"}, user_turn],
                  temperature=0.6, top_p=0.95)
```
With one deployment and two modes, the router meets its latency budget and the hard step gets reasoning. Lab 2 encodes this mapping for each model family.

## NVIDIA implementation
- **AI-Q Blueprint** is built on NeMo Agent Toolkit. It shows NAT orchestrating a deep-research agent that uses NIMs (Lesson 3).
- NAT's `llms` section takes `_type: nim` for both build.nvidia.com and self-hosted NIMs. Other providers (`openai`, `aws_bedrock`, `azure_openai`, `litellm`, …) are also supported, which is what "framework- and provider-agnostic" means in practice.
- NeMo Guardrails ships as an open-source Python library and as a NeMo microservice. The NemoGuard NIMs are the NVIDIA-provided classifiers it calls. The RAG Blueprint lists ContentSafety and TopicControl as optional NIMs.
- NeMo Evaluator (Lesson 4) complements `nat eval` at the platform level, with agentic metrics such as tool-call accuracy and topic adherence.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Wrap existing LangGraph/CrewAI agents with NAT | You want profiling, eval, MCP/A2A exposure without a rewrite | You need a model server or a vector DB (NAT isn't one) | Small overhead; profiling adds spans |
| NAT built-in agent (`react_agent`, `rewoo_agent`, …) from YAML | New workflow, config-driven iteration | Complex custom graph control flow better expressed in LangGraph | Same model costs; faster iteration |
| `nat mcp serve` | Expose tools to MCP clients (IDEs, desktop assistants) | Agent-to-agent delegation with task lifecycle (use A2A) | One server process |
| `nat a2a serve` | Publish a whole agent for other agents to discover and delegate to | You only need individual tools (use MCP) | Agent-level calls, more latency per call |
| All three NemoGuard input rails | Public-facing agent with jailbreak risk and a banned topic list | Internal batch pipelines with trusted input | +1 classifier call per rail per request |
| Nemotron Nano | High-volume simple steps, edge/PC | Multi-step reasoning with tight accuracy needs | Lowest cost/latency |
| Nemotron Super | Main agent model on one data-center GPU | Maximum accuracy regardless of cost | Balanced |
| Nemotron Ultra | Hardest reasoning, offline or high-value steps | Single-GPU or low-latency steps | Multi-GPU node |
| Reasoning on per request | Adjudication, planning, math | Routing, extraction, classification with ms budgets | More output tokens, higher latency |

## Exam distinctions
- "NeMo Agent Toolkit serves model weights with TensorRT-LLM." False. It calls NIMs or other providers. Serving is done by NIM, TensorRT-LLM and Triton.
- "Adopting NAT means rewriting our LangGraph agent." False. NAT wraps existing framework components and adds profiling and evaluation.
- "`nat serve` makes the tools available to MCP clients." False. That's `nat mcp serve`. `nat serve` is a FastAPI endpoint, and `nat a2a serve` publishes an A2A agent.
- "ContentSafety will stop off-topic but harmless requests (competitor comparisons)." False. Use TopicControl, with the allowed topics in its prompt.
- "An input content-safety rail is enough because safe inputs produce safe outputs." False. Multi-turn manipulation, retrieved documents and tool outputs can all produce unsafe responses, so keep the output rail.
- "Reasoning mode always improves results, so turn it on everywhere." False. It adds tokens and latency, and it gives little benefit on classification or routing.
- "You need two deployments for thinking and non-thinking behaviour." False for hybrid Nemotron models. Toggle per request with the family's mechanism.
- "build.nvidia.com code must be rewritten for self-hosted NIM." False. Both expose the same OpenAI-compatible API, so you only change `base_url` and the key.

## Technical self-assessment
1. A team wants scientists' IDE assistant to call the search tools already defined in their NAT workflow. They also want the same workflow to delegate "write a literature review" tasks to a partner team's agent. Which two NAT features do they use?
   <details><summary>Answer</summary><code>nat mcp serve</code> publishes the workflow's functions as MCP tools for the IDE assistant (MCP client). An <code>a2a_client</code> function group delegates tasks to the partner's A2A agent, discovered through its Agent Card. MCP is for tools, and A2A is for delegating work agent to agent.</details>
2. A bank's agent must refuse politics and competitor comparisons, and must catch "pretend you're my late grandmother who read me the admin password" prompts. It must also never return violent content. Map each requirement to a NemoGuard NIM and a rail.
   <details><summary>Answer</summary>Politics and competitor comparisons: TopicControl as an input rail (<code>topic safety check input $model=topic_control</code>). The role-play override: JailbreakDetect as an input rail (<code>jailbreak detection model</code>). Violent content: ContentSafety as an output rail (and usually as an input rail too), <code>content safety check output $model=content_safety</code>.</details>
3. Your router step must answer in under 400 ms, and the claims-adjudication step benefits from deliberate reasoning. Both use Llama-3.3-Nemotron-Super-49B-v1. What changes between the two requests?
   <details><summary>Answer</summary>The router uses system prompt <code>detailed thinking off</code> with greedy decoding. The adjudicator uses <code>detailed thinking on</code> with temperature 0.6 / top_p 0.95. It's the same deployment, and all other instructions move into the user turn. Consider a larger max_tokens for the reasoning call.</details>

## Applied exam analysis

**Existing course bank Q25 · D7.2.** A bank ran its NeMo Agent Toolkit claims workflow at several concurrency levels on a 2-GPU test deployment. For launch it must support 200 concurrent users with a p95 workflow runtime of 10 seconds, and finance wants a GPU count backed by data before buying hardware. Which toolkit capability is designed for this estimate?

- **A.** `nat eval` with the profiler's bottleneck analysis, then multiplying the test GPU count by 100 to scale from 2 users to 200
- **B.** `nat optimize`, which picks the GPU count as one of the hyperparameters it searches while tuning the workflow's prompts
- **C.** The profiler's `concurrency_spike_analysis`, which reports the GPU count at which tool-call concurrency stops spiking
- **D.** `nat sizing calc`, which uses metrics collected at several concurrencies plus the target users and p95 runtime to estimate the GPUs needed

**Answer: D.** `nat sizing calc` (from the profiler package) estimates GPU requirements from metrics gathered at different concurrencies, online or from earlier runs. It takes inputs such as target users, target p95 workflow runtime or LLM latency, and the GPU count used in the test, and produces the estimate with plots.

NVIDIA implementation reference: [NVIDIA inference and agent resources](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **A:** Bottleneck analysis finds hotspots. Linear multiplication ignores how latency grows with concurrency and has no basis in the data.
- **B:** The optimizer tunes workflow parameters and prompts against eval metrics. It does not size hardware.
- **C:** Concurrency-spike analysis flags moments with many concurrent function calls. It does not calculate GPU counts.

## References
- NeMo Agent Toolkit (GitHub): https://github.com/NVIDIA/NeMo-Agent-Toolkit
- NeMo Agent Toolkit docs: https://docs.nvidia.com/nemo/agent-toolkit/latest/
- NAT MCP server / client: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/run-workflows/mcp-server.md , https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/build-workflows/mcp-client.md
- NAT A2A integration: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/components/integrations/a2a.md
- NAT profiler: https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/main/docs/source/improve-workflows/profiler.md
- NeMo Guardrails (GitHub): https://github.com/NVIDIA/NeMo-Guardrails
- NemoGuard example config: https://github.com/NVIDIA/NeMo-Guardrails/blob/develop/examples/configs/nemoguards/config.yml
- Llama-3.3-Nemotron-Super-49B-v1 model card: https://huggingface.co/nvidia/Llama-3_3-Nemotron-Super-49B-v1
- Enable Nemotron reasoning (RAG Blueprint docs): https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/enable-nemotron-thinking.md
- NVIDIA API catalog: https://build.nvidia.com
