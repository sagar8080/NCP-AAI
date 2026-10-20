---
id: D05-L03
title: "Agent Memory Architecture: Working, Episodic, Semantic, Procedural and Isolation"
subtopics: [D5.5, D5.6, D5.9]
minutes: 40
---
# Agent Memory Architecture: Working, Episodic, Semantic, Procedural and Isolation

> After this lesson you can decide what belongs in the context window versus a long-term store, map each memory type to a storage technology, and design memory so one user's data can never reach another user's prompt.

## Scope and prerequisites

**Prerequisites:** Context windows, durable state and authorization. Preparatory readings: [D02-L04 · The Tool Boundary: API Wrapping, Sandboxed Execution and Context Compaction](../../D02-agent-development/lessons/04-context-sandboxing-and-api-wrapping.md); [D01-L05 · Graph Orchestration, Checkpoints and Long-Running Agents](../../D01-agent-architecture/lessons/05-graph-orchestration-and-durable-agents.md).

**Official study-guide objective references:** 1.4, 5.1, 5.4. **Local course tags:** D5.5, D5.6, D5.9. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Short-term (working) memory
2. Long-term memory
3. Episodic, semantic, procedural
4. Mapping memory types to storage
5. Multi-user isolation
6. PII in memory

## Problem and design context

An LLM is stateless. Everything an agent "remembers" is either inside the current prompt or was fetched into it by code you wrote. That makes memory an architecture problem, not a model feature: which facts are kept verbatim, which are summarised, which are stored for next week, where they live, and who is allowed to read them. Wrong answers here show up as the classic production failures: agents that forget the user's constraint from ten turns ago, agents whose token bill grows with every turn, and, worst, agents that leak one customer's details into another customer's conversation. The exam tests the taxonomy (short-term vs long-term; episodic vs semantic vs procedural), the storage mapping, and isolation/PII design.

## Short-term (working) memory

Short-term memory is **what is in the context window for this call**: system prompt, recent messages, tool results, the current plan or scratchpad, and anything retrieved from long-term memory. In graph frameworks it is the **thread/session state**, persisted between steps by a checkpointer so a run can resume, but scoped to one conversation.

Its constraints:

* **Finite window** and **cost per turn**: the whole history is re-sent on every call, so a 40-turn conversation re-pays for turn 1 forty times (prefix caching on the server softens the compute, not the context limit).
* **Attention quality degrades with length**: models use information in the middle of long contexts less reliably than at the beginning or end ("lost in the middle").
* **Volatile**: it ends with the session unless something writes it elsewhere.

Management strategies (D2.9 covers mechanics):

| Strategy | Mechanism | Loses |
|---|---|---|
| Sliding window | Keep last N messages / tokens | Early constraints and facts |
| Summary buffer | Summarise older turns into a running summary, keep recent turns verbatim | Detail and exact wording |
| Pinned facts | Keep critical items (user goal, constraints, IDs) in a fixed slot | Needs extraction logic |
| Tool-output compaction | Store large tool outputs out-of-band, keep a reference + extract | Raw data, until re-fetched |
| Retrieval | Pull only relevant items from long-term memory each turn | Anything the retriever misses |

A good pattern is "pinned facts + summary + last K turns + retrieved memories", assembled per call within a fixed token budget.

## Long-term memory

Long-term memory **persists across sessions** in an external store and is brought into short-term memory by retrieval. It is only useful if two policies exist: a **write policy** (what gets stored, lesson 4) and a **read policy** (what gets retrieved, lesson 4). The MemGPT paper made the OS analogy explicit: the context window is RAM, external storage is disk, and the agent (or the harness) pages information in and out.

## Episodic, semantic, procedural

The cognitive-science taxonomy, applied to agents in the CoALA framework (Sumers et al., 2023):

* **Episodic memory — "what happened."** Specific, time-stamped experiences: past conversations, past task trajectories (what the agent tried, which tool failed, what worked), user interactions. Answers "what did we do last time?"
* **Semantic memory — "what is true."** Facts and knowledge abstracted from episodes or ingested from sources: user profile and preferences ("prefers vegetarian restaurants"), entity facts ("Acme's contract renews in March"), domain knowledge. Answers "what do I know about X?"
* **Procedural memory — "how to do it."** Skills and rules: the system prompt, tool definitions and code, few-shot examples, learned rules ("for this API, always paginate"), workflow graphs, and ultimately the model weights themselves.

Episodes are often *consolidated* into semantic facts: three conversations where the user rejected morning flights become the fact "prefers afternoon flights". Reflections on failures become procedural rules (lesson 4).

