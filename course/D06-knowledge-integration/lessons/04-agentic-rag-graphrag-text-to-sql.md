---
id: D06-L04
title: "Agentic RAG, GraphRAG and Text-to-SQL"
subtopics: [D6.8, D6.9, D6.10]
minutes: 45
---
# Agentic RAG, GraphRAG and Text-to-SQL

> After this lesson you will be able to decide when a question needs one-shot retrieval,

## Scope and prerequisites

**Prerequisites:** Retrieval lifecycle, access control, SQL and graph relations. Preparatory readings: [D06-L02 · Embeddings, Vector Indexes and Hybrid Search](02-embeddings-indexes-hybrid-search.md); [D06-L03 · Two-Stage Retrieval, Permission-Aware Search and Index Freshness](03-reranking-permissions-freshness.md).

**Official study-guide objective references:** 1.7, 6.1, 6.5. **Local course tags:** D6.8, D6.9, D6.10. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Agentic RAG (D6.8)
2. GraphRAG and knowledge graphs vs vector RAG (D6.9)
3. Structured data: text-to-SQL agents (D6.10)

## Problem and design context

Classic RAG runs one fixed pipeline: embed the question, fetch the top-k, generate. It fails on
four kinds of question:
- multi-hop questions, where the second lookup depends on the first answer;
- vague or conversational follow-ups ("and what about the other one?");
- global questions over a whole corpus ("what are the main themes in 5,000 incident reports?");
- aggregations over structured data ("revenue by segment last quarter").

The exam gives you such a question plus a constraint (latency, auditability, data type) and
asks for the right knowledge-integration pattern. Picking "a bigger model" or "a larger top-k"
is almost always the distractor.

## Agentic RAG (D6.8)

In agentic RAG the LLM **controls retrieval**. It decides whether to retrieve, what to search
for, which source to use, and whether the evidence is sufficient. Retrieval becomes a tool
(`search_policies(query, filters)`, `run_sql(sql)`, `web_search(q)`) in a ReAct or
plan-and-execute loop (D1.1, D1.2).

Building blocks, from cheapest to most autonomous:

| Pattern | What it does | Fixes |
|---|---|---|
| **Query rewriting / condensation** | Rewrites the user turn into a standalone search query using the chat history ("the other one" → "Pro plan refund window") | Conversational follow-ups, typos, vague phrasing |
| **Multi-query / RAG-fusion** | Generates several paraphrases, retrieves for each and fuses them (RRF) | Vocabulary mismatch |
| **HyDE** | Generates a hypothetical answer and embeds *that* to search | Short queries far from passage style in embedding space |
| **Query decomposition** | Splits a complex question into sub-questions, answers each, then synthesises | Multi-part and some multi-hop questions |
| **Iterative / multi-hop retrieval** | Retrieves, reads, forms the next query from what it learned, and repeats (IRCoT-style interleaving) | "Who manages the team that owns service X?" type chains |
| **Routing** | Chooses the source per question: vector index, SQL, graph, web, or no retrieval | Heterogeneous knowledge sources |
| **Corrective RAG (CRAG)** | Grades the retrieved documents. If they are weak or irrelevant, rewrites and retries or falls back to another source (e.g. web). If they are mixed, filters them. | Bad retrieval being passed to generation |
| **Self-RAG** | The model decides *when* to retrieve and critiques its own output for relevance, support and usefulness. It was originally trained with reflection tokens. | Unneeded retrieval. Unsupported claims. |

```mermaid
flowchart TD
  U[user turn] --> RW[rewrite to standalone query]
  RW --> RT{route}
  RT -- docs --> RET[hybrid retrieve + rerank]
  RT -- numbers/aggregates --> SQL[run_sql tool]
  RT -- relationships --> KG[graph query]
  RET --> G{grade evidence}
  G -- relevant --> GEN[generate with citations]
  G -- weak --> RW2[rewrite / decompose] --> RET
  G -- still weak after N tries --> ABST[abstain or escalate]
  SQL --> GEN
  KG --> GEN
  GEN --> CHK{grounded?}
  CHK -- no --> RW2
  CHK -- yes --> OUT[answer]
```

