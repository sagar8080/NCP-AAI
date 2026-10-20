---
id: cards-D05
domain: D5
title: "D5 Flashcards"
---

### C1
- subtopic: D5.1
- tags: concept

**Q:** What distinguishes Chain-of-Thought, Tree-of-Thoughts and Graph-of-Thoughts structurally?

**A:** CoT is one linear chain of intermediate steps. ToT branches into several partial "thoughts", evaluates them, prunes and backtracks. GoT allows arbitrary graphs, so thoughts from different branches can be aggregated (merged) and refined in loops.

### C2
- subtopic: D5.1
- tags: trade-off

**Q:** When does Tree-of-Thoughts pay off over plain Chain-of-Thought?

**A:** When early choices can lead to dead ends, partial states can be scored reliably, and the latency/cost budget allows many calls. Without a trustworthy partial-state evaluator, ToT mostly multiplies cost for little gain.

### C3
- subtopic: D5.1
- tags: concept

**Q:** In Tree-of-Thoughts, when do you prefer BFS (with a beam) versus DFS?

**A:** BFS with a small beam suits shallow, fixed-depth trees where siblings can be compared at each level. DFS with pruning and backtracking suits deep trees where violations can be detected mid-path and a budget limits how many states you can keep.

### C4
- subtopic: D5.1
- tags: trap

**Q:** Trap: "More reasoning structure always helps." When is plain CoT (or no CoT) the right choice?

**A:** For linear multi-step computations with one valid path, CoT is enough; for simple, already-accurate classification under tight latency, even CoT adds cost without accuracy gain. ToT/GoT only pay when there is real search or aggregation to do.

### C5
- subtopic: D5.2
- tags: concept

**Q:** How does self-consistency work, and why does it need non-greedy sampling?

**A:** Sample several diverse reasoning paths (temperature > 0) and take the most frequent final answer, marginalising out individual reasoning errors. With greedy decoding every sample follows the same path, so the vote adds nothing.

### C6
- subtopic: D5.2
- tags: trap

**Q:** Trap: "Majority voting can only raise accuracy." When does it lower it?

**A:** When the model has a systematic error so the wrong answer is more probable than the right one. Voting (and more samples) then converges on the wrong answer. Fix the skill instead, e.g. with a deterministic tool.

### C7
- subtopic: D5.2
- tags: concept

**Q:** Why normalise answers before a self-consistency vote?

**A:** Equivalent answers in different forms ("1.5 L", "1500 mL") split the votes and let a minority win. Canonicalising (value + unit, parsed dates, normalised labels) makes agreement countable.

### C8
- subtopic: D5.2
- tags: trade-off

**Q:** Best-of-N with a verifier versus majority voting: when does each fit?

**A:** Use a verifier (unit tests, checker, reward model) when one exists and outputs differ in form, like code. Use majority voting for short discrete answers without a verifier. Universal self-consistency lets the LLM pick the most consistent free-form sample.

### C9
- subtopic: D5.2
- tags: concept

**Q:** Test-time compute: sequential revision vs parallel sampling—which for which problems?

**A:** Research on compute-optimal scaling finds allocation should depend on difficulty: sequential refinement suits cases where the approach is right but details slip; parallel diverse samples or search suit hard cases where the approach itself is often wrong.

### C10
- subtopic: D5.3
- tags: nvidia

**Q:** How is reasoning switched on and off for Llama-3.3-Nemotron-Super-49B-v1?

**A:** Through the system prompt: "detailed thinking on" or "detailed thinking off". The model card says the system prompt should hold that control string and all other instructions go in the user prompt.

### C11
- subtopic: D5.3
- tags: nvidia, number

**Q:** What sampling settings does the Llama-3.3-Nemotron-Super-49B-v1 model card recommend per reasoning mode?

**A:** Reasoning ON: temperature 0.6, top-p 0.95. Reasoning OFF: greedy decoding. Greedy decoding with long reasoning traces risks repetitive, runaway output.

### C12
- subtopic: D5.3
- tags: nvidia

**Q:** How does NVIDIA-Nemotron-Nano-9B-v2 control reasoning per request and per turn?

**A:** It reasons by default. "/no_think" in the system prompt turns reasoning off; "/think" or "/no_think" in a user message gives turn-level control. The trace is wrapped in `<think>` … `</think>`.

### C13
- subtopic: D5.3
- tags: nvidia, trap

