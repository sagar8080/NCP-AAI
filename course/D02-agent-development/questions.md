---
id: bank-D02
title: "D2 Question Bank"
theme: "Agent Development — intermediate to hard"
---

### Q1
- domain: D2
- subtopic: D2.1
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A research-assistant agent has used up its tool budget. The orchestrator now makes one last chat-completions call and asks the model to write the final report from the evidence it has already gathered. The same tool definitions are still sent, because the message history contains earlier tool calls and the team wants the request shape to stay stable. About 10% of the time, the model emits yet another `web_search` call instead of writing the report. Which request setting BEST guarantees a text-only answer on this call?

A. Keep `tool_choice` at `"auto"` and append a user message saying that no more tools may be used
B. Set `tool_choice` to `"required"` so that the model's output is always forced into a predictable, structured form
C. Set `tool_choice` to `"none"` for this request, so the model must answer in text even though tools are defined
D. Set `parallel_tool_calls` to `false`, so the model can emit at most one further call before answering

#### Explanation
`tool_choice: "none"` tells an OpenAI-compatible endpoint that the model must not call any tool on this request, even though tool definitions are present. That is exactly the "final answer only" turn the orchestrator needs. It is a request-level guarantee, not a hope that the model obeys an instruction.

- **A:** `"auto"` lets the model decide. An extra instruction lowers the rate of stray calls but does not guarantee zero.
- **B:** `"required"` does the opposite: it forces a tool call, so the report would never be written as text.
- **D:** Disabling parallel calls only limits how many calls come back per turn. A single `web_search` call is still allowed.

### Q2
- domain: D2
- subtopic: D2.6
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A Toolkit config defines functions with a registered custom _type. YAML parses successfully, but a clean container cannot discover that type. Which artifact should be checked before changing the NIM URL?

A. The installed plugin and registration entry point
B. The model’s quantization calibration data
C. The vector database’s distance metric
D. The NIM readiness probe’s timeout

#### Explanation
Toolkit resolves component types through installed registrations. Syntax validation and endpoint availability cannot substitute for packaging the custom component.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/extend/plugins.html).

- **B:** Component discovery occurs before model inference.
- **C:** Retrieval configuration does not install a Python component.
- **D:** A healthy endpoint cannot register a missing workflow component.

### Q3
- domain: D2
- subtopic: D2.2
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A NIM for LLMs 1.10 deployment uses a backend that supports guided decoding. A change-management function requires exactly one ID matching `CHG-[0-9]{6}`, with no JSON wrapper or explanation. Which supported constraint is the most direct fit?

A. Use a JSON-object response mode without specifying the field or value constraints
B. Use `nvext.guided_regex` with the required pattern and validate the returned ID against the change system
C. Set a stop sequence of `CHG-`
D. Raise top_p so the model can explore valid identifiers

#### Explanation
Guided regex constrains output syntax on a supported NIM backend. It cannot prove that a syntactically valid change ID exists or belongs to the caller; the application must perform that semantic and authorization check. The release is stated because guided-decoding support varies by backend and version.