## Mapping memory types to storage

| Memory type | Typical content | Storage that fits | Retrieval key |
|---|---|---|---|
| Working / short-term | Current messages, plan, scratchpad | In-process state; checkpointer (Redis, Postgres, SQLite) keyed by thread ID | Thread/session ID |
| Episodic | Conversation turns, trajectories, events with timestamps | Append-only event log / document store + vector index over summaries; time-series friendly | Similarity + recency (+ user, time range) |
| Semantic (facts, profile) | Preferences, entity attributes | Key-value / relational profile table; knowledge graph for entities and relations (temporal edges for "valid from/to"); vector store for fuzzy facts | Entity/key lookup, similarity, graph traversal |
| Semantic (domain knowledge) | Docs, manuals, policies | RAG corpus: vector + keyword index (D6) | Similarity, hybrid search |
| Procedural | Prompts, tools, few-shot examples, rules, skills | Versioned prompt/config repo, tool registry, a small "rules" store retrieved per task; weights (via fine-tuning) | Task type, tool name |

Two design notes. First, **structured facts want structured storage.** A user's dietary restriction stored only as a vector chunk can be missed by similarity search; stored as `profile.diet = "vegetarian"` it is a deterministic lookup. Second, **procedural memory changes behaviour globally**, so changes to it deserve review, versioning and evaluation, just like code (D4.10). Letting an agent silently rewrite its own system prompt from one user's feedback is a poisoning vector.

```text
                +------------------------- context window (short-term) -------------------------+
 user turn ---> | system prompt (procedural) | pinned facts | summary | last K turns | retrieved |
                +-------------------------------------------------------------------------------+
                       ^ versioned repo          ^ profile KV     ^ episodic log        ^ vector / KG
                       |                         |  (semantic)     |  (+ vector index)    |
                 procedural store          semantic store       episodic store     RAG corpus
                 (per agent version)       (per user)           (per user/thread)  (per tenant ACL)
```

## Multi-user isolation

Memory is the easiest place to build a cross-tenant data leak, because retrieval is *similarity* based: user B's question about "my allergy" is semantically close to user A's stored allergy fact. Isolation rules:

1. **Namespace every record** with tenant and user (and conversation where relevant): `tenant_id`, `user_id`, `thread_id`. Separate collections/indexes per tenant for hard isolation; metadata filters inside a shared index for soft isolation.
2. **Enforce the filter in the retrieval layer, before ranking.** Never retrieve globally and "ask the LLM to ignore other users' data". Never post-filter only the top-k (you may get zero results for the right user and still have leaked data into logs).
3. **Take identity from the authenticated session, not from the model.** If `user_id` is an argument the LLM fills in a memory tool call, a prompt injection can change it. Bind the identity in code from the auth context.
4. **Fail closed.** No resolved identity → no memory read or write, never a shared default bucket.
5. **Separate shared from private.** Organisation knowledge (policies, product docs) can be shared per tenant; personal memories cannot. Be explicit about which store is which.

## PII in memory

Long-term memory is a personal-data store with a retention problem. Practices:

* **Data minimisation**: store what improves future answers (preferences, stable facts), not raw transcripts by default. Do not store secrets (passwords, API keys, card numbers) at all.
* **Redact or tokenise PII before writing**, especially into vector indexes and summaries, where it is hard to find later.
* **Classify and tag** memories (e.g. `contains_pii`, `sensitivity`) so retention and deletion policies can act on them.
* **Retention/TTL**: episodic memories expire; semantic facts are reviewed.
* **Right to erasure** (GDPR, D9.5) must reach *every* derived copy: raw records, embeddings, summaries that mention the user, caches and backups. Summaries are the usual gap: deleting the source episode does not delete the running summary that quotes it.
* **Visibility**: let users see and delete what the agent remembers about them.
* **Logs**: memory operations logged verbosely can leak what memory was supposed to protect; redact logs too (D8.5).

## Implementation walkthrough

Per-call context assembly under a token budget, with identity bound in code:

```python
def build_context(session, user_msg, store, budget_tokens=6000):
    user = session.authenticated_user_id          # from auth middleware, never from the LLM
    if user is None:
        raise PermissionError("memory requires an authenticated user")   # fail closed
    parts = [SYSTEM_PROMPT]                                             # procedural
    parts.append(render_profile(store.profile(user)))                   # semantic, exact lookup
    parts += store.search(user_id=user, query=user_msg, k=5)             # episodic/semantic recall
    parts.append(session.summary)                                       # compressed older turns
    parts += session.last_turns(k=6)                                    # verbatim recent turns
    return fit_to_budget(parts, budget_tokens, drop_order=["search", "summary"])
```