**Q:** Trap: "Set a low max_tokens to bound reasoning latency." Why is a thinking budget better?

**A:** `max_tokens` caps the whole output and can cut off the answer or truncate JSON. A thinking budget (described for Nemotron Nano 9B v2) caps only reasoning tokens, then closes the trace so the model still writes a complete answer.

### C14
- subtopic: D5.3
- tags: trade-off, nvidia

**Q:** In a multi-step agent on a Nemotron reasoning model, where should reasoning be on, and why is per-step switching cheap?

**A:** On for steps that need deliberation (constrained planning, diagnosis, verification); off for mechanical steps (argument formatting, extraction). Nemotron toggles are prompt-level ("detailed thinking on/off", "/think", "/no_think"), so each request can choose without redeploying.
### C15
- subtopic: D5.4
- tags: definition

**Q:** Define the HTN terms compound task, primitive task and method.

**A:** A compound task is abstract and must be decomposed; a primitive task maps directly to an executable action (a tool call). A method says how a compound task decomposes into subtasks and has preconditions that decide when it applies.

### C16
- subtopic: D5.4
- tags: nvidia

**Q:** What does the NeMo Agent Toolkit reasoning agent (`_type: reasoning_agent`) do?

**A:** It uses a reasoning-capable LLM (one that supports thinking tags) to create a task-specific plan up front, then passes the plan to the function named in `augmented_fn`, usually an existing agent. It plans ahead instead of reasoning between steps.

### C17
- subtopic: D5.4
- tags: trap

**Q:** Trap: "Finer decomposition is always safer." What goes wrong?

**A:** Over-decomposition turns in-context work into many sequential LLM calls: latency grows and errors compound. Decompose to subtasks that map to a tool call or a checkable output, and cap plan length.

### C18
- subtopic: D5.4
- tags: concept

**Q:** Name good replanning triggers for a long-running plan.

**A:** Goal change by the user; an observation that violates a remaining step's precondition (even when the call succeeded); budget or time overrun beyond a margin; a subtask that exhausts retries with no alternative method. Not: every successful step.

### C19
- subtopic: D5.5
- tags: concept

**Q:** Short-term versus long-term memory in an agent?

**A:** Short-term (working) memory is the context window plus in-flight state: recent turns, plan, scratchpad, fresh tool results, scoped to one task/session. Long-term memory is an external store of durable, cross-session knowledge, retrieved selectively.

### C20
- subtopic: D5.5
- tags: trade-off

**Q:** How do you keep a very long session inside the context window without losing key facts?

**A:** Keep recent turns verbatim, fold older ones into a rolling summary, and pin critical confirmed values in a structured state block. Blind truncation loses early facts; bigger windows raise cost and still suffer mid-context recall loss.

### C21
- subtopic: D5.5
- tags: nvidia

**Q:** What is the NeMo Agent Toolkit memory subsystem for, and where is it configured?

**A:** Storing and retrieving long-term, user-specific data (conversation history, preferences) across steps and sessions. Providers are declared in the workflow's `memory:` section and referenced by name from memory tools or the automatic memory wrapper.

### C22
- subtopic: D5.5
- tags: trap

**Q:** Trap: stateless replicas lose a user's in-progress conversation during a deploy. Is this a long-term memory problem?

**A:** No. It is short-term, conversation-scoped state that lived in process memory. Checkpoint it externally keyed by conversation/thread ID; don't dump it into long-term memory, and sticky sessions don't survive restarts.

### C23
- subtopic: D5.6
- tags: definition

**Q:** Define episodic, semantic and procedural memory with one agent example each.

**A:** Episodic: specific time-stamped events ("called on 3 June about a late delivery"). Semantic: stable facts about entities ("plan tier is Gold"). Procedural: how to do a task (a verified reconciliation procedure or skill).

### C24
- subtopic: D5.6
- tags: concept

**Q:** Map each memory type to a fitting storage design.

**A:** Episodic: append-only, time-stamped event log with embeddings and metadata. Semantic: entity/attribute store or knowledge graph with upserts and validity intervals. Procedural: versioned prompts, skills or tools in a library, indexed by when they apply.

### C25
- subtopic: D5.6
- tags: concept

**Q:** What is memory consolidation?

**A:** Distilling repeated episodic evidence into semantic or procedural memory, such as 38 aisle-seat requests becoming "prefers aisle seats". Keep links to the source episodes for provenance and correction.