NVIDIA implementation reference: [NIM 1.10 structured generation](https://docs.nvidia.com/nim/large-language-models/1.10.0/structured-generation.html).

- **A:** A generic JSON object does not enforce the requested bare-string format.
- **C:** Stopping at the prefix would prevent generation of the required identifier.
- **D:** Sampling diversity does not enforce a regular language.

### Q4
- domain: D2
- subtopic: D2.3
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

In one assistant turn, a travel agent emits three independent read-only tool calls: `get_flights` (1.2 s), `get_hotel_rates` (0.9 s) and `get_visa_rules` (0.4 s). The executor currently runs them one after another. If it runs them concurrently instead, about how long does the tool phase of this turn take?

A. About 0.4 s, the duration of the fastest call
B. About 0.83 s, the average duration of the three calls
C. About 1.2 s, the duration of the slowest call
D. About 2.5 s, the same as sequential, because the model must still see all three results

#### Explanation
Concurrent independent calls finish when the slowest one finishes, so the time is the maximum, about 1.2 s. Running them one after another takes the sum, 2.5 s. This latency saving is the main reason to use parallel tool calls when calls do not depend on each other.

- **A:** The fastest call finishing does not complete the phase. The model needs all three results.
- **B:** Averages don't describe a fan-out. Wall-clock time is set by the slowest branch.
- **D:** The model sees the results together either way. What matters is whether the calls overlap in time, and here they do.

### Q5
- domain: D2
- subtopic: D2.4
- objective: 2.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A tool client retries failed calls up to 4 times with exponential backoff: base delay 1 s, multiplier 2, no cap. It uses "full jitter", which draws each actual delay uniformly between 0 and the computed delay. Ignoring the duration of the calls themselves, what is the maximum total backoff wait, and what does full jitter contribute?

A. 15 s maximum (1 + 2 + 4 + 8). Jitter spreads retries out so clients don't hit the recovering service in synchronized waves
B. 8 s maximum (the last delay only). Jitter raises the maximum so that slow services get more time to recover
C. 31 s maximum (1 + 2 + 4 + 8 + 16). Jitter makes the total wait deterministic so that it can be budgeted
D. 15 s maximum (1 + 2 + 4 + 8). Jitter gives each client a unique retry slot, so collisions between clients cannot happen

#### Explanation
Four retries wait 1, 2, 4 and 8 s at most, 15 s in total. Full jitter can only shorten each wait, so the maximum stays at 15 s. Its purpose is to desynchronize clients so that retries don't arrive as a thundering herd.

- **B:** Waits add up across retries. Jitter as described can only lower each delay, never raise it.
- **C:** That counts a fifth retry. Jitter also makes waits random, not deterministic.
- **D:** The arithmetic is right, but jitter lowers the probability of collisions. It does not assign unique slots or guarantee zero collisions.

### Q6
- domain: D2
- subtopic: D2.4
- objective: 2.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A geocoding tool sits behind a circuit breaker. The breaker opens when more than 50% of calls in a 30-second window fail, and it stays open for 60 s before testing recovery. Which statement about this breaker is NOT correct?

A. While open, calls fail fast without contacting the geocoding API and return a structured "unavailable" result the agent can reason about
B. After the 60 s cool-down, the breaker moves to half-open and lets a limited number of trial calls through to probe recovery
C. If a trial call fails while half-open, the breaker returns to open and starts a new cool-down period
D. In the half-open state, all requests that were rejected while the breaker was open are replayed at once to confirm recovery quickly

#### Explanation
Half-open means a small, controlled number of probe calls. Replaying the whole backlog at once would hit a service that is just recovering with a burst, which is exactly what the breaker exists to prevent. Rejected calls have also already been answered with fail-fast results.

- **A:** Correct: failing fast is the purpose of the open state. It protects the agent's latency and the downstream service.
- **B:** Correct: after the cool-down, the breaker lets limited probe traffic through.
- **C:** Correct: a failed probe re-opens the breaker.

### Q7
- domain: D2
- subtopic: D2.5
- objective: 2.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A claims agent receives a damage photograph, an audio account, and a written policy. It routes every attachment through a text-only model and sometimes invents details from the filenames. Which integration change best addresses the failure?

A. Increase the text-only model’s context window while sending the same filenames
B. Use compatible vision and speech-processing paths, preserve modality-specific evidence and uncertainty, and pass validated outputs into the decision workflow
C. Treat the filename as a faithful description and ask the model to reason longer
D. Concatenate base64 encodings into ordinary text without a supported multimodal input contract

#### Explanation
Multimodal integration requires models and request interfaces that actually consume the relevant media. Preserve evidence, timestamps/regions where applicable, and uncertainty so downstream decisions can be checked.

- **A:** Context capacity does not add a missing modality capability.
- **C:** A filename is not evidence of image content or spoken words.
- **D:** Arbitrary base64 text does not establish a supported vision/audio interface.

### Q8
- domain: D2
- subtopic: D2.5
- objective: 2.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

After replacing Toolkit react_agent.system_prompt with a persona, a model emits prose instead of Action records. The default prompt previously worked. Which configuration preserves the parser contract?

A. Move the persona to NIM_MODEL_PROFILE
B. The default prompt plus additional_instructions
C. Increase parse retries while retaining the incomplete prompt
D. Remove tool descriptions so prose has fewer competing tokens

#### Explanation
Toolkit provides additional_instructions for augmenting the built-in agent prompt. Replacing the full prompt requires preserving its required tool and output-format instructions.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** A NIM profile cannot supply agent instructions.
- **C:** Retries do not restore the missing format/tool instructions.
- **D:** This removes needed tool-selection information.

### Q9
- domain: D2
- subtopic: D2.6
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A team keeps its NeMo Agent Toolkit workflow YAML in git. They want the pull-request pipeline to catch a misspelled top-level section (such as `function:`), an unknown `_type` or a missing required parameter before merge. The check must not call an LLM or run the workflow. Which command fits BEST?

A. `nat run --config_file config.yml --input "ping"` with a dummy input, failing the job if the command errors
B. `nat eval --config_file config.yml` against a one-row dataset
C. `nat serve --config_file config.yml --reload true` in a throwaway container
D. `nat validate --config_file config.yml`

#### Explanation
`nat validate` loads the configuration file and validates it against the registered component schemas without building or running the workflow: the top-level model rejects unknown sections, each `_type` must be registered, and required fields must be present. That makes it a cheap, deterministic gate in CI. (Component configs generally do not forbid extra fields, so a misspelled key *inside* a component can pass silently.)

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **A:** `nat run` executes the workflow, which calls the LLM and tools. It is slower, costs money and can be flaky.
- **B:** `nat eval` runs the workflow over a dataset and scores it. That is useful later, but it is not a static config check.
- **C:** Serving starts a live endpoint. It is heavier, and it still needs traffic before workflow-level problems show up.

### Q10
- domain: D2
- subtopic: D2.6
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A developer is writing a NeMo Agent Toolkit config and needs to know which function `_type` names are installed in the environment, and which parameters (with defaults) one of them accepts. Which is the MOST direct way to find this out?

A. Run `nat info components`, filtered by type or query, to list registered components and their parameters
B. Run `nat workflow create` to generate a template workflow that contains every installed function
C. Run `nat validate` on an empty config file, which prints every component type and parameter the file could contain
D. Search the environment's `site-packages` for classes that subclass `FunctionBaseConfig`

#### Explanation
`nat info components` lists locally registered components: the package, the component name to use in `_type`, and a description of configuration parameters and defaults. It can be filtered by type and by query.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **B:** `nat workflow create` scaffolds a new package (a `pyproject.toml` plugin entry, `register.py` and a config). It does not list installed components.
- **C:** Validation reports errors in a given file. It is not a component catalog.
- **D:** This could work, but it is slow and error-prone next to the built-in discovery command.

### Q11
- domain: D2
- subtopic: D2.12
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A vendor MCP tool has an ambiguous name. In Toolkit the team wants a client-side alias and description without changing the server implementation. Which configuration feature fits?

A. NIM_SERVED_MODEL_NAME
B. The workflow’s max_tool_calls
C. tool_overrides in the mcp_client function group
D. A Triton model repository name

#### Explanation
Toolkit’s MCP client can override tool aliases and descriptions. These changes improve model-facing metadata while the remote tool’s execution and authorization remain server responsibilities.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/mcp-client.html).

- **A:** This aliases a served model, not an MCP tool.
- **B:** This caps execution, not tool metadata.
- **D:** Model repository names do not rewrite MCP capability descriptions.

### Q12
- domain: D2
- subtopic: D2.7
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A custom NeMo Agent Toolkit function uses a LangChain document loader and a LangChain LLM internally. The team wants the toolkit's profiler to reliably capture the LLM and tool activity inside this function, instead of relying on the toolkit to infer the framework from the code. What is the recommended way to declare this?

A. Add `framework: langchain` under the function's entry in the workflow YAML
B. Pass `framework_wrappers=[LLMFrameworkEnum.LANGCHAIN]` to the `@register_function` decorator
C. Run `nat info components -t tool_wrapper` so the LangChain wrapper is registered for the session
D. Rewrite the function without LangChain, because the profiler only instruments toolkit-native code

#### Explanation
The `framework_wrappers` argument of `@register_function` declares which supported frameworks a function uses. The toolkit then applies the matching profiling instrumentation at build time. The toolkit can infer this, but the docs recommend setting it explicitly.

