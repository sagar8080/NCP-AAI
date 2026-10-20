---
id: bank-D05
title: "D5 Question Bank"
theme: "Cognition, Planning, and Memory — intermediate to hard"
---

### Q1
- domain: D5
- subtopic: D5.1
- objective: 5.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A benefits-eligibility agent computes a member's out-of-pocket cost by applying four plan rules in a fixed order: deductible, then coinsurance, then the per-visit cap, then the annual maximum. There is only one valid order and no branching. Offline review shows that when the model answers directly it often skips the per-visit cap. Latency budget is 3 seconds. Which change is the MOST cost-effective fix?

A. Tree-of-Thoughts with three candidate computations per rule, scored by a judge model before continuing
B. Chain-of-Thought with one worked example, writing out each rule's result in order
C. Graph-of-Thoughts that computes each rule in a separate branch and aggregates the four results
D. Self-consistency: sample fifteen answers at high temperature and take the majority amount, which averages out skipped rules

#### Explanation
The task is a single, linear multi-step computation. The failure is a skipped intermediate step, which is exactly what Chain-of-Thought fixes: making each step explicit forces the model to apply every rule in order. One extra block of output tokens fits the 3-second budget.

- **A:** There is nothing to search. With one valid order, branching and judging add many calls and latency without new information.
- **C:** The rules are sequential (each uses the previous result), so they cannot be computed independently and merged.
- **D:** Fifteen samples multiply cost and latency, and if the direct answers systematically skip the same rule, voting just confirms the mistake.

### Q2
- domain: D5
- subtopic: D5.2
- objective: 5.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A lab-assistant agent uses self-consistency with seven samples to answer volume-conversion questions. For one question the samples end in "1.5 L", "1500 mL", "1,500 ml", "1.5 litres", "0.15 L", "0.15 L" and "2 L". The vote picks "0.15 L", which is wrong. What should the team change?

A. Increase the sampling temperature so that the reasoning paths become more diverse
B. Replace self-consistency with a single greedy chain-of-thought, because voting cannot handle answers that carry units
C. Canonicalise each final answer (value and unit) before counting the votes
D. Ask a judge model to pick the sample with the longest and most detailed reasoning

#### Explanation
Four of the seven samples agree on the correct quantity, but exact string matching splits them into four separate "answers", so a two-vote minority wins. Self-consistency needs comparable answers; normalising them (value plus unit) before counting restores the majority.

- **A:** Diversity is already present. The problem is how answers are compared, not how they are generated.
- **B:** Voting works fine for numeric answers once they are canonicalised; dropping it throws away the accuracy gain.
- **D:** Picking the longest rationale introduces verbosity bias and ignores the agreement signal entirely.

### Q3
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A team serves Llama-3.3-Nemotron-Super-49B-v1 through NIM. Their system prompt is a 40-line persona and policy block that ends with the line "detailed thinking on". Reasoning traces appear on some requests but not others, and the team cannot explain why. According to the model card, what should they change?

A. Put only the control string in the system prompt and move the persona and policy into the user message
B. Put "detailed thinking on" at the start of every user message and leave the system prompt unchanged
C. Remove the control string and set temperature to 0, which makes the model reason consistently
D. Redeploy the NIM with a model profile that has reasoning permanently enabled, so the prompt no longer affects whether it reasons

#### Explanation
For this model, reasoning ON/OFF is controlled by the system prompt, set to "detailed thinking on" or "detailed thinking off", and the model card says all other instructions belong in the user prompt. Burying the control string at the end of a long system prompt departs from the format the model was trained on.

NVIDIA implementation reference: [NVIDIA Nemotron model cards](https://huggingface.co/nvidia).

- **B:** The documented control channel for this model is the system prompt, not the user turn.
- **C:** Temperature does not switch reasoning on; the card recommends greedy decoding for reasoning OFF and temperature 0.6 / top-p 0.95 for reasoning ON.
- **D:** NIM profiles choose engine, precision and GPU configuration; they do not turn reasoning mode on or off.

### Q4
- domain: D5
- subtopic: D5.4
- objective: 5.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A returns agent uses an HTN-style planner. The task "resolve return" can be carried out as either "refund to original card" (allowed within 30 days of purchase) or "issue store credit" (allowed after 30 days). Each of those expands into steps such as "verify receipt" and "call refund API". In HTN terms, what selects between the card-refund and store-credit expansions?

A. A primitive task, because it maps directly to one tool call
B. An operator's effects, which update the world state after the refund step has been executed
C. The goal state, which the planner searches backwards from
D. A method, whose preconditions decide when that decomposition applies

#### Explanation
In hierarchical task networks, a compound task ("resolve return") has one or more methods. Each method lists the subtasks it decomposes into and the preconditions under which it applies (within 30 days, or after). The planner picks an applicable method, then keeps decomposing until only primitive tasks remain.

- **A:** Primitive tasks are the leaves ("call refund API"); they do not choose between decompositions.
- **B:** Effects describe what an executed operator changes; they do not choose a decomposition.
- **C:** HTN planning refines tasks top-down; it is not a backward search from a goal state as in classical STRIPS-style planning.

### Q5
- domain: D5
- subtopic: D5.5
- objective: 5.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A tax-preparation assistant runs long interactive sessions (often 150+ turns). Late in the session it starts forgetting figures the user gave near the start, and requests approach the model's context limit. Nothing needs to persist after the session ends. Which approach BEST manages this working memory?

A. Write every turn to a long-term vector store and retrieve the top three turns by similarity to the current request on each call
B. Keep recent turns verbatim, fold older turns into a rolling summary, and pin the confirmed figures as session state
C. Switch to a model with a larger context window and keep sending the full transcript
D. Drop turns older than the last 30 so the prompt always fits

#### Explanation
The need is short-term memory for one session. A sliding window of recent turns plus a rolling summary keeps the prompt bounded, and pinning key figures as explicit state guarantees that the facts the task depends on are never summarised away.

- **A:** A long-term store is unnecessary when nothing must persist, and similarity-only retrieval can miss the exact figure needed.
- **C:** A bigger window postpones the problem, raises cost per call, and long prompts still suffer from mid-context recall loss.
- **D:** Blind truncation deletes exactly the early figures that are being forgotten.

### Q6
- domain: D5
- subtopic: D5.6
- objective: 5.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A travel agent's memory holds 40 episodic records from past bookings. In 38 of them the traveller asked to change the assigned seat to an aisle seat. Each new booking still starts with a window seat, and the agent only fixes it after the traveller complains. What memory change fits BEST?

A. Consolidate the episodes into a semantic preference ("prefers aisle seats") linked to its sources, and apply it by default
B. Store each future seat change as another episodic record so the pattern becomes stronger
C. Move all 40 episodic records into the system prompt so the model always sees them
D. Add a procedural rule telling the agent to ask every traveller about their seat preference at the start of each new booking

#### Explanation
Repeated episodes that express the same stable fact should be consolidated into semantic memory. A single profile fact is cheap to retrieve and apply, and linking it to the episodes keeps provenance for review or correction.

- **B:** More episodes do not help if the agent never distils them; the default never changes.
- **C:** Forty raw records bloat every prompt and still leave the model to infer the pattern.
- **D:** Asking every time ignores what is already known and adds friction.

### Q7
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A Llama Nemotron deployment documents reasoning-mode controls in its system prompt. A team ports those controls unchanged to a different Nemotron family. What should it verify?

A. Only whether both model names contain Nemotron
B. Only that both endpoints return HTTP 200
C. The target model’s documented reasoning-control interface
D. Whether the old model’s tokenizer count is lower

#### Explanation
Reasoning controls are model/version specific. Use the exact supported interface, then verify the intended mode and task quality.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/models.html).