### C26
- subtopic: D5.6
- tags: nvidia

**Q:** Which long-term memory providers does NeMo Agent Toolkit document as included plugins?

**A:** Mem0 (`nvidia-nat-mem0ai`), Redis (Redis-maintained `nemo-agent-toolkit-redis`), Zep (`nvidia-nat-zep-cloud`) and MemMachine (`nvidia-nat-memmachine`, experimental). Custom providers implement the `MemoryEditor` interface.

### C27
- subtopic: D5.7
- tags: nvidia

**Q:** In NeMo Agent Toolkit, which interface does a memory provider implement, and which built-in tools expose memory to an agent?

**A:** `MemoryEditor`, with async `add_items`, `search(query, top_k)` and `remove_items`. Agents use the built-in `add_memory`, `get_memory` and `delete_memory` tools, each pointing at a backend declared under `memory:`.
### C28
- subtopic: D5.7
- tags: trap

**Q:** Trap: dedupe by "cosine > 0.8 means same fact, overwrite." Why is this dangerous?

**A:** Negations and related entities embed closely ("allergic to penicillin" and "not allergic to amoxicillin"). Use similarity only to find candidates; a comparison step decides ADD, UPDATE, DELETE or NOOP.

### C29
- subtopic: D5.7
- tags: trade-off

**Q:** Should memory extraction run synchronously before the reply?

**A:** Usually not. If the current reply doesn't depend on the write, run extraction in the background after responding with idempotent upserts. Keep retrieval on the request path because the reply depends on it.

### C30
- subtopic: D5.7
- tags: nvidia

**Q:** What does the NeMo Agent Toolkit `auto_memory_agent` do, and what are its feature flags?

**A:** It wraps any agent (`inner_agent_name`, `memory_name`, `llm_name`) to capture and retrieve memory automatically. Flags, all default true: `save_user_messages_to_memory`, `retrieve_memory_for_every_response`, `save_ai_messages_to_memory`.

### C31
- subtopic: D5.7
- tags: concept

**Q:** How do you handle temporary facts like "I'm in Berlin this week"?

**A:** Classify temporal validity at write time and store a validity window (valid-until), so the fact stops being retrieved after it expires. Uniform TTLs are too blunt: they delete durable facts and keep temporary ones too long.

### C32
- subtopic: D5.8
- tags: concept

**Q:** What is the Generative Agents retrieval score?

**A:** A weighted sum of recency (exponential decay since the memory was last accessed), importance (LLM-rated 1–10) and relevance (embedding similarity), each normalised to [0, 1] before combining.

### C33
- subtopic: D5.8
- tags: trap

**Q:** Trap: recency based on last access time. What feedback loop can it cause?

**A:** Each retrieval refreshes last-access time, restoring recency and making the memory more likely to be retrieved again, so a stale memory can dominate after one chance hit. Decay from event time for facts, or limit the refresh.

### C34
- subtopic: D5.8
- tags: concept

**Q:** Retrieval returns five near-duplicate memories on one topic. Retrieval-side fix?

**A:** Maximal Marginal Relevance (MMR): pick each next memory for relevance minus similarity to those already selected, so top-k covers several topics. Increasing top-k just adds more duplicates.

### C35
- subtopic: D5.8
- tags: trade-off

**Q:** Two memories disagree. Supersede or keep both?

**A:** Supersede when it is a real update to the same entity and attribute (keep history with valid-until). Keep both with qualifiers when each is true in a different context (short-haul vs long-haul seat). Use provenance; for high-stakes decisions, show the conflict and confirm.

### C36
- subtopic: D5.9
- tags: concept, nvidia

**Q:** Where must memory isolation be enforced in a multi-user agent, and how does NeMo Agent Toolkit's automatic memory wrapper behave?

**A:** In the storage/retrieval layer, from the authenticated identity (mandatory filter or per-user namespace), never from an LLM-filled argument. The toolkit's `auto_memory_agent` reads only the identity resolved by the runtime session and fails closed when none is available.
### C37
- subtopic: D5.9
- tags: nvidia, trap

**Q:** Trap: NeMo Agent Toolkit memory tools configured with a fixed `user_id` in a multi-user service. What happens, and what do the docs recommend?

**A:** All users share one memory namespace and see each other's data. A fixed `user_id` is for single-user or service identities; current docs describe a trusted `user_id_resolver` that returns the authenticated user's stable ID per operation.