NVIDIA implementation reference: [Toolkit providers and framework clients](https://docs.nvidia.com/nemo/agent-toolkit/latest/extend/custom-components/adding-an-llm-provider.html).

- **A:** Framework usage is declared at registration in Python, not through a YAML key on the function entry.
- **C:** `nat info components` only lists what is installed. It configures nothing.
- **D:** The profiler supports LangChain, LlamaIndex, CrewAI and other frameworks. Removing LangChain is not needed.

### Q13
- domain: D2
- subtopic: D2.7
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A team has a working LangGraph agent in `external/support_agent/agent.py`. The compiled graph is stored in a module-level variable named `app`. They want to run it through NeMo Agent Toolkit with as few code changes as possible. Which `workflow` section is correct?

A. `_type: react_agent` with `tool_names: [app]` and `llm_name: nim_llm`
B. `_type: langgraph_wrapper` with `graph: app`
C. `_type: langgraph_wrapper` with `dependencies: [external/support_agent]` and `graph: external.support_agent.agent.build_app()`
D. `_type: langgraph_wrapper` with `dependencies: [external/support_agent]` and `graph: external/support_agent/agent.py:app`

#### Explanation
The `langgraph_wrapper` workflow type runs an existing LangGraph graph. Its required `graph` parameter uses the `path:variable_name` format, and `dependencies` adds directories to the Python path. This mirrors the LangGraph CLI configuration file.

NVIDIA implementation reference: [Toolkit providers and framework clients](https://docs.nvidia.com/nemo/agent-toolkit/latest/extend/custom-components/adding-an-llm-provider.html).

- **A:** A `react_agent` builds a new toolkit agent. It does not run the existing graph, and `app` is not a registered function.
- **B:** A bare variable name doesn't tell the wrapper which file defines the graph.
- **C:** The dependencies are right, but `graph` takes a file path and a variable name, not a dotted Python expression to call.

### Q14
- domain: D2
- subtopic: D2.8
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

An analytics agent sends generated Python to the NeMo Agent Toolkit `code_execution` function, which is backed by a Piston sandbox. The code builds a DataFrame, computes summary statistics into a variable `stats`, and saves a chart to `/tmp/plot.png`. The tool result comes back with empty output, and the agent tells the user "no results were produced". What is the cause?

A. Only stdout is returned; files and in-memory objects stay in the sandbox, so the code must print what it needs
B. The default 10-second timeout was reached, and timed-out runs return empty output
C. The default output limit truncated the statistics table to zero characters
D. Network egress is blocked in the sandbox, so the chart file could not be uploaded back to the agent's working directory

#### Explanation
The `code_execution` function returns the execution status plus `stdout` and `stderr`. The result the agent sees is whatever the code printed. Variables and files like `/tmp/plot.png` are not sent back. The fix is to print the needed values, or to return artifacts through a separate, designed channel.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **B:** A timeout shows up as an error status, not a clean empty success. Nothing in the scenario suggests a long run.
- **C:** The output limit truncates long output. It does not reduce printed output to nothing, and here nothing was printed at all.
- **D:** Blocking egress is a good control, but the tool never uploads files in the first place.

### Q15
- domain: D2
- subtopic: D2.8
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

The Toolkit code_execution function prints a summary and writes chart.png in its sandbox. The caller receives the summary but no image bytes. Which interface assumption needs correction?

A. NIM automatically embeds sandbox files in chat responses
B. The model cache serves files written by every tool
C. Captured stdout plus an explicit artifact-export path
D. Increasing max_tool_calls serializes the sandbox directory

#### Explanation
Tool output is an explicit interface. The built-in execution result does not implicitly transfer every file or in-memory object from the sandbox.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/functions/code-execution.html).

- **A:** NIM has no automatic filesystem bridge from this runner.
- **B:** Model artifact caching does not publish tool artifacts.
- **D:** A call-count limit does not change the function result schema.

### Q16
- domain: D2
- subtopic: D2.9
- objective: 2.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

An agent's model has a 32,768-token context window. The system prompt takes 2,500 tokens and the tool schemas 3,500. The team reserves 4,096 tokens for the model's output on each call. How many tokens are left for conversation history and tool observations before the loop must compact?

A. 26,768
B. 22,672
C. 28,672
D. 18,576

#### Explanation
32,768 − 2,500 − 3,500 − 4,096 = 22,672. The fixed prefix (system prompt and tool schemas) and the output reservation both come out of the window. The compaction policy should trigger before history reaches that number, usually with a safety margin.

- **A:** This forgets the output reservation (32,768 − 6,000).
- **C:** This subtracts only the output reservation and forgets the prompt and tool schemas.
- **D:** This subtracts the output reservation twice.

### Q17
- domain: D2
- subtopic: D2.10
- objective: 2.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A client needs a long Toolkit workflow to continue beyond an HTTP gateway’s total connection limit. Which API family should it evaluate instead of relying on a longer token stream?

A. The NIM /v1/models endpoint
B. Triton model repository polling
C. The Toolkit tracing exporter endpoint
D. Toolkit asynchronous submission and status APIs

#### Explanation
Toolkit’s asynchronous workflow interface separates job execution from one long HTTP response. Check persistence, authorization, and retry behavior for the deployed service.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/run-workflows/launching-ui.html).

- **A:** This lists served models; it does not submit workflow jobs.
- **B:** Model lifecycle polling does not track application tasks.
- **C:** Trace ingestion is not job submission.

### Q18
- domain: D2
- subtopic: D2.11
- objective: 2.6
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A textual Toolkit ReAct tool receives SQL with single quotes. The original Action Input is correct, but its non-JSON fallback parsing changes the quotes. Which ReAct option is relevant?

A. NIM_MAX_MODEL_LEN
B. return_error_on_exception on parallel_executor
C. normalize_tool_input_quotes
D. retrieve_memory_for_every_response

#### Explanation
The ReAct parser can normalize tool-input quotes. Disable that behavior when it corrupts a required input contract, and validate arguments before execution.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** Context length does not govern ReAct argument normalization.
- **B:** Parallel branch error aggregation does not normalize parsed input.
- **D:** Memory retrieval does not control the action-input parser.

### Q19
- domain: D2
- subtopic: D2.12
- objective: 2.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A NeMo Agent Toolkit workflow has eight tools, including `reset_user_mfa` and `disable_account`. The team wants to publish only the three read-only lookup tools over MCP to an IDE assistant used by developers. The internal agent must keep all eight. Which approach BEST fits?

A. Start the MCP server with `nat mcp serve --config_file config.yml --tool_names …`, listing only the three read-only tools
B. Serve the workflow with the SSE transport, which exposes only read-only tools by default
C. Delete the five other tools from the workflow YAML before running `nat mcp serve`
D. Publish all eight tools and ask the IDE assistant's users, through documentation and onboarding, not to call the administrative ones

#### Explanation
`nat mcp serve` accepts `--tool_names` to publish a subset of the workflow's tools. The internal workflow config stays unchanged, and the external surface holds only what developers need. That is least privilege at the publication boundary.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **B:** Transport choice has nothing to do with which tools are exposed. SSE is also the weaker choice, because the toolkit's SSE transport does not support authentication.
- **C:** This works for the MCP server, but it removes the tools from the internal agent too. Otherwise the team needs two drifting config files.
- **D:** A policy that relies on user restraint is not a control.

### Q20
- domain: D2
- subtopic: D2.12
- objective: 2.3
- type: multi
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A, C

A team is configuring NeMo Agent Toolkit `mcp_client` function groups to consume several MCP servers. Which TWO statements about transports are correct? (Choose two.)

A. `streamable-http` is the default transport and the recommended choice for new remote deployments
B. SSE is the recommended transport for new deployments, because it passes through HTTP proxies without extra setup
C. `stdio` launches a local MCP server process, configured with `command` and `args`, and communicates over its standard input and output
D. `stdio` requires a `url` for the server, just as the HTTP-based transports do
E. An `auth_provider` for protected servers can be attached with any of the three transports

#### Explanation
The toolkit's MCP client supports `streamable-http` (the default, recommended), `sse` (kept for backward compatibility) and `stdio` (a local subprocess started from `command` and `args`, with optional `env`).

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **B:** SSE is maintained for backward compatibility. The docs recommend streamable-HTTP for new work.
- **D:** A `url` is required for `sse` and `streamable-http`. `stdio` uses a command, not a URL.
- **E:** Authentication providers for protected MCP servers are supported only with the `streamable-http` transport.

### Q21
- domain: D2
- subtopic: D2.1
- objective: 2.3
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A payments agent calls `issue_refund(order_id: string, amount: number)`, where `amount` is described as "the refund amount". The payments backend interprets `amount` in minor currency units (cents). The model sometimes sends `19.99` and sometimes `1999` for the same $19.99 refund, and one customer was refunded $0.20. The team wants the interface itself to make the correct value unambiguous. What is the BEST change?

