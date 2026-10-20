---
id: cards-D02
domain: D2
title: "D2 Flashcards"
---

### C1
- subtopic: D2.1
- tags: concept

**Q:** In OpenAI-compatible function calling, who executes the tool, and how does the result get back to the model?

**A:** The application executes it. The model only emits a tool call (name plus JSON arguments). The app runs the function and appends a tool-role message that carries the matching `tool_call_id`. Then it calls the model again.

### C2
- subtopic: D2.1
- tags: definition

**Q:** What do the `tool_choice` values `"auto"`, `"none"`, `"required"` and a named function each do?

**A:** `auto`: the model decides whether to call a tool. `none`: it must answer in text, even with tools defined. `required`: it must call some tool. Named function: it must call that specific tool. Use `none` for a final-answer-only turn.

### C3
- subtopic: D2.1
- tags: trap

**Q:** Trap: "`function.arguments` in a tool call is a JSON object you can index directly."

**A:** False. It is a JSON-encoded string. Parse it with `json.loads`, handle parse failures, then validate it against the schema. Malformed or schema-violating arguments should go back to the model as a structured error, not crash the loop.

### C4
- subtopic: D2.1
- tags: trade-off

**Q:** When is an `enum` the wrong tool for constraining a parameter?

**A:** When the value set is large or changes often, such as 38k SKUs. Enum values are sent in the prompt every call. Use a pattern-constrained string plus a lookup tool and an existence check at execution time instead.

### C5
- subtopic: D2.1
- tags: concept

**Q:** Why rename `amount` to `amount_cents` (integer) rather than just documenting units in the system prompt?

**A:** The model reads the parameter name, type and description at the moment it fills the argument. Putting the unit in the name, making it an integer, and adding bounds and an example removes the ambiguity where it arises. Validation still backs it up.

### C6
- subtopic: D2.2
- tags: nvidia

**Q:** Which NIM structured-generation parameters exist, and how are they sent through the OpenAI Python client?

**A:** `guided_json`, `guided_regex`, `guided_choice` and `guided_grammar` (EBNF). Send them inside the `nvext` object, passed via `extra_body`, for example `extra_body={"nvext": {"guided_json": schema}}`.

### C7
- subtopic: D2.2
- tags: nvidia, trap

**Q:** Trap: "`response_format={"type": "json_object"}` on NIM enforces my schema."

**A:** False. `json_object` allows any valid JSON, including an empty object. NVIDIA recommends `guided_json` for schema conformance.

### C8
- subtopic: D2.2
- tags: concept

**Q:** Why can't `guided_regex` guarantee balanced, arbitrarily nested parentheses, and what can?

**A:** Arbitrary nesting is context-free, not regular. A regex either caps the depth or accepts unbalanced strings. Use `guided_grammar` with an EBNF grammar.

### C9
- subtopic: D2.2
- tags: trap

**Q:** Guided JSON output fails to parse only on long inputs, with `finish_reason: "length"`. Is the decoder broken?

**A:** No. Generation hit `max_tokens` before the structure could close. Constraining tokens can't stop a length cut-off. Raise the limit or chunk the work, and treat `length` as an error before parsing.

### C10
- subtopic: D2.2
- tags: trade-off

**Q:** What does guided decoding NOT enforce, and where do those checks go?

**A:** It doesn't enforce semantics: correct values, or relationships between fields such as `check_out > check_in`. Standard JSON Schema can't express most cross-field rules. Validate after parsing (for example with Pydantic validators) and compute derived fields in code.

### C11
- subtopic: D2.2
- tags: nvidia, number

**Q:** Which guided-decoding backends does NIM for LLMs document, and which is the default?

**A:** xgrammar (default, recommended), outlines and lm-format-enforcer. The default can be set with `NIM_GUIDED_DECODING_BACKEND`. Falling back from xgrammar to outlines can slow the first inference.

### C12
- subtopic: D2.3
- tags: number

**Q:** Three independent calls take 1.2 s, 0.9 s and 0.4 s. What is the tool-phase latency sequentially versus in parallel?

**A:** Sequential: the sum, 2.5 s. Parallel: the maximum, about 1.2 s. A fan-out is only as fast as its slowest branch.

### C13
- subtopic: D2.3
- tags: concept