### C38
- subtopic: D5.9
- tags: concept

**Q:** A GDPR erasure request covers "memory". What must you delete beyond raw memory entries?

**A:** Derived artifacts (summaries, reflections, consolidated facts that mention the user), caches and index replicas built from them, and anything in logs under the retention policy. Base weights that never saw the data do not need retraining.

### C39
- subtopic: D5.9
- tags: trap

**Q:** Trap: a semantic response cache in front of a personalised agent. What's the risk and the fix?

**A:** Similar queries from different users hit each other's personalised answers. Scope cache keys by tenant and user, and keep memory-personalised answers out of the shared cache. Raising the similarity threshold does not fix it.

### C40
- subtopic: D5.10
- tags: definition

**Q:** What are the parts of Reflexion?

**A:** An actor that attempts the task, an evaluator that produces a feedback signal (tests, heuristics or an LLM judge), and a self-reflection model that writes a short verbal lesson into episodic memory for later attempts. No weight updates.

### C41
- subtopic: D5.10
- tags: trap

**Q:** Trap: "Reflexion always improves the agent." When does it hurt?

**A:** When the feedback signal is unreliable (misjudged successes or failures) lessons poison memory, and when the reflection list grows unbounded it adds cost and conflicts. Gate on trustworthy signals, scope lessons and retrieve only the few relevant ones.

### C42
- subtopic: D5.10
- tags: concept

**Q:** What makes a reflection entry useful?

**A:** A specific cause and corrective action ("on 429, wait for Retry-After"), plus the scope where it applies (tool, error type, task type) so it is retrieved only when relevant. Not full trajectories, not vague advice.

### C43
- subtopic: D5.12
- tags: nvidia, trade-off

**Q:** How does NeMo Agent Toolkit's `rewoo_agent` execute its plan, and what does an LLMCompiler-style design add?

**A:** The toolkit's ReWOO agent plans all tool calls up front with evidence placeholders (#E1, #E2), executes the steps sequentially substituting outputs, then solves. LLMCompiler adds dependency-aware parallel dispatch (latency ≈ critical path) and a joiner that can replan.
### C44
- subtopic: D5.11
- tags: trade-off

**Q:** Act or ask: what decides it?

**A:** Compare the expected cost of acting wrongly (P(wrong) × cost of error, higher when irreversible) with the cost of asking (friction, delay). Ambiguous plus irreversible: ask. Clear best reading plus cheap to undo: act, state the assumption, offer the alternative.

### C45
- subtopic: D5.11
- tags: trap

**Q:** Trap: gating actions on the model's stated confidence ("I'm 90% sure").

**A:** Verbalised confidence is often poorly calibrated. Use empirical signals (agreement across samples, token probabilities, multiple matching entities) and set thresholds from labelled outcomes and the cost of errors.

### C46
- subtopic: D5.11
- tags: concept

**Q:** How should an agent ask when several required details are missing?

**A:** Ask once for all missing required slots, state the defaults it inferred (for example home airport from the profile) so the user can correct them, and don't ask for what memory or context already answers.

### C47
- subtopic: D5.12
- tags: definition

**Q:** What are LLMCompiler's three components?

**A:** A function-calling planner that emits tasks with dependencies (a DAG); a task-fetching unit that dispatches tasks once their dependencies resolve and substitutes placeholder variables with earlier outputs; and an executor that runs the tasks in parallel.

### C48
- subtopic: D5.12
- tags: number

**Q:** How do you estimate LLMCompiler wall-clock time for a plan?

**A:** Planning time + length of the longest dependency chain (critical path) of task durations + the final joiner call. Sequential (ReWOO-style) execution instead pays the sum of all task durations.

### C49
- subtopic: D5.12
- tags: trap

**Q:** Trap: trusting the planner's DAG as emitted. What check prevents unsafe parallel dispatch?

**A:** Validate before dispatch: every placeholder reference must match a declared dependency on an existing task, and the graph must be acyclic. Otherwise a task can run with unresolved inputs and cause side effects.

### C50
- subtopic: D5.12
- tags: trade-off

**Q:** What's the risk of dispatching many side-effecting tasks in parallel, and how do you control it?

**A:** Rate limits, retry storms and duplicate side effects. Cap concurrency per tool, use idempotency keys, and parallelise freely only read-only or idempotent tasks.