Costs and controls:
- Every rewrite, grade or reflection step is an **extra LLM call**, which adds latency and
  tokens.
- Loops need a **maximum iteration budget** and a defined **fallback**: abstain, ask a
  clarifying question, or hand off to a human.
- Retrieved text is **untrusted input**. Indirect prompt injection arrives through documents
  (D9.2). Agentic RAG can *act* on what it reads, which raises the stakes.
- Trajectory evaluation (D3.1) matters. The final answer can be right for the wrong reasons,
  and a loop can burn ten retrievals where two would do.

**When not to go agentic.** For single-hop FAQ-style questions with a strict latency SLO, a
fixed pipeline (hybrid + rerank + generate) is faster, cheaper and easier to evaluate.

## GraphRAG and knowledge graphs vs vector RAG (D6.9)

Vector RAG retrieves *passages similar to the question*. Some questions are about **relations**
or the **whole corpus**, and similarity search handles those badly:
- **Multi-hop relational**: "Which suppliers of our EU plants also supply a competitor?" The
  answer is a path, not a passage.
- **Global sensemaking**: "What are the recurring root causes across all incident reports?" No
  top-k set of chunks covers the whole corpus.
- **Entity disambiguation and aggregation**: "all contracts involving ACME and its subsidiaries."

A **knowledge graph** stores entities (nodes) and typed relations (edges), often with provenance
back to source chunks. There are two families:

1. **Curated or structured KGs** (Neo4j, RDF). Relations come from systems of record. The LLM
   generates graph queries (Cypher/SPARQL) as a tool. This is the graph analogue of text-to-SQL.
2. **LLM-extracted graphs (GraphRAG).** An LLM extracts entities and relations from every
   chunk. Community detection (e.g. Leiden) clusters the graph, and the LLM writes **community
   summaries** at several levels.
   - *Local search* starts from the entities in the question and gathers their neighbourhood,
     related chunks and summaries.
   - *Global search* map-reduces over the community summaries to answer corpus-wide questions.

| | Vector RAG | GraphRAG (LLM-extracted) | Curated KG + query tool |
|---|---|---|---|
| Best for | Specific facts in passages | Global themes, multi-hop over unstructured text | Exact relational questions over known schema |
| Indexing cost | Embedding per chunk | **LLM call per chunk** (extraction) + summaries. Often orders of magnitude more tokens than embedding. | ETL from systems of record |
| Freshness | Incremental upsert | Re-extraction + re-clustering + re-summarising is expensive | Source-of-truth sync |
| Failure modes | Misses relations spread across chunks | Extraction errors, entity duplicates, summary hallucination | Query generation errors, schema coverage |

A pragmatic hybrid is common: vector retrieval for passages, plus graph expansion for the
entities mentioned ("also fetch chunks linked to the same supplier"), plus a reranker.

## Structured data: text-to-SQL agents (D6.10)

Do not embed tables of transactions into a vector index and hope the LLM adds them up.
Top-k retrieval cannot aggregate, join or filter exhaustively. Let the agent **query** the
structured store instead.

The text-to-SQL pipeline and its controls:

1. **Schema grounding.** Put only the relevant tables in the prompt: DDL, column descriptions,
   join keys, and **value hints** for categorical columns (`status ∈ {shipped, pending,
   cancelled}`). For large warehouses, *retrieve* the relevant tables first (schema linking by
   embedding table and column descriptions). A **semantic layer** of curated views and metric
   definitions ("revenue = sum(amount) where status='shipped'") beats raw tables, both for
   accuracy and for governance.