Isolation enforced in the store, not in the prompt:

```python
class MemoryStore:
    def search(self, *, user_id: str, query: str, k: int):
        # filter first (namespace), then rank; a store call without user_id is a TypeError
        candidates = [m for m in self._items if m.user_id == user_id]
        return top_k_by_score(candidates, query, k)
```

Lab 2 builds this store with episodic/semantic separation, redaction before write, and per-user isolation tests.

## NVIDIA implementation

**NeMo Agent Toolkit memory module.** NAT treats long-term memory as a pluggable **memory provider** declared in a top-level `memory:` section of the workflow YAML, behind a `MemoryEditor` interface (`add_items`, `search`, `remove_items`) that stores `MemoryItem` records (a conversation or a `memory` string, plus `user_id`, `tags` and `metadata`). Providers ship as plugins: Mem0 (`nvidia-nat-mem0ai`, `_type: mem0_memory`), Zep Cloud (`nvidia-nat-zep-cloud`), Redis (published as `nvidia-nat-redis` in the 1.8 docs and as the Redis-maintained `nemo-agent-toolkit-redis` in the 1.9 docs), and an experimental MemMachine plugin. Zep builds a temporal knowledge graph, a good fit for semantic facts that change over time; Redis with an embedder gives a vector-searchable store.

```yaml
embedders:
  nv-embedqa-e5-v5:
    _type: nim
    model_name: nvidia/nv-embedqa-e5-v5
memory:
  redis_memory:
    _type: nat.plugins.redis/redis_memory
    host: localhost
    port: 6379
    db: 0
    key_prefix: nat
    embedder: nv-embedqa-e5-v5
functions:
  get_memory:
    _type: get_memory
    memory: redis_memory
    user_id_resolver: my_app.auth.resolve_memory_user_id   # 1.9 docs: identity from your auth code
```