- **A:** Family branding does not guarantee identical controls.
- **B:** Successful transport does not establish the requested reasoning mode.
- **D:** Token count does not validate control-token semantics.

### Q8
- domain: D5
- subtopic: D5.8
- objective: 5.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

A support agent stores one episodic memory per past call. A long-standing customer has twelve distinct billing calls and single calls about shipping, returns and a warranty claim. When asked to "summarise this customer's history", retrieval with top-5 cosine similarity returns five billing calls. The memories are genuinely different episodes, so merging them is not an option. Which retrieval change helps MOST?

A. Increase top-k from 5 to 50 and let the model work out which memories matter for the summary
B. Re-rank candidates with Maximal Marginal Relevance to balance relevance and diversity
C. Add a recency weight so the newest five memories are returned
D. Lower the embedding dimension so that the twelve billing memories look less similar to each other and stop crowding the results

#### Explanation
Similarity-only top-k returns clusters of near-duplicates when one topic dominates. MMR trades relevance against redundancy with already-selected items, so the result covers billing once or twice and also the shipping, returns and warranty episodes.

- **A:** Fifty memories bloat the prompt and still over-represent billing.
- **C:** Recency picks the latest calls, which may all be billing again; it does not target coverage.
- **D:** Reducing dimension degrades embedding quality overall and gives no control over diversity.

### Q9
- domain: D5
- subtopic: D5.9
- objective: 5.4
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: B, E

An EU user asks a shopping assistant to erase all personal data it holds about them. Engineers have already deleted the user's raw entries from the long-term memory vector store. Which TWO additional places MUST the erasure also cover? (Choose two.)

A. The base LLM weights, which were never trained on user conversations
B. Derived memories that mention the user, such as conversation summaries and reflection notes written from their sessions
C. The embedding model used to vectorise memories
D. The public product catalogue indexed for RAG
E. Copies of the user's data in caches and index replicas, such as a response cache or a secondary search index built from the memory store

#### Explanation
Erasure has to follow the data wherever it was copied or derived. Summaries and reflections are personal data too, even though they are not the raw entries, and caches or replicas silently keep serving deleted content if they are forgotten.

- **A:** Weights that never saw user data do not hold it; retraining is not required.
- **C:** An embedding model is a shared function, not a store of this user's data.
- **D:** The public catalogue contains no personal data about the user.

### Q10
- domain: D5
- subtopic: D5.10
- objective: 5.5
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: A, C, E

A coding agent will use Reflexion to improve on programming tasks that come with unit tests. Which THREE components belong to the Reflexion loop? (Choose three.)

A. An actor that generates the code and actions for each trial
B. A gradient update that fine-tunes the actor on its failed trials
C. An evaluator that scores each trial, here using the unit-test results
D. A human reviewer who labels every intermediate step before the next trial
E. A self-reflection step that turns the evaluator's signal into a short verbal lesson stored in memory for the next trial

#### Explanation
Reflexion reinforces an agent through language instead of weight updates: an actor attempts the task, an evaluator produces a reward signal, and a self-reflection model writes a verbal lesson into an episodic memory buffer that conditions the next attempt.

- **B:** Reflexion explicitly avoids weight updates; learning lives in the stored text.
- **D:** The feedback signal can come from tests, heuristics or an LLM; per-step human labelling is not part of the method.

### Q11
- domain: D5
- subtopic: D5.11
- objective: 5.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A flight-booking agent receives "Book me flights to Singapore for the conference." It knows the user's home airport from their profile, but the travel dates, the number of travellers and the cabin class are all unknown and none has a sensible default. How should the agent proceed?

A. Ask once for the dates, traveller count and cabin class, noting the home airport it will use
B. Ask for the dates first, then the traveller count in the next turn, then the cabin class in a third turn
C. Book the cheapest economy fare for one traveller on the next available dates and let the user change it later
D. Search every combination of dates and cabin classes, then show the full result grid without asking anything

#### Explanation
Several required details are genuinely missing and booking is costly to undo, so asking is right. Batching the missing items into one question minimises round-trips, and stating the inferred home airport lets the user correct it without an extra turn.

- **B:** One question per turn triples the round-trips for information that could be collected at once.
- **C:** Guessing all three parameters for a paid booking is likely to be wrong and expensive to reverse.
- **D:** An unconstrained search is wasteful and still leaves the user to specify what they want.

### Q12
- domain: D5
- subtopic: D5.12
- objective: 5.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A team is reading the LLMCompiler paper to decide whether to adopt it for parallel tool use. Which of the following is NOT a component of the LLMCompiler architecture?

A. A function-calling planner that emits tasks with their dependencies
B. A task-fetching unit that dispatches tasks whose dependencies are resolved and substitutes earlier outputs into their arguments
C. An executor that runs the dispatched tool calls in parallel
D. A value model that scores partial reasoning branches so the weakest can be pruned before execution

#### Explanation
LLMCompiler has three parts: a planner that produces a dependency graph of tasks, a task-fetching unit that dispatches ready tasks and replaces placeholder variables with earlier results, and an executor that runs tasks concurrently. Scoring and pruning partial branches belongs to Tree-of-Thoughts-style search, not to LLMCompiler.

- **A:** The planner is the first component.
- **B:** The task-fetching unit is the scheduler between the planner and the executor.
- **C:** The executor carries out the parallel calls.

### Q13
- domain: D5
- subtopic: D5.1
- objective: 5.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A team uses Tree-of-Thoughts to design three-step marketing-mix allocations. Every solution has exactly three decision levels, each level has many candidate moves, and a cheap evaluator can score any partial allocation reliably. They want the best allocation within a fixed number of evaluator calls. Which search strategy suits this tree BEST?

