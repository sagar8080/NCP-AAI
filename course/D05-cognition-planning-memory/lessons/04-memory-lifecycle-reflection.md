---
id: D05-L04
title: "Memory Lifecycle: Write Policies, Retrieval Scoring, Conflicts and Reflexion"
subtopics: [D5.7, D5.8, D5.10]
minutes: 40
---
# Memory Lifecycle: Write Policies, Retrieval Scoring, Conflicts and Reflexion

> After this lesson you can design what an agent writes to memory and when, rank memories by recency × relevance × importance, resolve memories that disagree, and turn failures into reusable lessons without poisoning the store.

## Scope and prerequisites

**Prerequisites:** Memory types, provenance and retrieval. Preparatory readings: [D05-L03 · Agent Memory Architecture: Working, Episodic, Semantic, Procedural and Isolation](03-memory-architecture.md).

**Official study-guide objective references:** 1.4, 5.1, 5.5. **Local course tags:** D5.7, D5.8, D5.10. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Write policies: what to store
2. Decay, forgetting and dedupe
3. Retrieval: recency × relevance × importance
4. Conflict resolution when memories disagree
5. Reflection and learning from failures (Reflexion)

## Problem and design context

Lesson 3 decided *where* memory lives. This lesson decides *what goes in and what comes out*. A memory store with no write policy fills with chit-chat and duplicates until retrieval returns noise; one with no forgetting keeps a user's old address forever and confidently uses it; one with naive similarity retrieval surfaces a trivial remark from two years ago over yesterday's critical correction. Reflection, meanwhile, is the cheapest form of "learning" an agent has: no fine-tuning, just a well-scoped note that says "last time, this failed because…". Done badly, it stores wrong lessons and repeats them. The exam probes each of these policies with scenarios.

## Write policies: what to store

Writing everything is the default in naive implementations and the source of most memory problems. A write policy answers four questions:

1. **Is it worth remembering? (salience)** Good candidates: explicit "remember that…", stable preferences and constraints, corrections of the agent, decisions and outcomes of tasks, facts that will be needed again. Poor candidates: greetings, transient states ("I'm on the train"), raw tool output, the agent's own reasoning traces, secrets.
2. **In what form? (extraction/summarisation)** Store distilled statements ("User prefers aisle seats") rather than transcripts. Summarise episodes into a compact record with timestamp and outcome. Keep a pointer to the raw source for provenance.
3. **How important is it? (importance scoring)** Score at write time, e.g. an LLM rating 1–10 ("how poignant or consequential is this for future interactions?", as in the Generative Agents paper), or rules (explicit user instruction = high; inferred preference = medium; small talk = low). Importance feeds both retrieval and forgetting.
4. **Is it new? (dedupe and update)** Before inserting, search for near-duplicates. Mem0's pipeline, for example, extracts candidate facts and then chooses an operation per fact against similar existing memories: **ADD** (new), **UPDATE** (refine existing), **DELETE** (contradicted), or **NOOP** (already known).

**When to write** also matters. *Hot-path* writes (synchronously, before responding) make the memory available immediately but add latency to every turn. *Background* writes (after the response, or in a batch job) keep latency flat and allow more expensive consolidation, at the cost of a short window where the memory is not yet available. Most production systems write the raw episode synchronously (cheap append) and do extraction, dedupe and consolidation in the background.

## Decay, forgetting and dedupe

Memory that only grows degrades retrieval quality and cost. Forgetting mechanisms:

* **TTL / retention**: episodic records expire after N days unless promoted. Also a compliance tool (D9.5).
* **Time decay**: a score multiplier such as `0.5 ** (age / half_life)` that shrinks old, unused memories. Reset or slow the decay when a memory is accessed (use reinforces it).
* **Importance-weighted eviction**: when capacity is reached, evict lowest `importance × decay` first; never evict pinned or explicitly requested memories.
* **Consolidation**: many similar episodes → one semantic fact; delete or archive the episodes.
* **Invalidation**: a contradicted fact is marked superseded (with `valid_to`), not silently kept active.

Dedupe works at two levels: **exact** (hash of normalised text) and **near-duplicate** (embedding cosine above a threshold, e.g. 0.9 for a given embedder, tuned on your data). On a duplicate, *merge*: keep one record, bump its importance or access count, update `last_seen`, union the tags and sources. Dedupe must be scoped to the same user: two users with the same preference are not duplicates.

## Retrieval: recency × relevance × importance

Pure similarity search answers "what is most like this query?", which is not the same as "what does the agent most need to recall?". The Generative Agents architecture (Park et al., 2023) combines three signals:

* **Relevance**: cosine similarity between the query embedding and the memory embedding.
* **Recency**: exponential decay over time since the memory was last accessed.
* **Importance**: the write-time score.