**Identity for memory tools.** Identity handling was tightened between releases, so check the docs for your version. In the 1.9 docs, the built-in `add_memory`, `get_memory` and `delete_memory` tools bind every operation to an identity: `user_id` for a fixed single-user namespace, or `user_id_resolver` (import path of a trusted zero-argument callable returning the authenticated user's stable ID) for multi-user apps. That is rule 3 above, implemented: the LLM never chooses whose memory it reads.

**Automatic memory wrapper.** `_type: auto_memory_agent` wraps any agent (ReAct, ReWOO, tool-calling) so memory is retrieved and saved automatically instead of relying on the LLM to call memory tools. It reads the user ID resolved by the runtime session (`SessionManager.session(user_id=...)` from your auth middleware, or `nat run --user_id` for local runs). In the 1.9 docs it **fails the request if no identity is available** rather than sharing memory. The 1.8 docs still accepted a raw `X-User-ID` request header "for testing without middleware". Conversation-aware backends can also isolate by `conversation_id`. The 1.9 docs replace that with an opt-in FastAPI front-end `identity_header` (e.g. `X-User-ID`), to be used only behind an authenticating proxy that overwrites it. Either way, a client-supplied header is not authentication. The wrapper's `verbose` flag defaults to false partly to avoid logging sensitive data.

**Short-term memory in NAT agents.** The ReAct and ReWOO agents expose `max_history` (default 15 messages) as the conversation window kept in context: a sliding window you tune against context length and cost.

**Embeddings.** Episodic and semantic vector memories need an embedder; NVIDIA's retrieval embedding NIMs (NeMo Retriever) are asymmetric, so memory *writes* use `input_type="passage"` and memory *searches* use `input_type="query"` (D6.2).

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Full history in context | Short sessions, small tool outputs | Long sessions; cost-sensitive | Grows per turn; hits window |
| Sliding window (`max_history`) | Recent context suffices | Early constraints must persist | Flat; cheap |
| Summary buffer | Long sessions needing gist | Exact wording/IDs matter (pin those) | Periodic summarisation call |
| Vector long-term memory | Fuzzy recall across many episodes | Exact facts (use KV) or strict freshness | Embed on write + search per turn |
| Profile KV / relational | Stable, structured facts, preferences | Unstructured narratives | Very cheap exact lookup |
| Temporal knowledge graph | Entities and relations that change over time; "as of" questions | Simple preference storage | Extraction LLM calls on write |
| Per-tenant separate index | Regulated / hard isolation required | Many tiny tenants (ops overhead) | More indexes to run |
| Shared index + mandatory filter | Many users, soft isolation acceptable | Filter can be bypassed or is optional | Cheapest; must be enforced in code |

## Exam distinctions

* **"Long context windows make long-term memory unnecessary."** Cost per turn, latency, lost-in-the-middle, and cross-session persistence still apply.
* **"Checkpointing a thread is long-term memory."** A checkpointer persists *one thread's* working state; cross-session recall needs a separate store keyed by user.
* **"Everything goes in the vector DB."** Structured facts (allergies, preferences, account tier) belong in exact-lookup storage; similarity search can miss them.
* **"System prompt = semantic memory."** Instructions and tools are procedural memory. Facts about the user are semantic; specific past events are episodic.
* **"Let the LLM pass `user_id` to the memory tool."** Identity must come from the authenticated session (NAT: `user_id_resolver` / runtime session), or injection can switch users.
* **"Filter retrieved memories by user after top-k."** Filter before ranking, in the store; post-filtering leaks data into logs and can return nothing useful.
* **"Deleting the raw record satisfies erasure."** Embeddings, summaries, caches and backups also hold the data.
* **"No user ID → use a default shared bucket."** Fail closed.

## Technical self-assessment

1. Classify: (a) "The user's company uses SAP" (b) "On 3 June the export tool timed out for this user's 2 GB file" (c) "For exports over 1 GB, call the async export tool."
<details><summary>Answer</summary>
(a) semantic (a fact about the user's environment); (b) episodic (a specific time-stamped event); (c) procedural (a rule about how to act), likely consolidated from episodes like (b).
</details>

2. A multi-tenant assistant stores all memories in one vector index. In testing, a question from tenant B retrieved a note from tenant A. The prompt says "Only use memories belonging to the current user." What is the fix?
<details><summary>Answer</summary>
Enforce the tenant/user filter in the retrieval query (metadata filter before ranking, or a separate index per tenant), with the identity taken from the authenticated session and fail-closed when missing. Prompt instructions are not an access-control mechanism.
</details>

3. A user asks the agent to "forget everything about my medical condition". The raw episodes are deleted. What else must you check?
<details><summary>Answer</summary>
Derived artefacts: embeddings of those episodes, running conversation summaries or consolidated semantic facts mentioning the condition, profile fields, caches, logs and backups within your retention policy. Also check whether it was redacted/tagged at write time; tagging (`contains_pii`) makes this deletion tractable.
</details>

## Applied exam analysis

**Existing course bank Q33 · D5.5.** A Toolkit developer expects the ReAct scratchpad to remember a customer across new sessions. Which distinction must be made?

- **A.** The NIM artifact cache already stores authenticated customer histories
- **B.** Persistent memory is separate from the per-run scratchpad
- **C.** Increasing parser retries persists the scratchpad
- **D.** Triton sequence IDs automatically restore historical conversations across application restarts

**Answer: B.** Toolkit separates the current agent execution state from memory integration. Design persistent memory identity, lifetime, and retrieval independently of the scratchpad.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html).

- **A:** Artifact files are not application memory.
- **C:** Parsing retries do not establish persistence.
- **D:** Sequence scheduling does not provide a durable business memory store.

## References

* Sumers et al., *Cognitive Architectures for Language Agents* (CoALA) — https://arxiv.org/abs/2309.02427
* Packer et al., *MemGPT: Towards LLMs as Operating Systems* — https://arxiv.org/abs/2310.08560
* Liu et al., *Lost in the Middle: How Language Models Use Long Contexts* — https://arxiv.org/abs/2307.03172
* Rasmussen et al., *Zep: A Temporal Knowledge Graph Architecture for Agent Memory* — https://arxiv.org/abs/2501.13956
* NeMo Agent Toolkit, Memory — https://docs.nvidia.com/nemo/agent-toolkit/latest/build-workflows/memory.html
* NeMo Agent Toolkit, Automatic Memory Wrapper Agent — https://docs.nvidia.com/nemo/agent-toolkit/latest/components/agents/auto-memory-wrapper/auto-memory-wrapper.html
* NeMo Agent Toolkit memory interfaces (source) — https://github.com/NVIDIA/NeMo-Agent-Toolkit/blob/develop/packages/nvidia_nat_core/src/nat/memory/interfaces.py
* NeMo Agent Toolkit Redis memory example — https://github.com/NVIDIA/NeMo-Agent-Toolkit/tree/develop/examples/memory/redis
* GDPR Art. 17, right to erasure — https://gdpr-info.eu/art-17-gdpr/