A. Depth-first search that follows one allocation all the way to the final level before backtracking to try its siblings
B. A single greedy path that keeps only the top-scored move at each level
C. Breadth-first search that keeps the best few candidates per level (a beam)
D. Random sampling of complete allocations with no evaluation of partial states

#### Explanation
With a shallow, fixed depth and a reliable evaluator at each level, breadth-first search with a small beam compares siblings directly and keeps only the most promising ones, which uses the evaluator budget well. The original Tree-of-Thoughts work used BFS for this kind of shallow problem and DFS for deeper ones.

- **A:** DFS pays off on deep trees where dead ends appear late; here it wastes budget descending before comparing siblings.
- **B:** Keeping one path discards alternatives, which is the point of ToT.
- **D:** Ignoring the reliable partial-state evaluator gives up the main advantage of tree search.

### Q14
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: multi
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B, D

A team is integrating NVIDIA-Nemotron-Nano-9B-v2 into a multi-turn agent and wants to control reasoning without redeploying. According to the model card, which TWO statements are correct? (Choose two.)

A. Setting temperature to 0 disables the reasoning trace
B. Placing "/no_think" in the system prompt turns reasoning off
C. Reasoning can only be changed by restarting the NIM with a different profile
D. "/think" or "/no_think" in a user message gives turn-level control of reasoning
E. Setting `max_tokens` to 0 limits the output to the final answer without reasoning

#### Explanation
The model reasons by default; "/no_think" in the system prompt turns it off, and the same keywords in a user message control reasoning for that turn. Both are request-level controls, so no redeployment is needed.

NVIDIA implementation reference: [NVIDIA Nemotron model cards](https://huggingface.co/nvidia).

- **A:** Temperature changes sampling, not whether the model produces a reasoning trace.
- **C:** The control is in the prompt; profiles do not toggle reasoning.
- **E:** A zero output limit produces no answer at all; it is not a reasoning switch.

### Q15
- domain: D5
- subtopic: D5.5
- objective: 5.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A team is planning how to use memory in NVIDIA NeMo Agent Toolkit. Which statement about the toolkit's memory support is NOT accurate?

A. The memory subsystem is intended for long-term memory such as a user's conversation history and preferences
B. Memory backends are declared in a `memory:` section of the workflow configuration and referenced by name
C. The memory module holds the ReAct agent's scratchpad for the current request
D. Built-in `add_memory`, `get_memory` and `delete_memory` tools let an agent read and write memory explicitly

#### Explanation
The toolkit's memory module stores and retrieves long-term, user-specific information across steps and sessions, with providers such as Mem0, Redis and Zep declared under `memory:`. The agent's working scratchpad for the current request is short-term state handled by the agent loop itself, not by the memory provider.

NVIDIA implementation reference: [Toolkit memory](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html).

- **A:** This matches the documented purpose of the memory subsystem.
- **B:** Backends are declared under `memory:` and referenced by name, for example from memory tools or the automatic memory wrapper.
- **D:** These are the built-in memory tools.

### Q16
- domain: D5
- subtopic: D5.7
- objective: 5.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A team wraps its ReAct agent with the NeMo Agent Toolkit `auto_memory_agent`. They want every user message captured and relevant memories injected before each call, but they do not want the agent's own responses stored, because those sometimes contain unverified claims. Which configuration matches?

A. Keep all defaults and ask the inner agent's prompt not to repeat unverified claims
B. `save_user_messages_to_memory: false`, `retrieve_memory_for_every_response: true`, `save_ai_messages_to_memory: true`
C. `save_user_messages_to_memory: true`, `retrieve_memory_for_every_response: false`, `save_ai_messages_to_memory: false`
D. `save_user_messages_to_memory: true`, `retrieve_memory_for_every_response: true`, `save_ai_messages_to_memory: false`

#### Explanation
The wrapper's three feature flags all default to true. Turning off only `save_ai_messages_to_memory` keeps user-message capture and automatic retrieval while stopping agent output from being written back as memory.

NVIDIA implementation reference: [Toolkit memory](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html).

- **A:** With defaults, agent responses are still saved; a prompt instruction does not change what the wrapper writes.
- **B:** This inverts the requirement: it drops user messages and keeps agent responses.
- **C:** This disables automatic retrieval, which the team wants.

### Q17
- domain: D5
- subtopic: D5.8
- objective: 5.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A grocery assistant stores each order as an episodic memory with an `order_date` field. When a user asks "What did I order last Tuesday?", semantic retrieval returns orders from many different weeks that mention similar products. What is the BEST retrieval fix?

A. Resolve "last Tuesday" to a date range, filter candidates on `order_date`, then rank the remaining memories by relevance
B. Add a strong recency weight to the retrieval score so that the most recent orders always rank ahead of older ones
C. Switch to a larger embedding model that understands dates better
D. Retrieve every order and ask the model to find the right one

#### Explanation
The query contains an explicit time constraint that similarity alone cannot enforce. Turning the expression into a metadata filter on the event timestamp restricts candidates to the correct day, and relevance ranking then works within it.

- **B:** Recency favours the latest orders, which may be after last Tuesday; it approximates the filter instead of applying it.
- **C:** Embeddings are not reliable at matching relative dates to stored timestamps.
- **D:** Loading all orders is costly and error-prone when a precise filter is available.

### Q18
- domain: D5
- subtopic: D5.2
- objective: 5.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A meeting-notes agent writes a free-form summary of each call. Quality varies between samples, so the team wants to generate several summaries and keep the best-supported one. Exact-match majority voting does not work because no two summaries are identical. Which technique is designed for this situation?

A. Standard self-consistency with a higher number of samples, so that a majority eventually emerges among the summaries
B. Greedy decoding, which always returns the single most probable summary
C. Universal self-consistency: the LLM picks the sample most consistent with the others
D. Tree-of-Thoughts with backtracking over each sentence of the summary, scored by a judge model

#### Explanation
Universal self-consistency extends the voting idea to free-form outputs by letting the model judge which candidate agrees most with the rest, since no exact-match vote is possible. It keeps the "consensus across samples" benefit without requiring discrete answers.

- **A:** More samples do not help when every sample is unique; the vote never has a majority.
- **B:** Greedy decoding produces one output and offers no consensus signal.
- **D:** Sentence-level tree search is expensive and needs a reliable evaluator of partial summaries, which does not exist here.

### Q19
- domain: D5
- subtopic: D5.11
- objective: 5.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

An HR self-service agent must decide when to stop and ask a clarifying question before acting. Which signal is the LEAST useful trigger for asking?

A. Several sampled interpretations of the request disagree about what the user wants
B. The user's reference ("my manager's approval") matches more than one record in the HR system
C. A required parameter for the chosen action is missing and has no safe default
D. The user's message is longer than 200 words

#### Explanation
Useful triggers measure ambiguity or missing information that affects the action: disagreement between interpretations, multiple matching entities, or a missing required value. Message length says nothing about whether the request is ambiguous.

- **A:** Disagreement between sampled interpretations is a direct uncertainty signal.
- **B:** Multiple matching records mean the agent cannot know which one is meant.
- **C:** A missing required value with no default blocks the action.

### Q20
- domain: D5
- subtopic: D5.12
- objective: 5.3
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

An events agent must fetch weather forecasts for six candidate cities (independent calls, about 2 s each) and then recommend one. Today it runs a ReAct loop: one LLM call per city plus a final recommendation call. The team switches to an LLMCompiler-style design without plan streaming. Which statement about the new design is MOST accurate?

A. The number of LLM calls stays at seven, but each call is shorter
B. One planner call emits all six fetches, which run concurrently, and a final call recommends: about two LLM calls and about 2 s of tool time
C. The LLM is still called after each fetch to decide whether the next fetch is needed, so only the LLM share of latency drops while tool time stays about 12 s
D. The fetches still run one after another, but results are cached so the second run is faster

#### Explanation
Planning up front removes the per-step LLM calls, and dispatching the independent fetches together makes tool latency roughly that of the slowest call instead of the sum. Only the planning and final (joining) calls remain.

- **A:** Removing per-step reasoning calls is where the LLM savings come from.
- **C:** Calling the LLM after every fetch is ReAct behaviour, which LLMCompiler replaces.
- **D:** Caching does not create parallelism, and each city's forecast is a different call.

### Q21
- domain: D5
- subtopic: D5.1
- objective: 5.2
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A logistics team built a Tree-of-Thoughts planner for warehouse-network redesign. The same LLM that proposes partial plans also rates each one from 1 to 10. After a month the ToT planner costs twelve times as much as Chain-of-Thought and produces no better final plans. An analysis shows that the LLM's ratings of partial plans barely correlate with the final plans' true cost. What should the team do NEXT?

A. Increase the branching factor from three to eight so more candidate plans are explored
B. Increase the search depth so each branch is expanded further before pruning
C. Replace the self-rating with a grounded evaluator for partial plans (for example a cost and capacity calculator), or drop ToT if no such evaluator can be built
D. Switch to Graph-of-Thoughts so branches can be merged and refined

#### Explanation
Tree search is only as good as its state evaluation. If partial-plan scores do not track true quality, pruning is effectively random and the extra branches are wasted. The fix is a better evaluator; without one, a cheaper strategy is the rational choice.

- **A:** More branches ranked by a meaningless score cost more and are pruned no better.
- **B:** Deeper expansion multiplies calls without fixing the pruning signal.
- **D:** Graph-of-Thoughts still depends on scoring thoughts to decide what to merge and refine; the same weak evaluator would undermine it.

### Q22
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A reasoning-capable NIM can return reasoning content separately from completed tool calls. A tool executor currently parses the entire generated text as executable arguments. Which contract should it use?

A. Completed structured tool calls, separate from reasoning
B. Every text span mentioning a function name
C. The NIM health response as the final call
D. The tokenizer’s first complete sentence

#### Explanation
The model’s output interface determines where executable proposals appear. Application validation must consume completed calls, not reasoning narration.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html).