**Q:** Why must parallel results be matched by `tool_call_id` rather than by tool name or order?

**A:** The same tool can be called several times with different arguments, and results finish out of order. Each tool message must reference its own call ID, and all of them must be appended before the next model call.

### C14
- subtopic: D2.3
- tags: trap

**Q:** Trap: "If the model emits calls in one turn, they're independent and safe to run concurrently."

**A:** False. Classify by side effect. Run independent reads concurrently, with limits. Serialize mutations on the same resource, such as resize then restart one VM, and don't overlap them with reads of that resource.

### C15
- subtopic: D2.3
- tags: nvidia

**Q:** In a NeMo Agent Toolkit `parallel_executor`, what does `return_error_on_exception` change?

**A:** Default `false`: the first branch exception is raised and the step fails. When `true`, branch exceptions are captured and appended as error text blocks, so fan-in gets partial results plus failure markers.

### C16
- subtopic: D2.3
- tags: trade-off

**Q:** When should a 40-way model-driven fan-out become one batch tool?

**A:** When the model doesn't need to reason about each result individually. Fan out and aggregate in code (min, median, flags) and return one compact table. That saves tokens and latency and avoids the model doing arithmetic across blobs.

### C17
- subtopic: D2.4
- tags: number

**Q:** Backoff base 1 s, multiplier 2, 4 retries, full jitter. What is the maximum total wait, and what does jitter do?

**A:** 1 + 2 + 4 + 8 = 15 s maximum. Full jitter draws each delay uniformly in [0, computed delay]. That desynchronizes clients to avoid thundering herds but never raises the maximum.

### C18
- subtopic: D2.4
- tags: definition

**Q:** What happens in each circuit-breaker state?

**A:** Closed: calls pass and failures are counted. Open: calls fail fast with a structured "unavailable" result. Half-open (after the cool-down): a few probe calls are allowed; success closes the breaker and failure re-opens it.

### C19
- subtopic: D2.4
- tags: trap

**Q:** Trap: "More retry layers make the system more resilient."

**A:** Nested retries multiply. 5 client attempts × 3 gateway attempts gives 15 upstream hits per call, which keeps an overloaded service down. Pick one retry owner with jitter and a retry budget, and let the other layers fail fast.

### C20
- subtopic: D2.4
- tags: concept

**Q:** An all-or-nothing multi-API booking fails at step 3 with a permanent error. What pattern applies?

**A:** A saga. Each completed step has an idempotent compensating action (cancel or void), and the compensations run in reverse order. External APIs can't join one ACID transaction, and retrying a permanent 409 is pointless.

### C21
- subtopic: D2.4
- tags: nvidia, number

**Q:** What automatic retry behavior does the NeMo Agent Toolkit `nim` LLM config have by default?

**A:** Auto-retry is on, with `num_retries` 5 (total attempts, including the first). It retries on status codes 429, 500, 502, 503 and 504. Account for this before adding your own retry layer.

### C22
- subtopic: D2.5
- tags: concept

**Q:** Why are tool names and descriptions "prompts"?

**A:** The model chooses tools and fills arguments from the name, the description and the parameter descriptions it sees each turn. State what the tool returns, when to use it, when not to, and argument formats and units. Vague text causes misrouting.

### C23
- subtopic: D2.5
- tags: trap

**Q:** Trap: "Shouting (`IMPORTANT!!! NEVER…`) in the system prompt fixes wrong tool choice."

**A:** Emphasis carries no information about which tool fits. Scoped descriptions ("not for profile edits"), precise names and targeted examples fix misrouting. Shouting can make the model overcautious elsewhere.

### C24
- subtopic: D2.5
- tags: concept

**Q:** An agent gives up after a clear tool validation error. What few-shot content helps most?

**A:** A trajectory where a tool returns an error, the assistant corrects the arguments and retries once. That shows the recovery pattern the model is missing. Hiding errors or raising temperature does not.

### C25
- subtopic: D2.5
- tags: trade-off

**Q:** The system prompt says "dates as DD/MM/YYYY" and a tool expects ISO. Where should each rule live?

**A:** The argument format belongs in the parameter schema and description (`YYYY-MM-DD`, `format: date`, with an example). The prose rule should say it applies only to user-facing text. Validate in the tool too.