2. **Few-shot examples.** Question → SQL pairs, ideally retrieved by similarity to the question.
3. **Generation**, possibly with constrained decoding or a SQL grammar (D2.2).
4. **Static validation.** Parse the SQL. Allow a single statement, SELECT only, allow-listed
   tables and columns. Enforce `LIMIT`. Reject `PRAGMA`, `ATTACH`, DDL and DML. Return
   *actionable* error messages so the model can fix its query.
5. **Enforcement at the database.** This is the real control:
   - a read-only role or connection;
   - views instead of base tables;
   - row-level security for multi-tenant data;
   - a statement timeout and a row cap;
   - a read replica so the agent cannot hurt production.

   Regex guards get bypassed. Prompts saying "only SELECT" are not controls.
6. **Execution + repair loop.** Feed database errors back as observations and cap the number of
   attempts.
7. **Answer with the evidence.** Show the SQL and the result so a human can audit the number
   (D10.4).

```text
question ─> [schema linker] ─> prompt(schema card + examples) ─> LLM ─> SQL
      ┌──────────────────────── error text (observation) ◄──────────┐
      ▼                                                             │
  [guard: 1 stmt, SELECT, allow-list, LIMIT] ─reject─> error ───────┤
      │ ok                                                          │
  [read-only role + RLS + timeout on replica] ─db error─> error ────┘
      │ rows
  answer + SQL shown to user
```

## Implementation walkthrough

Retrieval as a tool, with a corrective loop and budgets (framework-agnostic sketch):

```python
SEARCH_TOOL = {"type": "function", "function": {
    "name": "search_kb",
    "description": "Search the policy knowledge base. Use specific keywords; returns chunks with ids.",
    "parameters": {"type": "object", "properties": {
        "query": {"type": "string"},
        "year_from": {"type": "integer", "description": "optional relevance filter"}},
        "required": ["query"]}}}

def answer(question, llm, kb, max_rounds=3):
    query = llm_rewrite(llm, question, history)                   # standalone query
    for _ in range(max_rounds):
        hits = kb.search(query, user_groups=current_user.groups)  # ACL from identity, not the LLM
        grade = llm_grade(llm, question, hits)                    # "relevant" | "partial" | "irrelevant"
        if grade == "relevant":
            return llm_generate_with_citations(llm, question, hits)
        query = llm_rewrite(llm, question, feedback=grade, seen=hits)
    return "I could not find this in the knowledge base."          # abstain, don't guess
```

The text-to-SQL tool from Lab 4, using defense in depth on SQLite:

```python
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)                  # read-only connection
con.set_authorizer(allow_only_reads_of({"customers", "orders", "products"}))
safe_sql = SQLGuard(allowed_tables=ALLOWED, max_rows=100).check(sql)   # 1 stmt, SELECT, LIMIT
con.set_progress_handler(deadline_exceeded, 1000)                      # time budget
```

## NVIDIA implementation

- **NVIDIA RAG Blueprint** has optional agentic-RAG features, each controlled by an environment
  variable and off by default:
  - **Query rewriting** (`ENABLE_QUERYREWRITER`) for multi-turn conversations. It costs an extra
    LLM call.
  - **Query decomposition** (`ENABLE_QUERY_DECOMPOSITION`). It breaks multi-hop or context-rich
    questions into sub-queries, follows up iteratively, then synthesises an answer.
  - **Self-reflection** (`ENABLE_REFLECTION`). It checks context relevance and response
    groundedness with a reflection LLM, up to `MAX_REFLECTION_LOOP` iterations (default 3),
    with relevance and groundedness thresholds on a 0–2 scale. The docs warn of significantly
    higher latency.
  - An LLM-based **filter-expression generator** turns natural language into metadata filters.
  - Optional **NeMo Guardrails** on the input and output.
- **NeMo Agent Toolkit** (D2.6, D7.2) is where retrieval, SQL and web search become *tools* of an
  agent (e.g. a ReAct agent). It profiles the extra LLM calls agentic RAG introduces and
  evaluates trajectories (`nat eval`).