- **B:** Reasoning may discuss rejected actions and incomplete arguments.
- **C:** Health data contains no authorized tool proposal.
- **D:** Sentence completion is not tool-call completion.

### Q23
- domain: D5
- subtopic: D5.2
- objective: 5.2
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A payroll agent uses self-consistency with nine samples. For questions about pay periods that span a leap day, evaluation shows each single sample is right only 35% of the time, and wrong samples almost all land on the same off-by-one date. With voting, accuracy on these questions falls to 20%. What is the BEST fix?

A. Route the date arithmetic to a deterministic date-calculation tool
B. Increase the number of samples to 31 so that the vote becomes more stable
C. Lower the temperature so that the samples converge on one answer
D. Use weighted voting where each sample's vote is weighted by the model's stated confidence

#### Explanation
Majority voting helps when the correct answer is the most likely outcome. When the model has a systematic error and the wrong answer is more probable, voting amplifies it. The reliable fix is to remove the weak skill from the model by using a tool that computes dates exactly.

- **B:** More samples make the vote converge more surely on the more probable, wrong answer.
- **C:** Lower temperature also concentrates on the most probable answer, which is the wrong one.
- **D:** Stated confidence is poorly calibrated and tends to be high on the same systematic error.

### Q24
- domain: D5
- subtopic: D5.2
- objective: 5.2
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A code-generation agent writes a Python function for each ticket, and each ticket includes unit tests. The team samples eight candidate functions per ticket. Voting on the exact source text rarely finds a majority because correct solutions differ in variable names and structure. How should they choose among the eight candidates?

A. Pick the candidate with the highest average token log-probability
B. Pick the shortest candidate, because simpler code is more likely to be correct
C. Pick the most frequent candidate after normalising whitespace and comments
D. Run the tests on each candidate and keep one that passes

#### Explanation
When a trustworthy verifier exists, best-of-N selection with that verifier beats voting: it checks behaviour, not surface form. Unit tests are exactly that verifier, and they also tell the agent when none of the eight works.

- **A:** Log-probability tracks fluency, not correctness.
- **B:** Length is a weak proxy and ignores the tests entirely.
- **C:** Normalising whitespace does not make structurally different correct programs identical, so the vote still splits.

### Q25
- domain: D5
- subtopic: D5.2
- objective: 5.2
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A math-tutoring agent has a fixed test-time compute budget per problem. Analysis shows two groups: on medium problems, first attempts usually use the right method but contain small slips; on the hardest problems, first attempts usually choose the wrong method. A step-checking verifier is available. How should the budget be spent?

A. Use parallel sampling with majority voting for every problem, since it is the simplest form of test-time scaling
B. Medium problems: verifier-guided sequential revision; hardest problems: diverse parallel samples or search scored by the verifier
C. Medium problems: diverse parallel samples with a majority vote; hardest problems: repeated sequential revisions of the first attempt, guided by the verifier
D. Spend the whole budget on one very long reasoning trace for every problem

#### Explanation
Research on test-time compute scaling finds that the best allocation depends on difficulty. When the approach is right but details are wrong, refining one attempt is efficient. When the approach itself is wrong, revising it keeps you stuck, so exploring diverse alternatives works better.