A. Enforce the existing schema with guided decoding so that `amount` is always emitted as a valid JSON number
B. Add a system-prompt line saying that refunds are always in US dollars and should be given precisely to two decimal places, as on the invoice
C. Set `tool_choice` to the named `issue_refund` function on refund turns so that the model focuses on this one tool
D. Rename the parameter to `amount_cents`, type it as an integer with a minimum and maximum, and describe it with an example ("1999 = $19.99")

#### Explanation
The ambiguity lives in the interface: a parameter called "amount" of type `number` accepts both interpretations. Putting the unit in the name, restricting the type to integer, adding bounds, and giving a worked example in the description remove the ambiguity where the model reads it. The backend can still validate against the order total.

- **A:** Both `19.99` and `1999` are valid numbers, so constraining to the current schema changes nothing.
- **B:** This contradicts the backend's minor-unit contract and leaves the schema ambiguous. Two-decimal dollars would then be wrong by a factor of 100.
- **C:** Forcing the tool choice addresses tool selection, not the unit of an argument.

### Q22
- domain: D2
- subtopic: D2.1
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A tool-capable NIM returns a chat-completions response with finish_reason set to tool_calls. The application needs the account balance. Which integration path supplies that balance?

A. Read the NIM model cache for the function result
B. Execute the proposed calls and return matched tool results
C. Query the NIM readiness endpoint for the balance
D. Configure a Triton ensemble to infer the account value from the function name

#### Explanation
The NIM tool-calling interface proposes calls. Its inference response must be connected to actual function execution and matching tool-result messages.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html).

- **A:** The model cache contains serving artifacts, not completed business calls.
- **C:** Readiness reports serving health, not application data.
- **D:** Business state must come from the authorized system of record.

### Q23
- domain: D2
- subtopic: D2.2
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A NIM 1.10 backend supports guided grammar generation. A Toolkit search function requires a filter language with parentheses, AND/OR operators, and typed comparisons, rather than JSON. Which approach directly constrains the supported output syntax?

A. Supply a grammar through the supported guided-generation interface, then validate field permissions and filter semantics in the search function
B. Use generic JSON-object mode and assume the filter string inside it is grammatically valid
C. Provide three examples and remove the filter parser
D. Accept every grammar-valid filter as authorized for every field

#### Explanation
Choose the constraint mechanism matching the output language and the selected NIM backend. Structural constraints complement, rather than replace, the Toolkit function's semantic and authorization checks.

NVIDIA implementation reference: [NIM 1.10 structured generation](https://docs.nvidia.com/nim/large-language-models/1.10.0/structured-generation.html).

- **B:** A JSON wrapper does not constrain the embedded language.
- **C:** Examples are not a parser or an enforced grammar.
- **D:** Grammar validity does not establish access to restricted fields or tenants.

### Q24
- domain: D2
- subtopic: D2.7
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A registered Toolkit function asks the builder for a LangChain LLM wrapper, but its registration omits framework_wrappers. Which contract should the author correct?

A. Set TensorRT-LLM tensor parallelism to the number of frameworks
B. Add the framework name to every user prompt
C. The required LLMFrameworkEnum in framework_wrappers
D. Move the LangChain object into the YAML model_name string

#### Explanation
Toolkit registration declares required framework wrappers so the builder can construct supported clients. Provider configuration and framework objects are different layers.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/extend/custom-components/custom-functions/functions.html).

- **A:** Model parallelism does not declare Python integration dependencies.
- **B:** Prompt text cannot configure builder dependencies.
- **D:** A model identifier is not a framework client.

### Q25
- domain: D2
- subtopic: D2.2
- objective: 2.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, D

A hotel-booking extractor uses schema-constrained generation with a schema containing `check_in` (date), `check_out` (date) and `nights` (integer). Every output is schema-valid. However, about 3% have `check_out` earlier than `check_in`, and some have a `nights` value that doesn't match the dates. Which TWO changes BEST address this? (Choose two.)

A. Add a JSON Schema `minimum` keyword on `check_out` that refers to the value of `check_in`
B. After parsing, validate cross-field rules in code (for example with a Pydantic model validator), and on failure send the specific error back for one regeneration
C. Replace JSON Schema constrained decoding with regular-expression constrained decoding, using a pattern that covers the entire JSON object
D. Remove `nights` from the generated schema and compute it in code from the two dates
E. Raise the temperature so that the model explores alternative date pairs

#### Explanation
Standard JSON Schema keywords constrain individual values, not relationships between fields, so guided decoding can't enforce `check_out > check_in`. Semantic validation after parsing catches violations and gives targeted feedback. Removing derived fields from generation removes a whole class of inconsistency.

- **A:** `minimum` takes a literal number, and standard JSON Schema has no keyword for "greater than another field's value". Dates are also strings, not numbers.
- **C:** A regex for a whole JSON object is brittle, and it still can't express the relationship between two dates.
- **E:** More randomness doesn't enforce a rule. It adds variance.

### Q26
- domain: D2
- subtopic: D2.3
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NeMo Agent Toolkit workflow uses a `parallel_executor` to fan out an incoming ticket to three analysis functions: `topic_agent`, `urgency_agent` and `risk_agent`. A `sequential_executor` then passes the fan-out result to a synthesis step. When `risk_agent`'s upstream API times out, the whole run fails, although the other two branches finished. The team wants synthesis to receive the two successful results plus a note that risk analysis failed. What is the BEST change?

A. Set `detailed_logs: true` on the `parallel_executor` so that branch failures are recorded
B. Set `return_error_on_exception: true` on the `parallel_executor` so that branch exceptions are captured as error text blocks instead of raised
C. Set `raise_type_incompatibility: false` on the `sequential_executor` so that the downstream synthesis step accepts partial or mismatched input
D. Increase `tool_call_max_retries` on the synthesis agent so it can retry the failed risk branch itself

#### Explanation
By default, `parallel_executor` raises the first branch exception, which fails the whole step. With `return_error_on_exception: true`, it captures branch exceptions and appends them as error text blocks. The fan-in then carries the successful results and an explicit failure marker for synthesis to reason about.