### C26
- subtopic: D2.5
- tags: nvidia, trap

**Q:** Replacing a NeMo Agent Toolkit `react_agent`'s `system_prompt` with a persona made it stop calling tools. Why?

**A:** A custom ReAct prompt must contain `{tools}` and `{tool_names}` and instruct the ReAct output format. To add a persona or rules on top of the base prompt, use `additional_instructions` instead.

### C27
- subtopic: D2.6
- tags: nvidia

**Q:** What are the main top-level sections of a NeMo Agent Toolkit workflow YAML?

**A:** `llms`, `embedders`, `functions`, `function_groups` and `workflow`, plus optional `general`, `memory`, `retrievers` and `eval`. Each component entry selects its implementation with `_type`. The workflow references components by name, for example `llm_name` and `tool_names`.

### C28
- subtopic: D2.6
- tags: nvidia

**Q:** What do `nat run`, `nat serve`, `nat eval` and `nat validate` each do?

**A:** `run`: execute a workflow once from the CLI (alias of `nat start console`). `serve`: expose it as a FastAPI service (alias of `nat start fastapi`). `eval`: run it over a dataset and score it. `validate`: check a config file without running it.

### C29
- subtopic: D2.6
- tags: nvidia

**Q:** How do you find installed `_type` names and their parameters and defaults?

**A:** `nat info components`, filtered with `-t` (component type) and `-q` (query). It lists the package, the component name to use in `_type`, and a description of its config parameters.

### C30
- subtopic: D2.6
- tags: nvidia, definition

**Q:** What problem do function groups solve, and how are their functions named?

**A:** Related functions share one config and runtime resources, such as one client or pool. Functions are exposed as `<group>__<function>` (double underscore). `include` or `exclude` (mutually exclusive) control which functions are individually addressable or available to agents.

### C31
- subtopic: D2.6
- tags: nvidia

**Q:** How do you create committed config variants without copying a 180-line YAML?

**A:** Configuration inheritance: the variant sets `base: base-config.yml` and overrides only the fields that differ. Chained inheritance is supported. For one-off experiments, use `--override llms.nim_llm.temperature 0.7` on the CLI instead.

### C32
- subtopic: D2.6
- tags: nvidia, trap

**Q:** Trap: "`system_prompt: file://prompts/agent.yaml` works and Jinja in it gets rendered."

**A:** Neither. `file://` allows only `.txt`, `.md`, `.j2`, `.jinja2`, `.jinja`, `.prompt`, `.tpl` and `.template`. Paths resolve from the config file's directory, and content is inserted as plain text without Jinja rendering.

### C33
- subtopic: D2.6
- tags: nvidia, number

**Q:** In NeMo Agent Toolkit, what is the default `max_tokens` of the `nim` LLM config, and what symptom does it cause?

**A:** 300. Long answers stop mid-sentence, and truncated ReAct outputs cause parsing errors. Set `max_tokens` explicitly for report-style or reasoning-heavy workflows.

### C34
- subtopic: D2.6
- tags: nvidia, trade-off

**Q:** `react_agent` or `tool_calling_agent`: which needs native tool calling?

**A:** `tool_calling_agent` needs an LLM with native tool-calling support and selects tools from the schemas. `react_agent` uses a text Thought/Action protocol that the toolkit parses, so it works with models that lack native tool calling. It costs more tokens and is exposed to parsing errors.

### C35
- subtopic: D2.7
- tags: nvidia

**Q:** How do you run an existing LangGraph agent in NeMo Agent Toolkit with minimal code changes?

**A:** Set `workflow._type: langgraph_wrapper` with `graph: path/to/agent.py:variable`. Optionally add `dependencies` (paths added to the Python path) and `env`. You then get `nat run`, eval and observability around it.

### C36
- subtopic: D2.7
- tags: trap

**Q:** Trap: "With `langgraph_wrapper`, changing the YAML `llms` section switches the graph's model."

**A:** Only if the graph gets its LLM from the toolkit builder, for example `get_llm(name, wrapper_type=LLMFrameworkEnum.LANGCHAIN)`. A model hard-coded in the graph ignores the YAML.

### C37
- subtopic: D2.7
- tags: nvidia, concept