- **AI-Q Research Assistant Blueprint** is an agentic research pattern. It combines web search
  (Tavily) and optionally the RAG Blueprint as an enterprise-document source, then plans,
  researches and writes a report.
- **Graph workloads**: RAPIDS **cuGraph** (and the `nx-cugraph` NetworkX backend) accelerates graph
  analytics such as community detection (Leiden/Louvain) and centrality, which GraphRAG indexing
  relies on. LLM extraction of entities and relations can be served by NIM endpoints.
- **Structured data**: the NVIDIA stack does not replace the database's own controls. Use a
  read-only role, views and row-level security in the database. Serve the SQL-generating model as
  a NIM, optionally with guided/structured output (D2.2), and place NeMo Guardrails execution
  rails around the tool (D9.1).

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Fixed RAG pipeline | Single-hop factual Q&A, strict SLOs | Multi-hop, conversational, heterogeneous sources | 1 retrieval + 1 generation |
| Query rewriting | Multi-turn chat, vague queries | Single-shot API queries that are already precise | +1 small LLM call |
| Decomposition / multi-hop agent | Questions whose parts need separate evidence | Latency-critical paths | +N retrievals and LLM calls. Needs a budget. |
| Corrective / self-reflective RAG | High cost of wrong answers. Retrieval quality is variable. | Tight latency. No fallback source. | +1–3 grading and generation loops |
| GraphRAG (LLM-extracted) | Global themes, relation-heavy questions over unstructured corpora | Rapidly changing corpora, tight indexing budget, simple fact lookup | Very high indexing cost. Moderate query cost. |
| Curated KG + Cypher tool | Relations already exist in systems of record | No reliable entity data | ETL + query generation risk |
| Text-to-SQL tool | Aggregations, filters, joins over tables | Free-text answers inside documents | 1–3 LLM calls + DB query. Needs strict DB controls. |
| Semantic layer / curated views | Business metrics must be consistent and governed | Ad-hoc exploration by experts | Upfront modelling effort. Higher accuracy. |

## Exam distinctions

- *"Put the sales table into the vector store so RAG can answer revenue questions."* Top-k
  chunks cannot aggregate. Use a query tool over the structured store.
- *"Instruct the model to generate only SELECT statements; that makes the SQL tool safe."*
  Prompts are not controls. Enforce with read-only credentials, views, RLS and timeouts, and
  treat a SQL validator as an additional layer.
- *"GraphRAG is a drop-in upgrade over vector RAG."* It costs LLM extraction over the whole
  corpus, is expensive to keep fresh, and adds nothing for simple fact lookups.
- *"Agentic RAG always improves accuracy."* It adds latency, cost and new failure modes (loops,
  injected instructions acted on). Use it when the questions need it, with iteration budgets.
- *"Self-RAG / CRAG means the model can't hallucinate."* They reduce unsupported answers by
  grading. They still need thresholds, fallbacks and evaluation.
- *"Let the agent pass the user's department as a filter argument."* Security-relevant filters
  come from authenticated identity, not from model-chosen tool arguments.
- *"Increase top-k to solve multi-hop questions."* The second hop's query depends on the first
  hop's answer. You need iterative retrieval or decomposition, not a bigger k.

## Technical self-assessment

1. Users ask "Which of our Tier-1 suppliers had a quality incident in the same quarter their
   contract was renewed?" Contracts live in a database. Incidents are free-text reports. What
   architecture do you propose?
   <details><summary>Answer</summary>An agent with two tools: a read-only text-to-SQL tool over the contracts DB (Tier-1 suppliers and renewal dates, schema-grounded, guarded) and a hybrid retrieval tool over the incident reports, filtered by supplier and date metadata. The agent runs the SQL first, then retrieves per supplier and quarter (multi-hop, bounded iterations), and cites both the SQL result and the report chunks. Neither pure vector RAG nor top-k increases can join these facts.</details>