NVIDIA implementation reference: [NIM function calling](https://docs.nvidia.com/nim/large-language-models/1.10.0/function-calling.html).

- **A:** Detailed logs add visibility into fan-out and fan-in, but they don't change failure behavior.
- **C:** That option is about type compatibility between chained steps. The step still fails when a branch exception is raised.
- **D:** The synthesis agent never receives a tool error to retry, because the executor has already raised.

### Q27
- domain: D2
- subtopic: D2.3
- objective: 2.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, E

In a single turn, a cloud-operations agent emits five tool calls: `get_vm_status(vm-1)`, `get_vm_status(vm-2)`, `resize_disk(vm-1, 200GB)`, `restart_vm(vm-1)` and `get_billing(project-7)`. Which TWO executor policies are MOST appropriate? (Choose two.)

A. Run the read-only calls concurrently, capped by a per-downstream concurrency limit
B. Run all five calls concurrently, because emitting them in one turn signals that the model judged them independent
C. Deduplicate the two `get_vm_status` calls by tool name and return the single result under both call IDs
D. Execute every call one at a time on all turns, whatever each call's side effects, so that behavior is always predictable
E. Run the mutating calls on `vm-1` one at a time in the order emitted, not concurrently with each other or with reads of `vm-1`

#### Explanation
Side-effect classification drives the execution plan. Independent reads gain latency from concurrency, within limits that protect downstream services. Mutations of the same resource (resize, then restart) must be ordered, and a status read that overlaps a mutation of that VM can return an inconsistent state.

- **B:** A parallel batch from the model is not a proof of independence. Resizing and restarting the same VM concurrently can corrupt the operation.
- **C:** The calls have different arguments (`vm-1` and `vm-2`). Matching must use call IDs, not tool names.
- **D:** This is safe but gives up the latency benefit of the independent reads for no reason.

### Q28
- domain: D2
- subtopic: D2.3
- objective: 2.3
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A price-comparison agent emits 40 parallel `get_price(retailer, sku)` calls per turn. Each returns about 1,500 tokens of raw JSON, so the next LLM call receives about 60,000 tokens of tool messages. Latency spikes, and the model sometimes compares the wrong fields. The agent only needs the lowest in-stock price, the median, and the retailer list. Which design BEST fixes this?

A. Move to a model with a larger context window so that all 40 results fit comfortably
B. Keep only the first 10 results that arrive and drop the rest to stay within budget
C. Run a separate LLM summarization call on each of the 40 results before they reach the agent
D. Replace the fan-out with one batch tool, `compare_prices(sku, retailers[])`, which fans out in code and returns a compact aggregated table

#### Explanation
When the model doesn't need per-call reasoning, the fan-out and the merge belong below the tool boundary. Code can call 40 retailers concurrently and compute min, median and in-stock flags deterministically. The model then gets one small, correct table instead of 60k tokens it has to compare by hand.

- **A:** A larger window pays for the waste instead of removing it, and the model still has to do arithmetic across 40 blobs.
- **B:** Dropping late results biases the answer, since the cheapest retailer may be a slow one.
- **C:** This adds 40 LLM calls of cost and latency for a merge that code can do exactly.

### Q29
- domain: D2
- subtopic: D2.2
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

An application uses a NIM release that supports nvext.guided_choice. A routing turn must emit exactly one of billing, claims, or support, without a JSON object. Which request extension fits?

A. nvext.guided_choice with the three labels
B. nvext.guided_json with an unconstrained string schema
C. tool_choice set to auto without tool definitions
D. max_tokens set to one

#### Explanation
guided_choice restricts generation to a supplied set of strings on supported backends. Validate capability support for the deployed model/profile.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/structured-generation.html).

- **B:** An unconstrained string does not restrict output to the three labels.
- **C:** Tool selection does not specify this output vocabulary.
- **D:** The labels may tokenize differently, and a length limit does not enforce membership.

### Q30
- domain: D2
- subtopic: D2.4
- objective: 2.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A Toolkit deployment uses a NIM LLM provider and an HTTP payment function. Operators want to change model retry behavior without changing retries for payment execution. Where should the change be made?

A. In the NIM model profile’s tensor parallelism setting
B. In the ReAct parser retry setting alone
C. The NIM provider/client retry configuration
D. In the tool’s JSON Schema descriptions

#### Explanation
Provider retries, ReAct parsing recovery, and function retries are separate mechanisms in Toolkit. Configure the layer producing the failure and avoid multiplying retries across layers.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/llms/index.html).

- **A:** Parallelism concerns model execution, not HTTP retry policy.
- **B:** Parser retries address malformed agent output, not provider transport failures.
- **D:** Descriptions do not configure the client’s transport retries.

### Q31
- domain: D2
- subtopic: D2.5
- objective: 2.1
- type: single
- difficulty: hard
- focus: foundation
- answer: B

An appointments agent serves UK patients. Its system prompt says: "Always write dates for the user as DD/MM/YYYY." The `schedule_visit(date)` tool describes `date` only as "the visit date". The scheduling backend expects ISO 8601. The agent passes `"03/04/2026"` for a visit on 3 April, and the backend books 4 March. Which change BEST resolves the conflict?

A. Remove the DD/MM/YYYY rule from the system prompt, so that the model uses one date format everywhere
B. Specify the format on the parameter itself (`YYYY-MM-DD`, `format: date`, with an example), say the DD/MM rule applies only to user-facing text, and validate the value in the tool
C. Add three few-shot examples of `schedule_visit` calls that use DD/MM/YYYY dates
D. Have the backend guess the date format from the patient's locale settings

#### Explanation
The model received a global formatting rule and no format for the argument, so it applied the only rule it had. Put the argument's format where the model reads it for that call, in the parameter schema and description. Scope the prose rule to user-facing text and keep a validator as a backstop.

- **A:** This breaks a legitimate UX requirement to fix an interface gap.
- **C:** This teaches the model to send the format the backend misreads, which makes the bug more consistent.
- **D:** Guessing reintroduces ambiguity. `03/04` is valid in both formats.

### Q32
- domain: D2
- subtopic: D2.5
- objective: 2.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A bank's NeMo Agent Toolkit workflow uses `_type: react_agent`, because its self-hosted model has unreliable native tool calling. To add a persona, an engineer sets `system_prompt` to a three-paragraph text beginning "You are Ava, a friendly assistant for …" that describes tone and escalation rules. After deployment, the agent stops calling tools and answers everything from memory. What is the BEST fix?

A. Set `include_tool_input_schema_in_tool_description: false` so that tool descriptions no longer dilute the persona
B. Raise `parse_agent_response_max_retries` so that the agent gets more attempts to emit a valid action
C. Switch the workflow to `tool_calling_agent`, which doesn't depend on the system prompt describing tools
D. Restore the default ReAct prompt and move the persona and escalation text into `additional_instructions`

#### Explanation
A custom ReAct system prompt replaces the base prompt. It must still include the `{tools}` and `{tool_names}` variables and instruct the Thought/Action/Observation format, and the persona text did neither. `additional_instructions` exists to add domain or persona guidance on top of the working base prompt.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **A:** This removes argument-schema hints from tool descriptions, which makes argument errors more likely without restoring the missing tool list.
- **B:** More parsing retries can't help when the prompt never tells the model which tools exist or which format to use.
- **C:** The stem rules this out: the model's native tool calling is unreliable, which is why the ReAct agent was chosen.

### Q33
- domain: D2
- subtopic: D2.6
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

An evaluation team keeps four NeMo Agent Toolkit configs in git: baseline, low-temperature, larger-model, and debug (verbose). Each is about 180 lines and they differ in only one to three fields. Tool changes keep landing in some files and not others. Each variant must stay a named, reviewed file so that past eval runs can be reproduced exactly. Which approach BEST fits?

A. Keep only the baseline file and create the variants in CI scripts with `nat eval --override …` flags
B. Replace the differing fields with `${VAR:-default}` interpolation and set the variables separately in each eval job's environment
C. Make each variant a short file that sets `base:` to the baseline config and overrides only the fields that differ
D. Use YAML anchors and aliases to share the common sections among the four separate files