**Q:** How can one tool registered in NeMo Agent Toolkit serve LangChain, LlamaIndex and CrewAI agents?

**A:** Functions are framework-agnostic. The builder wraps them for the requesting framework, for example `get_tools(names, wrapper_type=LLMFrameworkEnum.X)`. LLMs work the same way with `get_llm`. Define once, wrap per consumer.

### C38
- subtopic: D2.7
- tags: nvidia

**Q:** What does `framework_wrappers=[LLMFrameworkEnum.LANGCHAIN]` on `@register_function` do?

**A:** It declares that the function uses LangChain, so the toolkit applies the right profiling instrumentation at build time. The toolkit can infer it, but setting it explicitly is recommended.

### C39
- subtopic: D2.7
- tags: trade-off

**Q:** Native per-framework wrappers or an MCP server: when is each the better way to share tools across frameworks?

**A:** Use in-process toolkit wrappers when all consumers run inside your workflows (low latency, one config). Use an MCP server when consumers are separate processes or products you can't modify, such as IDE assistants or other teams' stacks.

### C40
- subtopic: D2.8
- tags: nvidia

**Q:** The NeMo Agent Toolkit `code_execution` function: what backend does it use, what are its defaults, and what does it return?

**A:** It posts code to a remote sandbox server (Piston by default). The defaults are a 10 s timeout and a 1,000-character output limit. The result holds the process status, stdout and stderr (plus a session id); the agent sees only what the code printed. Files and in-memory objects are not returned.

### C41
- subtopic: D2.8
- tags: trap

**Q:** Trap: "`exec()` with restricted `__builtins__` is a safe sandbox."

**A:** False. Python-level restrictions are bypassable through introspection, and the code shares the process's memory, environment variables, credentials and network. Use OS-level isolation: a container or microVM, no secrets, egress blocked by default, and CPU, memory and time limits.

### C42
- subtopic: D2.8
- tags: concept

**Q:** What is the "confused deputy" risk with a shared service-account tool, and the fix?

**A:** The tool holds more privilege than the user, so an injected or mistaken request leaks other users' data. Call downstream systems with the user's delegated, short-lived, scoped token (on-behalf-of), so the source system enforces authorization.

### C43
- subtopic: D2.8
- tags: concept

**Q:** Where should tool credentials never appear, and how should they be supplied?

**A:** Never in the prompt, conversation context, tool arguments or logs. The tool runtime injects short-lived, per-tool, least-privilege credentials from a secret manager at call time. Mutating tools get separate, tighter identities.

### C44
- subtopic: D2.8
- tags: trade-off

**Q:** What are the trade-offs between a per-session ephemeral sandbox and a warm shared sandbox pool?

**A:** Per-session ephemeral sandboxes give tenant isolation and no leftover files or state, at the cost of startup latency. A warm shared pool is faster but risks cross-tenant leakage. Use ephemeral sandboxes for confidential or multi-tenant data, and reset state if you pool.

### C45
- subtopic: D2.9
- tags: number

**Q:** 32,768-token window, 2,500-token system prompt, 3,500 tokens of tool schemas, 4,096 reserved for output. What is the history budget?

**A:** 32,768 − 2,500 − 3,500 − 4,096 = 22,672 tokens. Trigger compaction before this, with a safety margin.

### C46
- subtopic: D2.9
- tags: concept

**Q:** What is observation masking?

**A:** Replacing old, already-used tool outputs with short placeholders ("output elided; re-run `read_file(x)`"). The call records, the reasoning and the call/result pairing stay intact. It is cheap, needs no extra LLM call, and works well when outputs can be re-fetched.

### C47
- subtopic: D2.9
- tags: trade-off

**Q:** Summarizing every turn versus threshold-triggered compaction?

**A:** Summarizing every turn adds an LLM call to every turn and causes summary-of-summary drift. Threshold compaction (for example at about 75% of the budget) summarizes the oldest block once and keeps recent turns verbatim. Only long conversations pay for it.

### C48
- subtopic: D2.9
- tags: trap

**Q:** Trap: "Raising `max_tokens` helps with context overflow because the agent needs fewer steps."

**A:** `max_tokens` caps output. Larger outputs are appended to history and take window space away from input. It never removes existing context.

### C49
- subtopic: D2.9
- tags: nvidia