- **A:** One strategy for all problems ignores the difference the analysis found.
- **C:** This is the reverse: revising a wrong method on hard problems rarely escapes it, and parallel sampling wastes budget on medium problems that need small fixes.
- **D:** A single trace cannot explore alternative methods for the hardest problems and ignores the verifier.

### Q26
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A compliance team runs Llama-3.3-Nemotron-Super-49B-v1 with "detailed thinking on" and, for reproducibility, sets temperature to 0 for every call. Some requests now produce very long, repetitive reasoning that hits the token limit before any answer appears. Reasoning-off calls behave well with the same settings. What is the BEST change?

A. Switch reasoning off for all calls, since greedy decoding is incompatible with reasoning
B. Keep temperature 0 for reproducibility and raise the token limit until every reasoning trace finishes and an answer finally appears
C. Use the model card's settings per mode: temperature 0.6 and top-p 0.95 with reasoning on, greedy decoding with reasoning off
D. Keep temperature 0 and add a "be concise, avoid repeating yourself" instruction to the system prompt next to the control string

#### Explanation
The model card recommends temperature 0.6 and top-p 0.95 for reasoning ON and greedy decoding for reasoning OFF. Greedy decoding on long reasoning traces is prone to repetition loops, which matches the symptom. Following the recommended settings per mode fixes the runaway traces while keeping reasoning where it helps.