#### Explanation
Configuration inheritance through the `base` key merges a variant over a base file. Unspecified values are inherited, and chained inheritance is supported. Each variant stays a small committed file that is easy to review and reproduces exactly, while tools and shared settings live in one place.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **A:** Overrides are useful for ad-hoc experiments, but the variant definitions then live in pipeline scripts instead of reviewed config files.
- **B:** The file's behavior then depends on the runtime environment, so the committed file alone can't reproduce a past run.
- **D:** YAML anchors work only within a single document. They can't share content across separate files.

### Q34
- domain: D2
- subtopic: D2.6
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

To version prompts separately from config, a team sets `system_prompt: file://prompts/agent_prompt.yaml` in a NeMo Agent Toolkit workflow. The prompt file exists at that path relative to the config file. Loading the config fails when it reaches this field. What is the MOST likely cause?

A. `file://` loading only accepts certain text extensions (such as `.txt`, `.md`, `.prompt` or `.j2`), and `.yaml` is not one of them
B. `file://` paths resolve relative to the shell's working directory, not the config file's directory
C. `file://` references are allowed only in tool `description` fields, not in `system_prompt`
D. The prompt file contains Jinja placeholders that must be rendered first, and the toolkit rejects templates that have not been rendered

#### Explanation
For security, the toolkit's `file://` loader allows only an allow-list of text extensions (`.txt`, `.md`, `.j2`, `.jinja2`, `.jinja`, `.prompt`, `.tpl`, `.template`). Renaming the prompt to, for example, `agent_prompt.md` fixes the load.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **B:** Relative paths are resolved from the configuration file's directory, and the stem says the file is there.
- **C:** Any string field can use `file://`. The docs show it on `system_prompt`.
- **D:** Content is loaded as plain text without Jinja rendering, but unrendered placeholders don't cause a rejection.

### Q35
- domain: D2
- subtopic: D2.6
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A team self-hosts an open model whose chat endpoint doesn't return structured `tool_calls`, because the serving stack has no tool-call parser for it. The agent must choose among six tools dynamically, and later choices depend on earlier results. Which NeMo Agent Toolkit workflow type fits BEST?

A. `tool_calling_agent`, with `handle_tool_errors: true` so that malformed calls are retried
B. `react_agent`, which prompts for Thought/Action/Action Input text and parses the tool call from the model's output
C. `sequential_executor`, with the six tools listed in `tool_list` in the order they are usually needed
D. `tool_calling_agent`, with `return_direct` listing all six tools so that their outputs go straight to the user without further model processing

#### Explanation
The toolkit's tool calling agent needs an LLM with native tool-calling support. The ReAct agent drives tools through a text protocol that the toolkit parses, so it works without structured `tool_calls`. It also reasons between steps, which fits choices that depend on earlier results.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **A:** Error handling doesn't help when the model never produces structured tool calls.
- **C:** A sequential executor runs a fixed chain. It can't choose tools based on results.
- **D:** `return_direct` returns a tool's output straight to the user. It still depends on native tool calling to select the tool.

### Q36
- domain: D2
- subtopic: D2.6
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

In a NeMo Agent Toolkit workflow, the `llms.nim_llm` entry sets only `_type: nim`, `model_name` and `temperature: 0.0`. Short answers are fine. Longer reports stop mid-sentence, and the ReAct agent logs parsing errors whenever a thought is long. The NIM itself has a large context window, and server logs show no errors. What is the MOST likely cause?

A. `max_history` is cutting the agent's output to the last 15 messages
B. The workflow is served through the non-streaming endpoint, which truncates long responses
C. The NIM's context window is being exceeded on long reports, so the server silently drops the tail of each generated response
D. The `nim` LLM config's `max_tokens` has a small default (300), so long generations are cut off. Set it explicitly

#### Explanation
The toolkit's `NIMModelConfig` defaults `max_tokens` to 300. Long final answers and verbose ReAct thoughts reach that limit, so answers are truncated. A cut-off ReAct output often lacks the Action or Final Answer markers, which causes parsing errors. Set `max_tokens` to fit the task.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **A:** `max_history` limits how many past messages are kept as input. It doesn't truncate the text being generated.
- **B:** Non-streaming endpoints return the full result. They don't impose a length limit.
- **C:** Overflowing the context window gives a request error, not silent tail truncation, and the stem rules out server errors.

### Q37
- domain: D2
- subtopic: D2.7
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A team runs an existing LangGraph agent through NeMo Agent Toolkit with `_type: langgraph_wrapper`. The graph's code creates its model with `ChatOpenAI(model="…")`. To move to a self-hosted NIM, they add an `llms.nim_llm` entry to the workflow YAML and redeploy, but traces show the agent still calls the old provider. What is the BEST fix?

A. Add `llm_name: nim_llm` to the `langgraph_wrapper` workflow section so that the wrapper injects the model into the graph
B. Change the `ChatOpenAI` model string to use `${NIM_MODEL}` interpolation so that the YAML value flows into the code
C. Change the graph code to get its model from the toolkit builder (for example `get_llm("nim_llm", wrapper_type=LLMFrameworkEnum.LANGCHAIN)`) instead of building it directly
D. Reinstall the workflow package with `nat workflow reinstall` so that the wrapper picks up the new `llms` section

#### Explanation
The wrapper runs the graph as written. A model hard-coded in the graph ignores the toolkit's `llms` section. To make the LLM configurable, the agent code must request the named LLM from the builder, wrapped for LangChain. Swapping models then becomes a config change.