**Q:** What do `max_history` and `max_tool_calls` control in a NeMo Agent Toolkit `react_agent`?

**A:** `max_history` (default 15) is the maximum number of conversation messages kept. `max_tool_calls` (default 15) is the maximum number of tool calls before the agent must answer. One limits context; the other limits the loop. The `tool_calling_agent` equivalent of the loop limit is `max_iterations`.

### C50
- subtopic: D2.10
- tags: concept

**Q:** How do you parse tool calls from a streamed chat completion?

**A:** Arguments arrive as string fragments across chunks. Accumulate them per tool call `index` and parse only when the call is complete, for example when `finish_reason` is `tool_calls`.

### C51
- subtopic: D2.10
- tags: trap

**Q:** Trap: "A max-iterations cap bounds agent cost."

**A:** It bounds steps, not tokens per step or wall-clock time. Add a cumulative token or cost budget and an overall deadline. Both should stop gracefully with a partial result.

### C52
- subtopic: D2.10
- tags: concept

**Q:** How do you handle an agent repeating the identical tool call?

**A:** Detect repeats of (tool, normalized arguments). Answer the repeat with an explicit "already called; the result was X; change approach" message. After N no-progress steps, stop and escalate or answer with what is known. Raising limits only prolongs the loop.

### C53
- subtopic: D2.10
- tags: nvidia

**Q:** A `nat serve` workflow takes minutes and the gateway cuts requests at 60 s. Which toolkit feature helps?

**A:** The async endpoint `/v1/workflow/async` (legacy `/generate/async`). It returns a `job_id` and status. Resubmitting with an existing `job_id` returns that job's status, so no duplicate run starts. `sync_timeout` can wait briefly (maximum 300 s).

### C54
- subtopic: D2.12
- tags: concept

**Q:** How should a long-running `202 Accepted` + polling API be exposed as agent tools?

**A:** As a pair: `start_x` returns the job ID (and an ETA) right away, and `get_x_status(job_id)` returns the status or result. Make the start idempotent with a request key. Never block the agent loop for minutes inside a single tool call.

### C55
- subtopic: D2.11
- tags: concept

**Q:** Which hallucinated-tool-call errors can be caught before execution, and which need ground-truth checks?

**A:** Pre-execution: an unknown tool name, arguments that fail the schema (type, format, range, enum). Needs grounding: well-formed but wrong values, such as a real-looking ID never seen in session results. Check those against earlier tool results or the source system.

### C56
- subtopic: D2.11
- tags: nvidia, trap

**Q:** A NeMo Agent Toolkit ReAct agent's SQL tool receives queries with changed quotes. Why?

**A:** `normalize_tool_input_quotes` (default true) replaces single quotes with double quotes when the Action Input fails to parse as JSON. That corrupts SQL literals. Set it to `false` for quote-sensitive tools.

### C57
- subtopic: D2.11
- tags: concept

**Q:** How do you catch an agent claiming "I've emailed your invoice" when it never did?

**A:** Before sending, verify action claims in the draft reply against the run's executed tool-call log, including success status. Block or regenerate when a claimed action has no matching successful call.

### C58
- subtopic: D2.11
- tags: trade-off

**Q:** How do you verify numbers in a final answer against tool outputs?

**A:** Extract numeric claims, normalize units and formats, and match them against the tool results. Or require a tool-call-ID citation per figure and check the cited result. Schemas and temperature 0 don't detect wrong values.

### C59
- subtopic: D2.12
- tags: nvidia

**Q:** How do you publish only some workflow tools over MCP from NeMo Agent Toolkit, and where does the server listen by default?

**A:** `nat mcp serve --config_file … --tool_names a --tool_names b` (repeat the flag per tool). The defaults are localhost port 9901, at `/mcp` over streamable-HTTP. SSE (`--transport sse`) is for backward compatibility and has no authentication support.

### C60
- subtopic: D2.12
- tags: nvidia, trade-off

**Q:** A third-party MCP server has poorly named tools you can't change. What config-only fix exists in NeMo Agent Toolkit?

**A:** `tool_overrides` on the `mcp_client` function group sets a new `alias` and `description` per tool, and `include`/`exclude` filter the tools. For OpenAPI sources, fix `operationId` and summaries instead, then regenerate the tools.