NVIDIA implementation reference: [NVIDIA Nemotron model cards](https://huggingface.co/nvidia).

- **A:** This gives up reasoning where the task needs it; the issue is the sampling setting, not reasoning itself.
- **B:** A larger limit makes looping traces longer and more expensive without ending them.
- **D:** The system prompt should hold only the control string, and a "be concise" instruction does not fix the decoding problem.

### Q27
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Toolkit planner changes to a reasoning-capable Nemotron NIM. A client that parsed the entire text as tool JSON now fails on reasoning text. A proposed fix is to strip every occurrence of angle-bracket text before executing the remainder. What is the sound integration change?

A. Use the model's documented reasoning/tool-output interface and validate the extracted completed tool call before execution
B. Use the generic stripping rule and execute any remaining JSON without validation
C. Treat reasoning text as a tool observation and feed it back as an executed result
D. Set temperature to zero and retain the incompatible parser

#### Explanation
Changing the model can change output conventions. Match the Nemotron model card and NIM API behavior, separate reasoning from actionable output, and retain strict tool validation. Do not assume one tag convention works for every model.

NVIDIA implementation reference: [NVIDIA Nemotron model cards](https://huggingface.co/nvidia).

- **B:** Ad hoc deletion can corrupt content and does not establish a valid authorized call.
- **C:** Model reasoning is not an external tool result.
- **D:** Deterministic output can still violate the client's assumed format.

### Q28
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Toolkit workflow needs an initial plan from a reasoning model and then execution by an existing ReAct function. Which Toolkit composition provides that role?

A. A NIM profile named after the ReAct function
B. A reranker endpoint called without documents
C. A Triton model repository poller
D. reasoning_agent with the ReAct function as augmented_fn

#### Explanation
Toolkit’s reasoning agent generates initial guidance and delegates execution to its augmented function. This does not mean the initial plan is automatically recomputed after each observation.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** Profiles configure serving rather than composing workflow functions.
- **B:** Reranking is not planning plus tool execution.
- **C:** Repository management does not orchestrate reasoning steps.

### Q29
- domain: D5
- subtopic: D5.3
- objective: 5.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A team has a working NeMo Agent Toolkit ReAct agent on a fast non-reasoning model. On complex requests it wanders because it has no plan. They want a Nemotron reasoning model to produce a task-specific plan up front, pass it to the existing ReAct agent, and leave that agent and its model unchanged. Which configuration fits BEST?

A. Change the ReAct agent's `llm_name` to the reasoning model so it reasons at every step
B. `_type: reasoning_agent` with `llm_name` set to the reasoning model and `augmented_fn` set to the ReAct agent
C. Wrap the ReAct agent in `auto_memory_agent` so past plans are stored and retrieved
D. Replace the ReAct agent with a `rewoo_agent` that uses the reasoning model to plan all tool calls up front and then execute them

#### Explanation
The toolkit's reasoning agent reasons ahead of time by generating a plan with a reasoning-capable LLM, then passes that plan to the function named in `augmented_fn`, typically an agent. This adds up-front planning without changing the existing agent or its model.

NVIDIA implementation reference: [NVIDIA Nemotron model cards](https://huggingface.co/nvidia).

- **A:** This makes every step pay for reasoning and changes the agent the team wanted to keep.
- **C:** Memory stores and retrieves context; it does not generate a plan for a new request.
- **D:** This replaces the existing agent, which the team wanted to keep unchanged.

### Q30
- domain: D5
- subtopic: D5.4
- objective: 5.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A reporting agent's planner decomposes "produce the weekly sales report" into 45 steps, such as "decide the column order", "write the heading" and "choose a date format", each run as a separate LLM call. The report takes 3 minutes, and small errors in early steps propagate into later ones. Which decomposition change helps MOST?

A. Replan after each of the 45 steps, so that an error made in an early step can be detected and corrected by the later steps of the plan
B. Increase the number of steps so each one is simpler and less error-prone
C. Decompose only to subtasks that map to a tool call or a checkable output, merge the formatting steps, and cap the plan length
D. Run the 45 steps in parallel to cut latency

#### Explanation
Over-decomposition turns cheap in-context work into many sequential LLM calls, and every call adds latency and another chance for error. The right grain is a subtask with a clear tool action or verifiable result; trivially sequential text work belongs in one generation.

- **A:** Replanning 45 times adds even more calls and latency.
- **B:** More steps worsen both latency and error compounding.
- **D:** The steps depend on each other (headings, order, formats), so they cannot safely run in parallel.

### Q31
- domain: D5
- subtopic: D5.4
- objective: 5.3
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A long-running procurement agent executes a multi-step sourcing plan over several days. Replanning costs a large reasoning-model call, so the team wants explicit triggers. All of the following are appropriate replanning triggers EXCEPT:

A. The requester changes the goal mid-execution, for example lowering the budget by 30%
B. Actual spend or elapsed time for the plan exceeds its projection by more than an agreed margin
C. A subtask exhausts its retry budget and its method has no remaining alternative
D. A step completes and its expected postconditions hold

#### Explanation
Replanning should fire when the plan's assumptions stop holding: a changed goal, a blown budget, or a subtask that cannot be completed as planned. A step that succeeds with its expected effects confirms the plan, so replanning then only adds cost.

- **A:** A new goal invalidates the current plan.
- **B:** Budget or schedule overrun means the plan's cost assumptions were wrong.
- **C:** An unrecoverable subtask means the plan cannot be completed as written.

### Q32
- domain: D5
- subtopic: D5.4
- objective: 5.3
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A bank's account-opening agent must always complete identity verification before a sanctions check, and the sanctions check before opening the account, as required by regulators. With free-form LLM planning, about 2% of plans reorder or skip steps. Auditors want plans whose structure is predictable. Which planning approach fits BEST?

A. An HTN-style library of approved methods encoding the mandatory order, with the LLM picking methods and filling parameters
B. Free-form LLM planning with a stronger system prompt that lists the required order and warns that skipping any step is a regulatory violation
C. Tree-of-Thoughts over candidate plans, keeping the one the LLM rates most compliant
D. A ReAct loop that decides each next step from the latest observation

#### Explanation
When the ordering is a hard constraint, it should be encoded in the plan structure, not left to the model. HTN methods fix how a compound task decomposes, so every plan follows the approved sequence; the LLM still adds flexibility by choosing among valid methods and filling in details.

- **B:** Prompt instructions reduce but cannot eliminate reordering; 2% becomes some smaller, non-zero rate.
- **C:** Self-rated compliance is not a guarantee, and search adds cost.
- **D:** Step-by-step choices give even less structural control over ordering.

### Q33
- domain: D5
- subtopic: D5.5
- objective: 5.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A Toolkit developer expects the ReAct scratchpad to remember a customer across new sessions. Which distinction must be made?

A. The NIM artifact cache already stores authenticated customer histories
B. Persistent memory is separate from the per-run scratchpad
C. Increasing parser retries persists the scratchpad
D. Triton sequence IDs automatically restore historical conversations across application restarts

#### Explanation
Toolkit separates the current agent execution state from memory integration. Design persistent memory identity, lifetime, and retrieval independently of the scratchpad.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html).

- **A:** Artifact files are not application memory.
- **C:** Parsing retries do not establish persistence.
- **D:** Sequence scheduling does not provide a durable business memory store.

### Q34
- domain: D5
- subtopic: D5.5
- objective: 5.1
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A wealth-management assistant injects all long-term memories about a client into every prompt. For long-standing clients that is about 60 entries (roughly 9,000 tokens). Answer accuracy for these clients is lower than for new clients, and the model often misses the one relevant memory buried in the middle. Which change is MOST effective?

A. Move to a model with a longer context window so that all 60 memories fit comfortably with room to spare
B. Put all memories at the end of the prompt instead of the beginning
C. Summarise all 60 memories into one paragraph and inject that on every call
D. Retrieve a small top-k of memories relevant to the current request into a delimited section

#### Explanation
Working memory (the context window) is limited in capacity and attention. Loading everything adds distractors and triggers lost-in-the-middle effects. Selective retrieval keeps the context small and focused on what the current request needs.

- **A:** A bigger window does not stop distraction or mid-context recall loss, and it costs more per call.
- **B:** Moving everything together changes which memories get the best positions, but the relevant one is still competing with 59 others.
- **C:** A single summary drops the specific details that some requests need.

### Q35
- domain: D5
- subtopic: D5.6
- objective: 5.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A finance-operations agent eventually worked out a reliable 9-step way to reconcile a particular bank's statement format, including a tricky currency-rounding step. The team wants the agent to reuse this method on future reconciliations for that bank, and to be able to review and roll it back. Where should this knowledge live?

A. As an episodic record of the successful run, including every step taken, retrieved whenever a similar reconciliation for that bank starts
B. As a semantic fact on the bank's profile: "statement format requires rounding"
C. As a versioned, tested skill in a skill library, indexed by when it applies and promoted after verification
D. In the model weights, through a fine-tune on the successful trajectory

#### Explanation
"How to do X" is procedural memory. Storing it as a versioned, tested, retrievable skill makes it reusable, reviewable and reversible, and gating promotion on verification keeps a lucky run from becoming the standard method.

- **A:** An episode records what happened once; the agent would have to re-derive the procedure each time.
- **B:** A single fact loses the step sequence and the rounding detail.
- **D:** Fine-tuning is slow, hard to review, and cannot be rolled back per bank.

### Q36
- domain: D5
- subtopic: D5.6
- objective: 5.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: C, E

An account-management agent needs a storage design for its memory types. Customers' facts change over time (new contacts, new contract tiers), and account managers often ask both "who is the current billing contact?" and "who was it last March?". Which TWO mappings are MOST appropriate? (Choose two.)

A. Procedural memory in a vector store of raw conversation transcripts
B. Semantic memory in the inference server's KV cache, reused across sessions
C. Semantic memory as entity and relationship facts with validity intervals (valid-from and valid-to), for example in a temporal knowledge graph or profile store
D. Episodic memory stored as one row per customer that is overwritten after each interaction
E. Episodic memory as an append-only log of time-stamped interaction events with embeddings and metadata for filtering

#### Explanation
Semantic facts that change need versioned, time-bounded storage so both "current" and "as of" questions work. Episodic memory needs an append-only, time-stamped event log that can be searched by content and filtered by time.

- **A:** Procedures are distilled skills or instructions; raw transcripts neither store nor expose them.
- **B:** A KV cache is a transient inference optimisation that is evicted under memory pressure, not a queryable store.
- **D:** Overwriting destroys the event history that episodic memory exists to keep.

### Q37
- domain: D5
- subtopic: D5.7
- objective: 5.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Toolkit automatic memory wrapper should store user statements but avoid persisting speculative assistant responses. Which configuration intent is correct?

A. Save user messages; do not save AI messages
B. Disable retrieval and rely on the NIM KV cache
C. Set the NIM profile to a memory-provider name
D. Raise the ReAct max_tool_calls to persist more turns

#### Explanation
The automatic memory wrapper exposes separate message-saving controls. They govern what is sent to memory, while provider storage and retention remain additional concerns.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **B:** KV caching is not durable semantic memory.
- **C:** Profile IDs cannot select application memory providers.
- **D:** A loop limit is not a memory-write policy.

### Q38
- domain: D5
- subtopic: D5.7
- objective: 5.1
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A consumer assistant extracts and writes long-term memories synchronously after each user turn, before sending its reply. This adds about 1.2 s to every response and breaks the latency SLO. Memories are only needed on later turns and sessions. What is the BEST change?

A. Write memories only at the end of each session, extracting from every turn of the conversation in one large batch job
B. Move memory extraction and writes to a background task after the reply is sent, using idempotent upserts, while retrieval stays on the request path
C. Stop writing memories and rely on the context window
D. Use a larger model for extraction so it finishes faster

#### Explanation
Nothing in the current reply depends on the write, so the write does not belong on the critical path. Asynchronous extraction removes the latency, and idempotent upserts make retries and duplicate events safe. Retrieval must stay synchronous because the reply depends on it.

- **A:** Sessions often end without a clean close, so end-of-session batches risk losing memories and create large, slow extraction jobs.
- **C:** Dropping memory gives up the cross-session benefit.
- **D:** Larger models are slower, not faster.

### Q39
- domain: D5
- subtopic: D5.7
- objective: 5.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A B2B account agent compresses old interactions into monthly summaries, then yearly summaries of those. Account managers report that exact commitments ("12.5% discount until 30 June", "free onboarding for 20 seats") are missing from the yearly summaries, and they cannot trace where a summary claim came from. Which TWO changes fix this BEST? (Choose two.)

A. Extract commitments such as amounts, dates and obligations as separate structured memory entries instead of relying on summaries to keep them
B. Increase the compression ratio so yearly summaries are shorter and easier to read
C. Delete raw interactions once a monthly summary exists, to save storage
D. Store links from every summary back to the source interactions it was built from
E. Generate summaries at a higher temperature so they include more varied details

#### Explanation
Recursive summarisation loses specifics at each level. Critical facts need their own structured entries so they never depend on a summariser keeping them, and summaries need provenance links so any claim can be traced back to its source.

- **B:** More compression loses even more detail.
- **C:** Deleting sources removes the only place the exact commitments survive and makes provenance impossible.
- **E:** Higher temperature adds randomness, not fidelity.

### Q40
- domain: D5
- subtopic: D5.8
- objective: 5.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A companion app scores memories as normalised recency + importance + relevance. Recency decays from the memory's last access time, as in the Generative Agents design. A two-year-old memory about the user's former job was retrieved once by chance, and now it appears in nearly every conversation, even though the user changed careers. What is the MOST likely cause?

A. The importance scores are not normalised
B. The embedding model rates the old memory as highly relevant to every query
C. Each retrieval refreshes the last-access time, which restores recency and makes the next retrieval likelier (a feedback loop)
D. The recency decay rate is too fast, so newer memories fade before they can compete with the older memory about the former job

#### Explanation
When recency is measured from last access, every retrieval resets the clock. A memory that gets retrieved once climbs the ranking and keeps being retrieved, whether or not it is still relevant. Fixes include decaying from event time for factual memories, limiting how much access refreshes recency, and adding a relevance floor.

- **A:** The stem says the components are normalised, and the problem began after a single retrieval, not from scale imbalance.
- **B:** A memory about a former job would not be highly similar to every query; the loop comes from the recency term.
- **D:** A faster decay would make the old memory fade too, unless something keeps refreshing it.

### Q41
- domain: D5
- subtopic: D5.8
- objective: 5.1
- type: single
- difficulty: hard
- focus: foundation
- answer: A

A travel assistant has two memories for the same user: "prefers a window seat" (said about a 1-hour domestic flight) and "prefers an aisle seat" (said about an overnight long-haul flight). A new memory rule marks the older one as superseded whenever two memories about the same attribute disagree, so the window-seat preference is now never used. What is the BEST resolution?

A. Treat the two as context-specific preferences, store each with its qualifying context (short-haul or long-haul), and retrieve according to the current trip
B. Keep the supersede rule, because the most recently stated preference always reflects the user's current wishes for every flight
C. Keep both memories unqualified and let the model choose at random
D. Ask the user to choose one global seat preference and delete the other

#### Explanation
Not every disagreement is an update. These are both true, each in its own context. Adding the context as a qualifier turns an apparent conflict into two compatible facts, and retrieval can then use the current trip's characteristics.

- **B:** Superseding throws away a still-valid preference for short flights.
- **C:** Random choice ignores information the agent already has.
- **D:** Forcing one global preference discards a real distinction the user expressed.

### Q42
- domain: D5
- subtopic: D5.9
- objective: 5.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A team shipped a NeMo Agent Toolkit workflow as a multi-user web service. The `add_memory` and `get_memory` tools are configured with `user_id: service_user`, which worked in single-user testing. In production, users see other users' preferences in their answers. What is the BEST fix?

A. Add a system-prompt instruction telling the agent to include the user's name in every memory it saves and reads
B. Resolve the user ID for each memory operation from the authenticated request, so each user has a namespace
C. Give each chat session a new `conversation_id` so that memories written in different chats are kept separate from each other
D. Encrypt the memory backend at rest

#### Explanation
A fixed `user_id` is meant for a single-user or service identity. In a multi-user service it puts everyone in one namespace. Current toolkit docs describe resolving a per-user ID from the authenticated user (for example through a trusted resolver callable) for multi-user applications, so the boundary is enforced by identity, not by the model.

NVIDIA implementation reference: [Toolkit memory](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html).

- **A:** A prompt instruction leaves isolation to the LLM, and all memories still share one namespace.
- **C:** Conversation IDs separate conversations within a user; they do not separate users who share one `user_id`.
- **D:** Encryption at rest does not change who can read the data through the service.

### Q43
- domain: D5
- subtopic: D5.9
- objective: 5.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A Toolkit memory integration binds one constant user ID in shared configuration. Multiple authenticated users see each other’s preferences. What integration boundary needs correction?

A. Partition only the NIM model cache by GPU
B. Use a separate temperature per user
C. Add the desired tenant to the generated search text only
D. Trusted per-request identity in each memory operation

#### Explanation
Toolkit memory calls must use the correct authenticated scope. A shared inference endpoint is compatible with isolated memory only when the application/provider enforces identity.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html).

- **A:** Model artifact caching does not authorize memory reads.
- **B:** Sampling does not enforce storage isolation.
- **C:** Model-generated text is not trusted identity.

### Q44
- domain: D5
- subtopic: D5.9
- objective: 5.4
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, C

A banking assistant added a semantic response cache in front of the LLM: if a new query is similar enough to a cached one, the cached answer is returned. Answers are often personalised with the user's long-term memories ("Your usual transfer to your landlord is..."). A customer received another customer's personalised answer. Which TWO changes are MOST appropriate? (Choose two.)

A. Raise the similarity threshold for cache hits from 0.90 to 0.97
B. Include the tenant and user identity in the cache key, so hits can only come from the same user's entries
C. Do not store answers that were personalised with memory in the shared cache, and only cache generic, non-personal answers across users
D. Encrypt the cache entries at rest
E. Shorten the cache TTL from 24 hours to 1 hour

#### Explanation
A cache is another memory, and it needs the same isolation as the memory store. Scoping cache keys by identity and keeping personalised outputs out of the shared cache close the leak structurally.

- **A:** Similar queries from different users ("what's my usual transfer?") can match almost exactly, so a higher threshold still leaks.
- **D:** Encryption does not stop the service from returning the wrong user's entry.
- **E:** A shorter TTL narrows the window but does not stop cross-user hits within it.

### Q45
- domain: D5
- subtopic: D5.10
- objective: 5.5
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A web-navigation agent uses Reflexion across tasks. Every failed trial adds a reflection to one global list, and the whole list is prepended to each new task. After three months the list has 800 reflections, prompts are 20,000 tokens longer, and success rates on new tasks have dropped. What is the BEST change?

A. Summarise all 800 reflections into a single paragraph of general guidance and prepend that paragraph to every new task instead
B. Store reflections with the task type and conditions they came from, retrieve only the few most relevant ones for the current task, and merge or expire redundant ones
C. Delete all reflections and restart from an empty memory each month
D. Prepend the reflections in reverse chronological order so the newest are read first

#### Explanation
Reflexion works with a small, bounded set of relevant lessons. An ever-growing global list adds cost and irrelevant or conflicting advice. Scoping each reflection to where it applies and retrieving only the relevant ones restores the benefit, while merging and expiry keep the store clean.

- **A:** A single summary loses the specific, actionable detail that makes reflections useful.
- **C:** Periodic wipes throw away valid lessons along with the noise.
- **D:** Reordering does not reduce the length or the irrelevance of the list.

### Q46
- domain: D5
- subtopic: D5.10
- objective: 5.5
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, E

A procurement agent writes a reflection after each failed task, to be retrieved in later tasks. The team is defining what a good reflection entry must contain. Which TWO properties matter MOST? (Choose two.)

A. A specific, actionable cause and fix, for example "When the supplier API returns 429, wait for the Retry-After interval before re-calling"
B. The full trajectory of the failed task, so nothing is lost
C. A general reminder such as "be more careful with API calls"
D. The final answer the agent gave in the failed task
E. The scope in which the lesson applies, such as the tool, error type or task type, so it is retrieved only when relevant

#### Explanation
Reflections are useful when they change behaviour next time: they must state what went wrong and what to do instead, and carry enough scope to be retrieved in the right situations and not elsewhere.

- **B:** Full trajectories belong in logs; storing them as reflections bloats retrieval and hides the lesson.
- **C:** Vague advice does not change what the agent does.
- **D:** The failed answer is not a lesson and can mislead if reused.

### Q47
- domain: D5
- subtopic: D5.11
- objective: 5.3
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A facilities agent asks the model to state its confidence (0–100%) for each interpretation and acts without asking when confidence is 80% or higher. An audit of 500 actions shows that when the model stated 90%, its interpretation was correct only 62% of the time. What is the BEST fix?

A. Raise the threshold to 95% stated confidence, so only the interpretations the model is most certain about run without asking
B. Add "be honest about your confidence" to the system prompt
C. Act on a calibrated signal (sample agreement or token probabilities) with a threshold set from labelled outcomes
D. Always ask a clarifying question, regardless of confidence

#### Explanation
Verbalised confidence is often poorly calibrated, so a threshold on it does not mean what it says. A calibrated signal, tuned on labelled outcomes and weighted by the cost of a wrong action, makes "act versus ask" decisions reliable.

- **A:** A higher threshold on an uncalibrated number still does not correspond to real accuracy.
- **B:** Prompting does not calibrate the model.
- **D:** Asking every time adds friction on the many requests that are clear.

### Q48
- domain: D5
- subtopic: D5.11
- objective: 5.3
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, D

A finance-operations agent can draft journal entries (reviewed before posting and easy to discard) and release vendor payments (irreversible once sent). The team is designing its act-versus-ask policy. Which TWO policies are MOST appropriate? (Choose two.)

A. Use the same confidence threshold for all actions, so behaviour is consistent
B. Require a higher confidence threshold, or always confirm, for payment releases compared with drafting journal entries
C. Never ask clarifying questions, because users find them annoying
D. Ask when the expected cost of acting wrongly (probability of error times the cost of the error) exceeds the cost of asking
E. Ask a clarifying question before every action

#### Explanation
The right threshold depends on what a mistake costs. Irreversible payments justify more caution than reversible drafts, and the expected-cost comparison makes that trade-off explicit for each action.

- **A:** One threshold is either too cautious for drafts or too loose for payments.
- **C:** Never asking is dangerous for irreversible actions.
- **E:** Asking every time creates friction and approval fatigue on low-risk actions.

### Q49
- domain: D5
- subtopic: D5.12
- objective: 5.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A Toolkit ReWOO plan references earlier evidence variables in later tool inputs. The execution layer sends unresolved variable strings directly to business APIs. Which layer should resolve them?

A. The NIM model artifact downloader
B. The ReWOO worker’s evidence-resolution logic
C. The vector database’s approximate-neighbor index
D. The final solver after all API calls fail

#### Explanation
Toolkit ReWOO separates planning, evidence execution, and synthesis. Dependent inputs need actual earlier results before their functions are called.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **A:** Artifact retrieval does not resolve workflow variables.
- **C:** Search indexing does not schedule tool dependencies.
- **D:** The solver cannot retroactively supply correct arguments to completed calls.

### Q50
- domain: D5
- subtopic: D5.12
- objective: 5.3
- type: single
- difficulty: hard
- focus: foundation
- answer: D

In an LLMCompiler-style agent, the planner emitted a task "email the variance summary to finance" whose arguments reference the output of "compute variance" as a placeholder, but it did not list "compute variance" as a dependency. The executor ran both tasks at once, and finance received an email with the literal placeholder text instead of numbers. What is the BEST preventive fix?

A. Run all tasks strictly in the order they appear in the plan, so that no task can start before every task listed above it has finished
B. Tell the planner in its prompt to list dependencies more carefully
C. Add a retry that re-sends the email if it contains a placeholder
D. Validate the plan before dispatch: every placeholder must reference a declared dependency, and the graph must be acyclic

#### Explanation
The dependency graph is the contract that makes parallel dispatch safe, so it has to be checked mechanically. Checking that every referenced output is a declared dependency (and that the graph is a valid DAG) catches the planner's mistake before any side effect happens.

- **A:** Forcing sequential execution gives up the parallelism that is the reason to use LLMCompiler.
- **B:** A prompt tweak lowers the error rate but does not guarantee it; the email is irreversible.
- **C:** The first bad email has already gone out; a retry after the fact does not prevent the side effect.