2. A leadership team wants "the five most common themes across 20,000 customer complaints this
   year". Vector RAG returns ten complaints and summarises them. Why is that wrong, and what
   pattern fits?
   <details><summary>Answer</summary>It is a global sensemaking question and no top-k subset represents the corpus. GraphRAG-style global search (entity/relation extraction, community detection, map-reduce over community summaries) or a clustering + summarisation pipeline fits better. Mention the indexing cost and the need to refresh as complaints arrive.</details>
3. Your text-to-SQL agent passed a regex guard with `SELECT * FROM orders o, salaries s`. What
   layer should have stopped it, and why was the regex insufficient?
   <details><summary>Answer</summary>The database layer: a read-only role limited to allow-listed tables or views (or an authorizer, as in SQLite), which denies reads of <code>salaries</code> regardless of the SQL's shape. Regex table extraction missed the comma join. Static guards are bypassable conveniences that give the model useful errors. Least-privilege DB permissions are the control.</details>

## Applied exam analysis

**Existing course bank Q27 · D6.8.** A team enables a corrective loop in its RAG agent. An LLM grades the retrieved context for relevance and the draft answer for groundedness. On failure, the agent rewrites the query and retries. In production, some requests take 40 seconds and a few never finish. Traces show repeated rewrite–retrieve cycles on questions the corpus cannot answer. Which TWO changes are MOST appropriate? (Choose two.)

- **A.** Remove the groundedness check, since the relevance check already guarantees that answers are grounded
- **B.** Lower both grading thresholds to zero, so that every first retrieval passes and no retries happen
- **C.** Cap the number of reflection loops and set an overall time budget for each request
- **D.** Let the grader LLM also write the final answer, so that each loop saves one model call
- **E.** When the cap is reached without enough evidence, answer "not found in the knowledge base" (optionally escalating) instead of guessing

**Answer: C, E.** Corrective loops need an explicit stopping rule and a safe terminal state. The GPU-platform RAG Blueprint's reflection feature, for example, bounds refinement with a maximum loop count. When evidence is still insufficient at the cap, abstaining or escalating is the grounded behaviour.

- **A:** Relevant context does not guarantee a grounded answer. The model can still add unsupported claims. Removing the check also does nothing about unbounded looping.
- **B:** This effectively turns the corrective mechanism off and lets ungrounded answers through.
- **D:** Combining roles saves little and removes independent checking. The loop is still unbounded.

## References

- RAG Blueprint query decomposition: https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/query_decomposition.md
- RAG Blueprint self-reflection: https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/self-reflection.md
- RAG Blueprint best practices (query rewriter, reflection, guardrails toggles): https://github.com/NVIDIA-AI-Blueprints/rag/blob/main/docs/accuracy_perf.md
- AI-Q Research Assistant Blueprint: https://github.com/NVIDIA-AI-Blueprints/aiq-research-assistant
- NeMo Agent Toolkit: https://github.com/NVIDIA/NeMo-Agent-Toolkit
- RAPIDS cuGraph: https://github.com/rapidsai/cugraph
- Asai et al., "Self-RAG": https://arxiv.org/abs/2310.11511
- Yan et al., "Corrective Retrieval Augmented Generation": https://arxiv.org/abs/2401.15884
- Gao et al., "Precise Zero-Shot Dense Retrieval without Relevance Labels" (HyDE): https://arxiv.org/abs/2212.10496
- Trivedi et al., "Interleaving Retrieval with Chain-of-Thought Reasoning" (IRCoT): https://arxiv.org/abs/2212.10509
- Edge et al., "From Local to Global: A Graph RAG Approach to Query-Focused Summarization": https://arxiv.org/abs/2404.16130
- SQLite authorizer (`sqlite3.Connection.set_authorizer`): https://docs.python.org/3/library/sqlite3.html#sqlite3.Connection.set_authorizer
- SQLite URI filenames (`mode=ro`): https://www.sqlite.org/uri.html