NVIDIA implementation reference: [Toolkit providers and framework clients](https://docs.nvidia.com/nemo/agent-toolkit/latest/extend/custom-components/adding-an-llm-provider.html).

- **A:** The wrapper's parameters are the graph path, dependencies, env and description. It has no LLM injection parameter.
- **B:** `${…}` interpolation is a feature of the YAML loader. It does nothing inside Python source code.
- **D:** Reinstalling doesn't change code that constructs its own client.

### Q38
- domain: D2
- subtopic: D2.7
- objective: 2.3
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: C, E

An architecture review is deciding whether NeMo Agent Toolkit can host a platform where some teams write LangChain tools, others use LlamaIndex, and one team uses CrewAI. Which TWO statements are correct? (Choose two.)

A. A workflow must use a single framework, so the LangChain and LlamaIndex components have to run as separate workflows
B. Existing agents must be rewritten as toolkit-native agent classes before the toolkit can run or profile them
C. A function registered once can be given to agents from different frameworks, because the builder returns it wrapped for the requested framework
D. Every supported framework has the same level of integration, including toolkit-provided embedder and retriever clients
E. The profiler can capture LLM and tool steps from components of different frameworks within the same workflow

#### Explanation
The toolkit is framework-agnostic. Functions and LLMs are defined once and wrapped for the framework that asks for them, for example through `wrapper_type` on the builder's `get_tools` or `get_llm`. Profiling instruments each supported framework, so a mixed workflow still produces one trace.

NVIDIA implementation reference: [Toolkit providers and framework clients](https://docs.nvidia.com/nemo/agent-toolkit/latest/extend/custom-components/adding-an-llm-provider.html).

- **A:** Mixing frameworks in one workflow is an intended use case.
- **B:** Existing components can be registered as functions, and LangGraph graphs can run through `langgraph_wrapper`.
- **D:** Support levels differ. The documented matrix shows, for example, that CrewAI has no toolkit-provided embedder or retriever clients, while LangChain has both.

### Q39
- domain: D2
- subtopic: D2.8
- objective: 2.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

An HR assistant's `get_employee_records` tool uses one service account that can read every employee's record. A manager asks for their team's salaries. Because of an injected instruction in a shared note, the agent also retrieves the salaries of another department and shows them. The organization wants the records system's own permissions to decide what each user can see. What is the BEST remediation?

A. Have the tool call the HR system with a short-lived token delegated from the requesting user (on-behalf-of), so the HR system enforces that user's permissions
B. Add a system-prompt rule that managers may only view records for their own direct reports
C. Filter the tool's output with a regex that removes salary fields for departments other than the manager's
D. Rotate the service-account password weekly and store it in a secret manager instead of an environment variable

#### Explanation
The tool holds more privilege than any single user, so any manipulation of the agent turns into a data leak (a confused deputy). Delegating the caller's identity means the record system enforces authorization. The agent can never get more than the user could get directly, whatever the prompt says.

- **B:** A prompt rule is exactly what the injection bypassed. It is not an enforcement point.
- **C:** Output filtering is brittle and keeps the over-privileged credential. Org structures and field names change.
- **D:** Better secret hygiene is good practice, but the account still reads everything, so the leak path remains.

### Q40
- domain: D2
- subtopic: D2.8
- objective: 2.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A platform team is reviewing how credentials are handled across an agent's twelve tools. Which practice is NOT consistent with least privilege?

A. Give each tool its own identity, scoped to the minimum operations it performs, such as a read-only database role for reporting and analytics tools
B. Have the tool runtime inject short-lived tokens at call time from a secret manager, never through the model's context or arguments
C. Store one long-lived administrator API key in the agent container's environment and share it across all tools, so rotation is centralized
D. Host mutating tools on a separate tool server with its own, more tightly scoped identity from read-only tools

#### Explanation
One long-lived admin key shared by every tool maximizes the blast radius. Any compromised tool, prompt injection or leaked environment exposes full administrative access for a long time. Centralized rotation doesn't offset that.

- **A:** Consistent with least privilege: each tool gets only what it needs.
- **B:** Consistent: short-lived, runtime-injected credentials stay out of the model's reach and expire quickly.
- **D:** Consistent: separating read and write paths lets each identity be scoped tightly.

### Q41
- domain: D2
- subtopic: D2.9
- objective: 2.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A Toolkit workflow uses named NIM LLM configs for extraction and synthesis. Only synthesis needs a larger output allowance. Which change confines the adjustment to that use site?

A. Increase max_tool_calls on the whole agent
B. max_tokens on the named synthesis LLM
C. Increase the embedding vector dimension
D. Set NIM_MODEL_PROFILE to the synthesis function name

#### Explanation
Toolkit can bind different functions to named LLM configurations. Output budgets belong to the generation configuration rather than the tool-call limit.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/llms/index.html).

- **A:** This raises allowed tool invocations, not synthesis output tokens.
- **C:** Embedding dimensions do not control generation length.
- **D:** Serving profile identifiers are not Toolkit function names.

### Q42
- domain: D2
- subtopic: D2.9
- objective: 2.1
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A customer-support agent calls a second LLM after every turn to rewrite the whole conversation into a summary, which replaces the history. Cost per conversation is up 35%, latency per turn has risen, and details drift as each summary is rebuilt from the previous summary. Most conversations are under ten turns and never approach the context limit. What is the BEST change?

A. Stop summarizing and rely on the framework to truncate the oldest messages when the limit is reached
B. Summarize every second turn instead of every turn, to halve the extra cost
C. Use a larger model for the summarization call so that each summary preserves more detail
D. Compact only when history crosses a threshold (for example about 75% of the budget), by summarizing the oldest block once and keeping recent turns verbatim

#### Explanation
Threshold-triggered compaction pays the summarization cost only in the long conversations that need it. Short conversations run untouched. Summarizing only the oldest block, once and incrementally, limits the drift that comes from re-summarizing summaries, and recent turns stay exact.

- **A:** Blind truncation drops early facts and can break tool-call pairs, trading cost for correctness failures.
- **B:** This halves the waste in short conversations that never needed compaction, and summary-of-summary drift remains.
- **C:** This raises cost further without fixing the fact that most conversations don't need summarizing.

### Q43
- domain: D2
- subtopic: D2.9
- objective: 2.1
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A claims agent's context grows by roughly 6,000 tokens per step, and runs of more than 15 steps hit the window limit. The team is listing mitigations. All of the following reduce context growth inside the loop EXCEPT:

A. Raising `max_tokens` on each LLM call so that the model can finish longer reasoning in fewer, larger steps
B. Returning only task-relevant fields from tools, with the full payload stored and retrievable by reference
C. Replacing stale observations with short placeholders once the agent has already acted on them and can re-fetch them if needed
D. Summarizing the oldest block of turns into a compact state note once a size threshold is crossed

#### Explanation
`max_tokens` caps generated output. Raising it lets each step produce more text, and that text is appended to the history, so growth per step increases. It also cuts into the space left for input. It doesn't remove anything already in context.

- **B:** Tool-side compaction shrinks every observation at the source.
- **C:** Observation masking removes stale bulk.
- **D:** Threshold summarization bounds the size of history.

### Q44
- domain: D2
- subtopic: D2.10
- objective: 2.5
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A research agent already caps tool calls at 15 per run. Even so, some runs cost 40 times the median, because `fetch_page` returns very large pages and reasoning tokens balloon. A few runs also take more than 20 minutes. Which TWO guards BEST bound cost and time per run? (Choose two.)

A. A per-run token or cost budget tracked across all LLM calls, which stops the loop gracefully with a partial answer when exhausted
B. Raise the tool-call cap to 30 so that runs have room to finish instead of being cut off
C. Lower the tool-call cap to 5 so that expensive runs have fewer steps
D. An overall wall-clock deadline per run that cancels outstanding work and returns the best available result
E. Re-run the most expensive runs with a different random seed to get cheaper trajectories

#### Explanation
A step cap limits the number of iterations, but not tokens per step or elapsed time. Cost and latency need their own budgets: a cumulative token or cost meter and an overall deadline. Both should end the run gracefully with what has been gathered so far.

- **B:** More steps raise the ceiling on cost and time.
- **C:** Fewer steps hurt quality on legitimate tasks, and one huge page can still blow the cost of a single step.
- **E:** Re-running costs more money and gives no bound.

### Q45
- domain: D2
- subtopic: D2.10
- objective: 2.5
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, C

A helpdesk agent keeps calling `search_kb(query="reset password")` with identical arguments. It gets the same empty result each time, until it hits its tool-call limit and fails. Which TWO measures BEST address this? (Choose two.)

A. Raise the tool-call limit so the agent has more attempts to find an answer
B. Detect repeated identical calls (same tool and normalized arguments) and answer the repeat with a message that the call was already made and a different approach is needed
C. After a set number of consecutive no-progress steps, end the loop and escalate or answer with what is known
D. Raise the temperature so that the model varies its queries on its own
E. Cache the first result and return it again for each repeat, without any other message

#### Explanation
Loop detection plus a no-progress stop condition turns a silent loop into feedback or a graceful exit. The model is told explicitly that repeating the call won't help. If progress still stalls, the run stops early instead of burning the whole budget.

- **A:** More attempts mean a longer, more expensive loop.
- **D:** Randomness might break the loop by chance but doesn't guarantee it, and it hurts consistency elsewhere.
- **E:** Caching saves backend load, but the model still sees "same result" with no signal to change course, so the loop continues.

### Q46
- domain: D2
- subtopic: D2.10
- objective: 2.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A report-generation workflow served with `nat serve` takes 2–6 minutes per request. The corporate API gateway terminates any HTTP request after 60 seconds of total duration, even if data is still flowing. Clients get 504 errors and resubmit, which starts duplicate runs. What is the BEST change?

A. Switch clients to the streaming endpoint so that the connection carries data continuously and is never considered idle by the gateway
B. Submit through the async workflow endpoint (`/v1/workflow/async`) with a client-chosen `job_id`, and poll for status
C. Lower `max_tool_calls` so that every report finishes within 60 seconds
D. Ask the gateway team to raise the timeout to 10 minutes for all routes

#### Explanation
Long-running work should be a job rather than a long request. The toolkit's async endpoint returns a job ID and status right away. Resubmitting with the same `job_id` returns that job's latest status instead of starting a new run, which removes the duplicates.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **A:** The constraint is total duration, not idle time, so streaming still hits the 60 s cut-off.
- **C:** Capping steps to meet a transport limit damages report quality and may still exceed 60 s.
- **D:** A global timeout change weakens protection for every route and still leaves duplicate submissions possible.

### Q47
- domain: D2
- subtopic: D2.11
- objective: 2.6
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A NeMo Agent Toolkit `react_agent` has a `run_sql` tool. Queries with string literals, such as `WHERE last_name = 'O''Brien'`, sometimes reach the database with their quotes changed and fail with syntax errors. The trace shows the model's original Action Input was correct. Which setting is MOST likely responsible?

A. `parse_agent_response_max_retries` is too low, so malformed outputs are passed through unchanged
B. `include_tool_input_schema_in_tool_description` is on, so the schema text alters how quotes are escaped
C. `pass_tool_call_errors_to_agent` is on, so the database error rewrites the next input
D. `normalize_tool_input_quotes` is on (the default), so when JSON parsing of the input fails, single quotes are replaced with double quotes. Set it to `false` for this agent

#### Explanation
When a ReAct Action Input fails to parse as JSON, the agent's default fallback replaces single quotes with double quotes and parses again. That rescues sloppy JSON but corrupts quote-sensitive content such as SQL. The docs name `normalize_tool_input_quotes: false` for exactly this case.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **A:** Retry counts control re-prompting after parsing errors. They don't rewrite quote characters.
- **B:** This option adds the argument schema to tool descriptions. It doesn't transform inputs.
- **C:** Passing errors back lets the model see a failure. The corruption is in the transformation of the input, not in error handling.

### Q48
- domain: D2
- subtopic: D2.11
- objective: 2.6
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, E

A finance agent's answers sometimes contain figures that appear in no tool result, for example "Q3 revenue was $4.2M" when `get_financials` returned 4,020,000. The team needs to catch these before the answer reaches the user. Which TWO controls BEST detect them? (Choose two.)

A. Set temperature to 0 for the final-answer call
B. Extract every numeric claim from the draft answer, normalize units and formats, and check each against the values in the run's tool results, blocking or regenerating on a mismatch
C. Constrain the final answer with JSON Schema constrained decoding to a schema that has a `revenue` number field
D. Raise `max_tokens` so that the model has room to copy full figures from the tool output
E. Require each figure in the answer to cite the tool-call ID it came from, and verify that the cited result contains that value

#### Explanation
Detection needs a check against ground truth. Both correct options tie each figure to the actual tool outputs, either by matching normalized values or by checking citations against the cited result. Unsupported numbers are caught deterministically before delivery.

- **A:** Greedy decoding can still produce a wrong figure, and it detects nothing.
- **C:** A schema makes the figure well-formed. A wrong number is still a valid number.
- **D:** The error is fabrication or rounding, not truncation, and more room detects nothing.

### Q49
- domain: D2
- subtopic: D2.12
- objective: 2.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A workflow consumes a vendor's MCP server through a NeMo Agent Toolkit `mcp_client` function group. The vendor's tools are named `t1_query` and `t2_query`, with one-line descriptions ("Runs query"), and the agent confuses them. The team can't change the vendor's server, and it wants the fix in configuration rather than new code. What is the BEST approach?

A. Fork the vendor's MCP server, rename the tools, and host the fork internally
B. Wrap each MCP tool in a new custom toolkit function whose Python docstring gives a better description
C. Use `tool_overrides` in the `mcp_client` config to give each tool a clear `alias` and a precise `description`
D. Add a paragraph to the system prompt explaining what `t1_query` and `t2_query` actually do and when each one should be used

#### Explanation
The `mcp_client` function group supports `tool_overrides`, which override the name (`alias`) and `description` of tools discovered from the server. The agent sees clear, distinct tool definitions, the vendor server stays unchanged, and the fix is configuration only.

NVIDIA implementation reference: [Toolkit workflow tools](https://docs.nvidia.com/nemo/agent-toolkit/latest/get-started/tutorials/add-tools-to-a-workflow.html).

- **A:** A fork creates a maintenance burden and breaks the "can't change the server" boundary in spirit, since the team now owns a copy.
- **B:** This works but requires new code, which the team wants to avoid when configuration can do it.
- **D:** Guidance in the prompt helps somewhat, but the tool definitions stay misleading. Descriptions are the strongest signal for tool selection.

### Q50
- domain: D2
- subtopic: D2.12
- objective: 2.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A legacy reporting API works in two steps: `POST /reports` returns `202 Accepted` with a job ID, and `GET /reports/{id}` returns the status and, when done, a download link. Reports take 3–10 minutes. The team is turning this API into agent tools. Which TWO design choices are MOST appropriate? (Choose two.)

A. Expose `start_report` that returns the job ID and an estimated completion time right away, and `get_report_status(job_id)` that returns the status and, once finished, the link
B. Expose a single `generate_report` tool that polls internally and blocks until the report is ready, so the agent sees a single call
C. Give the agent a generic `http_request` tool and the two URLs, so it can manage polling itself
D. Make `start_report` accept a client request key, so a repeated start for the same logical request returns the existing job instead of creating a duplicate
E. Have `start_report` return a predicted download URL immediately, so the agent can share it with the user before the job is done

#### Explanation
Long-running APIs map to a start/status pair. The agent loop stays responsive and can tell the user a report is in progress, check back later or hand off to a notification. An idempotent start prevents duplicate jobs when the agent or the client retries.

- **B:** Blocking for up to 10 minutes stalls the loop and breaks per-call timeouts.
- **C:** A raw HTTP tool widens the attack surface and puts protocol handling on the model.
- **E:** A link to a report that doesn't exist yet invites broken links and false claims of completion.