Each is normalised to [0, 1] and combined as a weighted sum: `score = w_rel·relevance + w_rec·recency + w_imp·importance`. Weights are a product decision. A support agent may weight recency heavily (the latest ticket matters most); a personal assistant may weight importance (allergies outrank last week's lunch).

Two practical refinements:

* **Filter first, then score.** Namespace (user/tenant), memory kind (episodic vs semantic), and validity (not superseded, not expired) are hard filters; only then apply the soft score. Scoring can never compensate for a missing isolation filter.
* **Normalise carefully.** Min-max normalisation over the candidate set makes scores relative; with a single candidate, everything becomes 0 or 1. Clamp to [0, 1] with absolute scales (cosine is already bounded; importance/10; decay is bounded) when candidate sets are small.

```text
            candidates (same user, active, kind ok)
                         |
     +-------------------+-------------------+
     | relevance (cos)   | recency (decay)   | importance (write-time)
     +-------------------+-------------------+
                         v
         score = 0.5*rel + 0.3*rec + 0.2*imp  -> top-k -> context
                         |
          update last_accessed (reinforces recency)
```

## Conflict resolution when memories disagree

Users move, change jobs, and change their minds. Retrieval will then return "lives in Austin" (March) and "moved to Denver" (August). Strategies, usually combined:

| Strategy | Rule | Good for |
|---|---|---|
| Temporal precedence | Newest assertion wins; older one marked superseded | Changing preferences, addresses |
| Validity intervals (bi-temporal) | Store `valid_from`/`valid_to` (and when learned); answer "as of" a date | Facts whose history matters (Zep's temporal knowledge graph invalidates edges instead of deleting) |
| Source trust / provenance | Explicit user statement > system of record > agent inference > content from a web page or tool output | Mixed-source memory; defence against memory poisoning |
| Specificity | Specific beats general ("vegetarian except fish on Fridays" over "vegetarian") | Refinements |
| Ask the user | When conflict is material and precedence is unclear | High-impact actions |
| Keep both, flag | Present both with timestamps to the LLM, labelled as conflicting | Low-risk contexts |

The worst option is the default one: retrieve both, give them to the LLM unlabelled, and let it pick. Resolve at *write time* where possible (UPDATE/DELETE on contradiction) and again at *read time* (drop superseded, prefer newer/higher-trust).

**Memory poisoning.** Anything written to memory from untrusted content (a retrieved web page, an email the agent read, a tool result) can plant instructions or false facts that persist across sessions. Tag provenance on write, give such memories low trust, never store instructions from content as procedural memory, and do not allow content-sourced facts to override user-stated ones.

## Reflection and learning from failures (Reflexion)

Reflexion (Shinn et al., 2023) makes an agent improve across trials *without weight updates*:

1. **Actor** attempts the task (e.g. writes code, navigates an environment).
2. **Evaluator** produces a signal: unit tests pass/fail, environment reward, a heuristic (e.g. "same action repeated 3 times"), or an LLM judge.
3. **Self-reflection** model turns the failed trajectory plus signal into a short verbal lesson: "I assumed the list was sorted; the test with unsorted input failed. Sort first."
4. The reflection is stored in an **episodic memory buffer** (bounded; the paper keeps only the last few) and prepended to the next attempt.

```mermaid
flowchart LR
    T[Task] --> A[Actor]
    M[(Reflection memory)] --> A
    A --> TR[Trajectory]
    TR --> E{Evaluator}
    E -->|pass| D[Done]
    E -->|fail + signal| R[Self-reflection LLM]
    R -->|"lesson (1-3 sentences)"| M
    M -.->|bounded: keep last k| M
```

What decides whether reflection helps:

* **Quality of the evaluator signal.** Reflexion shines when failure is detectable externally (tests, validators, environment reward). With only self-assessment, models often "reflect" confidently in the wrong direction; intrinsic self-correction without external feedback is unreliable.
* **Specific, actionable lessons.** "Be more careful" is useless. "When `search_orders` returns >50 rows, filter by date first" is reusable.
* **Scope.** A lesson learned on one user's task should not automatically change behaviour for everyone. Keep reflections keyed by task type/tool, and **promote** a lesson to shared procedural memory (a prompt rule, a tool description fix) only after it is validated, ideally by an eval run (D3.6). ExpeL (Zhao et al., 2023) extends this idea: collect experiences across many tasks, extract insights, retrieve them for new tasks.
* **Bounded memory.** Keep the last *k* reflections per task, dedupe them, and let them decay; an ever-growing list of lessons becomes noise in the prompt.

Reflexion in D5 (a memory of lessons across attempts) differs from the D1 evaluator-optimizer loop (critique and revise within one attempt). They combine well: critique-revise inside a run, reflect-and-store between runs.

## Implementation walkthrough

A write path with salience, redaction, dedupe and supersession:

```python
def remember(store, user_id, text, kind, importance, key=None, source="user"):
    if importance < MIN_IMPORTANCE and source != "explicit":
        return None                                   # salience filter
    text = redact_pii(text)                           # before embedding (lesson 3)
    vec = embed(text, input_type="passage")
    dup = store.nearest(user_id=user_id, vec=vec, kind=kind)
    if dup and cosine(dup.vec, vec) >= DEDUPE_THRESHOLD:
        dup.importance = max(dup.importance, importance); dup.last_seen = now()
        return dup                                    # merge, no new row
    if key:                                           # semantic slot, e.g. "home_city"
        for old in store.active(user_id=user_id, key=key):
            old.superseded_by, old.valid_to = new_id(), now()   # newest wins, history kept
    return store.insert(user_id=user_id, text=text, vec=vec, kind=kind,
                        importance=importance, key=key, source=source, created=now())
```

Reflexion's between-trial loop:

```python
def solve_with_reflexion(task, actor, evaluate, reflect, memory, max_trials=3):
    for trial in range(max_trials):
        lessons = memory.lessons(task_type=task.type, k=3)       # bounded, scoped
        result = actor(task, lessons)
        ok, feedback = evaluate(result)                           # external signal
        if ok:
            return result
        memory.add_lesson(task.type, reflect(task, result, feedback))
    return None                                                   # escalate
```

Lab 2 implements the scored retrieval, decay, dedupe and supersession; its stretch goal adds a Reflexion lesson buffer.

## NVIDIA implementation

**NeMo Agent Toolkit memory lifecycle interfaces.** NAT's memory package separates the *editor* (`MemoryEditor`: `add_items`, `search`, `remove_items`) from reader/writer helpers and a `MemoryManager` abstraction whose methods name exactly the lifecycle policies in this lesson: `summarize()` (compact many items into a summary), `reflect()` (generate higher-level insights from existing items), `forget(criteria)` (remove items that are no longer relevant or have low importance) and `merge(criteria)` (merge similar or redundant items). These are interfaces; the policy is yours or the backend's.

**Automatic memory wrapper.** `_type: auto_memory_agent` turns memory into a guaranteed harness behaviour rather than something the LLM must remember to do. Its write/read policy is set with flags that default to `true`: `save_user_messages_to_memory`, `retrieve_memory_for_every_response`, `save_ai_messages_to_memory`. Backend-specific parameters pass through: `search_params` to the backend's `search()` (for Zep, `mode: basic|summary` and `top_k`) and `add_params` to `add_items()` (for Zep, `ignore_roles: ["assistant"]` keeps assistant messages out of the graph, a simple write policy that stops the agent from "remembering" its own possibly hallucinated statements as facts).

```yaml
workflow:
  _type: auto_memory_agent
  inner_agent_name: my_react_agent
  memory_name: zep_memory
  llm_name: nim_llm
  save_ai_messages_to_memory: true
  search_params: {mode: "summary", top_k: 5}
  add_params: {ignore_roles: ["assistant"]}
```

**Backends with built-in lifecycle logic.** Mem0 (`mem0_memory` in NAT) is designed around LLM-based fact extraction followed by ADD/UPDATE/DELETE/NOOP consolidation (as described in the Mem0 paper); Zep maintains a temporal knowledge graph where contradicted facts are invalidated with time bounds, which is the bi-temporal conflict strategy above. Choosing a backend is therefore partly choosing a write/conflict policy.

**Tool-based memory.** Alternatively, expose `add_memory` / `get_memory` / `delete_memory` tools and let the agent decide when to write. More selective, but the LLM may forget to write or retrieve; the docs list inconsistent capture as the reason the automatic wrapper exists.

**Reflection on NVIDIA models.** A Nemotron reasoning model (thinking on) is a good self-reflection/judge model, while the actor can run with thinking off; NAT's TTC editing strategies (`iterative_plan_refinement`, `llm_as_a_judge_editor`) implement within-run critique loops, complementary to cross-run Reflexion memory.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Store full transcripts | Audit needs, later re-extraction | As the only retrieval source; PII-sensitive | Cheap write; noisy retrieval |
| Extracted facts (LLM extraction) | Personal assistants, preference memory | Very high write volume on a tight budget | LLM call per write (do it in background) |
| Hot-path write | Memory must be usable in the next turn | Latency-critical chat | Adds write latency per turn |
| Background consolidation | Dedupe/summarise/merge at scale | Immediate recall needed | Delayed availability; batch cost |
| Pure similarity retrieval | Stateless RAG-like recall | Time-sensitive facts, importance varies | Cheapest |
| Recency × relevance × importance | Long-lived agents with evolving users | Few memories (overhead not needed) | Extra metadata; trivial compute |
| Newest-wins supersession | Preferences and attributes that change | History matters ("as of" queries) | Cheap |
| Bi-temporal validity (KG) | Audit/"as of" questions, evolving entities | Simple preference stores | Graph extraction on write |
| Reflexion memory | External pass/fail signal exists; repeated task types | No reliable evaluator; one-off tasks | Extra reflect call per failure; bounded prompt growth |

## Exam distinctions

* **"Store every message; retrieval will sort it out."** Unfiltered writes drown relevant memories and cost money and privacy. Write selectively, dedupe, and forget.
* **"Relevance alone is enough."** Similarity ignores time and importance; an old trivial match can outrank yesterday's correction.
* **"Newest always wins."** Usually for preferences, but provenance matters: a web page claim should not override what the user said, and "as of" questions need history (validity intervals).
* **"Delete contradicted facts."** Superseding with timestamps keeps auditability and answers historical questions; hard delete is for erasure requests.
* **"Reflexion updates model weights."** It stores *verbal* lessons in memory and prepends them to later attempts.
* **"Self-reflection works without feedback."** Reflexion relies on an evaluator signal; without external feedback, self-correction is unreliable.
* **"Keep all reflections forever and apply them globally."** Bound and scope them; promote to shared procedural memory only after validation.
* **"Store the agent's own responses as facts."** Assistant outputs can be hallucinated; excluding the assistant role from fact extraction (e.g. Zep's `ignore_roles`) is a common write policy.

## Technical self-assessment

1. A travel assistant retrieves "User is vegetarian" (importance 9, 14 months old) and "User had pizza for lunch" (importance 2, yesterday) for "book dinner". With pure similarity both tie. Which weighting fixes this and why is a filter not enough?
<details><summary>Answer</summary>
Add importance (and possibly key-based semantic lookup for dietary constraints) to the score, e.g. `0.5·rel + 0.2·rec + 0.3·imp`, so the durable high-importance constraint outranks a recent trivial event. A filter cannot express "matters more"; it only removes ineligible items. Better still, store diet as a profile key for exact lookup.
</details>

2. Memory holds "works at Acme" (user-stated, Jan) and "works at Globex" (extracted from an email the agent summarised, Jun). Which wins?
<details><summary>Answer</summary>
Not automatically the newer one: its source (email content) is lower-trust than a user statement, and it may be about someone else or planted. Mark it as conflicting with provenance, prefer the user-stated fact for actions, and confirm with the user when it matters. Then supersede with validity intervals once confirmed.
</details>

3. A coding agent fails the same test on three runs; each run writes a reflection "be more careful with edge cases". What two changes make Reflexion effective here?
<details><summary>Answer</summary>
(1) Feed the evaluator's concrete signal (failing test name, input, expected vs actual) into the reflection prompt so the lesson is specific and actionable. (2) Dedupe/bound the lesson buffer (and scope it to the task) so repeated vague lessons do not crowd the prompt; escalate after max trials.
</details>

## Applied exam analysis

**Existing course bank Q37 · D5.7.** A Toolkit automatic memory wrapper should store user statements but avoid persisting speculative assistant responses. Which configuration intent is correct?

- **A.** Save user messages; do not save AI messages
- **B.** Disable retrieval and rely on the NIM KV cache
- **C.** Set the NIM profile to a memory-provider name
- **D.** Raise the ReAct max_tool_calls to persist more turns

**Answer: A.** The automatic memory wrapper exposes separate message-saving controls. They govern what is sent to memory, while provider storage and retention remain additional concerns.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/index.html).

- **B:** KV caching is not durable semantic memory.
- **C:** Profile IDs cannot select application memory providers.
- **D:** A loop limit is not a memory-write policy.

## References

* Park et al., *Generative Agents: Interactive Simulacra of Human Behavior* — https://arxiv.org/abs/2304.03442
* Shinn et al., *Reflexion: Language Agents with Verbal Reinforcement Learning* — https://arxiv.org/abs/2303.11366
* Zhao et al., *ExpeL: LLM Agents Are Experiential Learners* — https://arxiv.org/abs/2308.10144
* Huang et al., *Large Language Models Cannot Self-Correct Reasoning Yet* — https://arxiv.org/abs/2310.01798
* Chhikara et al., *Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory* — https://arxiv.org/abs/2504.19413
* Rasmussen et al., *Zep: A Temporal Knowledge Graph Architecture for Agent Memory* — https://arxiv.org/abs/2501.13956
* NeMo Agent Toolkit, Automatic Memory Wrapper Agent — https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/auto-memory-wrapper/auto-memory-wrapper.html
* NeMo Agent Toolkit memory interfaces (source) — https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/packages/nvidia_nat_core/src/nat/memory/interfaces.py
* NeMo Agent Toolkit, Memory — https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html
