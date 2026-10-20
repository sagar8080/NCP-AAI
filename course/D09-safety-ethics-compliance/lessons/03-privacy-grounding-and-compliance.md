---
id: D09-L03
title: "Privacy, Grounding and Compliance: GDPR Erasure, EU AI Act, Citations and Model Cards"
subtopics: [D9.5, D9.6, D9.8, D9.12]
minutes: 40
---
# Privacy, Grounding and Compliance: GDPR Erasure, EU AI Act, Citations and Model Cards

> After this lesson you can design an agent's data flows for minimization and erasure (including memory and vector stores), classify an agent use case under the EU AI Act risk tiers and name the engineering artifacts each tier needs, reduce and detect hallucinations with grounding and citations, and say what belongs in a model or system card and a disclosure process.

## Scope and prerequisites

**Prerequisites:** Data lineage, access control and grounding. Preparatory readings: [D06-L03 · Two-Stage Retrieval, Permission-Aware Search and Index Freshness](../../D06-knowledge-integration/lessons/03-reranking-permissions-freshness.md); [D09-L02 · Securing the Agent Loop: Injection, Least Privilege, Exfiltration, Supply Chain and Tenancy](02-agent-attack-surface-injection-privilege-exfiltration.md).

**Official study-guide objective references:** 9.2, 9.5. **Local course tags:** D9.5, D9.6, D9.8, D9.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. PII handling and data minimization (D9.5)
2. Right to erasure for agents (Art. 17)
3. EU AI Act: risk tiers and what they mean for engineers (D9.6)
4. Hallucination mitigation and grounding with citations (D9.8)
5. Documentation, model cards and responsible disclosure (D9.12)

## Problem and design context

Agents copy data into far more places than a classic application does: prompt logs, traces, long-term memory, summaries, embeddings, caches, fine-tuning sets. Every copy is in scope for privacy law, and every answer is in scope for accuracy and transparency expectations. The exam tests whether you can turn regulations into **concrete system properties**:

- data can be found and deleted everywhere;
- logs prove what happened without over-collecting;
- users know they are talking to AI;
- answers are traceable to sources;
- the model's limits are documented.

## PII handling and data minimization (D9.5)

GDPR principles in engineering terms (Art. 5):

- **Data minimization (5(1)(c)).** Don't send what the task doesn't need. Mask or pseudonymize PII *before* it reaches the LLM, the logs or the vector index. Retrieve fields rather than whole records, and prefer IDs over names in prompts.
- **Purpose limitation (5(1)(b)).** Data collected for support is not automatically fair game for fine-tuning.
- **Storage limitation (5(1)(e)).** Set TTLs on conversation memory, traces and caches. "Keep forever for debugging" fails this principle.
- **Accountability (5(2)).** You must be able to *demonstrate* compliance, which is what audit records are for.
- **Data protection by design and by default (Art. 25).** Privacy controls are architecture, not a later patch.

**Pseudonymized data is still personal data.** A hashed e-mail is still personal data, because re-identification is possible, especially for an unkeyed hash of a low-entropy value. Only truly **anonymized** data falls outside GDPR.

Where PII masking happens in an agent:

```text
 user msg ─► [input rail: mask PII] ─► LLM ─► [output rail: mask PII] ─► user
                         │                     ▲
 retrieved chunks ─► [retrieval rail: mask PII]│
 tool results ─────► [tool-result rail] ───────┘
 traces/logs ◄── redaction at the logging layer (never log raw prompts by default)
```

## Right to erasure for agents (Art. 17)

A data subject can ask for their personal data to be erased. Controllers must act without undue delay, normally within **one month** (Art. 12(3), extendable in some cases). Art. 19 also requires notifying the recipients the data was disclosed to. There are exceptions (Art. 17(3)): a legal obligation to retain (tax or payment records), establishment or defence of legal claims, and others. When an exception applies, processing is **restricted** to that purpose, not left untouched.

For an agent, "their data" lives in:

| Store | What to do | Gotcha |
|---|---|---|
| Conversation history / checkpoints | Delete by tenant + subject | Thread IDs alone don't identify the subject; key memory by `tenant/user/thread` |
| **Derived memory** (summaries, extracted facts, user profiles) | Delete | Summaries often mention the person without a subject tag |
| **Vector store** | Delete the *record* (text + embedding + metadata) | Embeddings of personal data are personal data (text can be partially reconstructed via inversion attacks). Untagged free-text mentions need identifier search. Many vector DBs delete asynchronously, so tombstones must be compacted. |
| Logs, traces, eval datasets | Delete, or restrict if under legal hold | Traces duplicate prompts; eval sets harvested from production are copies too |
| Caches (semantic/prompt caches) | Invalidate | Easy to forget |
| Backups | Documented expiry, plus a **suppression list** so a restore doesn't resurrect erased data | "We can't edit backups" is acceptable only with bounded retention and re-deletion on restore |
| Fine-tuned weights | Can't selectively delete; machine unlearning is immature | Keep personal data **out** of training sets, or be ready to retrain |
| Third-party processors (hosted LLM APIs, vector SaaS) | Propagate the request (Art. 19); check retention in DPAs | Zero-data-retention settings matter |

The erasure workflow built in Lab 2:

```mermaid
flowchart LR
  R[Erasure request<br/>tenant, subject, identifiers] --> D1[Delete memory turns + summaries]
  R --> D2[Delete vector records<br/>by metadata AND identifier match]
  R --> D3[Delete logs / restrict legal-hold entries]
  D1 & D2 & D3 --> V{Re-scan: residual hits = 0?}
  V -- no --> F[Fail: alert, no receipt]
  V -- yes --> S[Add keyed pseudonym to suppression list]
  S --> A[Append audit record: request id, HMAC subject ref,<br/>counts per store, timestamps, prev_hash, hash]
```

## EU AI Act: risk tiers and what they mean for engineers (D9.6)

Regulation (EU) 2024/1689 regulates AI systems by **risk**, with separate rules for general-purpose AI (GPAI) models:

| Tier | Examples | Engineering consequence |
|---|---|---|
| **Unacceptable (prohibited, Art. 5)** | Social scoring; manipulative or exploitative techniques causing significant harm; untargeted scraping to build facial-recognition databases; emotion recognition in the workplace or education (with narrow exceptions); biometric categorization to infer sensitive traits; certain real-time remote biometric ID in public spaces for law enforcement | Don't build it. Guardrails can't make a prohibited purpose compliant. |
| **High-risk (Art. 6, Annexes I & III)** | Annex III areas: biometrics, critical infrastructure, education (admission, grading), **employment** (CV screening, promotion, termination), access to essential services (**credit scoring**, public benefits, life/health insurance pricing), law enforcement, migration, justice and democratic processes. Annex I: safety components of regulated products. | Risk-management system (Art. 9), data governance (Art. 10), technical documentation (Art. 11, Annex IV), **automatic event logging** (Art. 12), transparency and instructions for deployers (Art. 13), **human oversight** (Art. 14), accuracy, robustness and cybersecurity (Art. 15), quality management, conformity assessment, registration, post-market monitoring. Deployers keep the generated logs for at least six months (Art. 26) and some must do a fundamental-rights impact assessment (Art. 27). |
| **Limited risk / transparency (Art. 50)** | Chatbots and agents interacting with people; generative systems producing synthetic content; deepfakes; emotion recognition or biometric categorization systems | Tell people they are interacting with AI (unless obvious). Mark synthetic audio, image, video and text outputs in a machine-readable way. Disclose deepfakes and AI-generated text published on matters of public interest. |
| **Minimal risk** | Spam filters, most internal productivity tools | No new obligations; voluntary codes of conduct |

GPAI **model** providers have their own obligations (Art. 53: technical documentation, information for downstream providers, a copyright policy, a public summary of training content). Models with **systemic risk** (Art. 55) add evaluations, adversarial testing, incident reporting and cybersecurity. The tier follows the **use case**, not the model: the same Llama-based agent is minimal-risk as a docs assistant and high-risk when it ranks job applicants.

**Timeline.** The Act entered into force on 1 Aug 2024. Prohibitions and AI-literacy duties applied from 2 Feb 2025, GPAI obligations from 2 Aug 2025, and Art. 50 transparency and most remaining provisions from 2 Aug 2026. The 2026 "Digital Omnibus" amendment (political agreement May 2026) postpones the high-risk obligations: Annex III systems to 2 Dec 2027 and Annex I products to 2 Aug 2028. It also gives existing generative systems a grace period for the Art. 50(2) marking duty. Check the Official Journal text for current dates. Maximum fines reach €35M or 7% of worldwide turnover for prohibited practices.

**Audit logs that satisfy both regimes.** Art. 12 wants traceability: what the system did, when, on which input, with which result, and who oversaw it. GDPR wants minimization. Reconcile the two:

- log **events and decisions** (tool called, rail triggered, human approval, model version, retrieved document IDs) rather than full raw prompts by default;
- redact PII at the logging layer;
- use **append-only, tamper-evident** storage (hash chains, WORM buckets);
- give logs their own retention period and access control;
- record the human oversight decisions (who approved which action).

## Hallucination mitigation and grounding with citations (D9.8)

Hallucination means fluent content not supported by the sources or the world. For agents it includes **tool hallucination**: invented tool names, fabricated arguments, and claiming a tool succeeded when it failed. Layered mitigations:

1. **Ground the generation.** RAG with good retrieval (hybrid search, reranking), instructions to answer *only* from the provided context, and explicit **abstention** ("I don't know") when context is insufficient.
2. **Require citations.** Every claim carries source IDs (`[doc-17 §3]`). Then **verify** them mechanically: the cited ID must be among the retrieved documents, and quoted spans must actually occur in the source. A citation that isn't checked is decoration.
3. **Check faithfulness after generation.** An NLI or LLM judge compares the answer against the evidence (Guardrails `self check facts` uses the retrieved chunks as evidence). Self-consistency sampling flags claims that vary across samples (`self check hallucination`). Third-party checkers exist (AlignScore, Patronus Lynx integrations).
4. **Constrain the format.** Structured output (JSON schema / guided decoding) for fields that feed tools. Low temperature for factual tasks.
5. **Ground tool use.** Validate tool names and arguments against schemas (execution rails), and feed real tool errors back instead of letting the model assume success.
6. **Measure.** Track faithfulness and answer-relevance metrics (RAGAS-style) and citation precision in your evaluation suite. Regress on every model or prompt change.

```yaml
# NeMo Guardrails output rails for grounding (flow names from the Guardrails library)
rails:
  output:
    flows:
      - self check facts          # needs prompt task self_check_facts; evidence = $relevant_chunks
      - self check hallucination  # needs prompt task self_check_hallucination
```

```python
def verify_citations(answer: str, retrieved: dict[str, str]) -> list[str]:
    """Return problems: cited ids not retrieved, or quoted spans not present in the cited source."""
    problems = []
    for doc_id, quote in re.findall(r'\[(\w[\w-]*)(?::\s*"([^"]+)")?\]', answer):
        if doc_id not in retrieved:
            problems.append(f"unknown source {doc_id}")
        elif quote and quote.lower() not in retrieved[doc_id].lower():
            problems.append(f"quote not found in {doc_id}")
    return problems
```

## Documentation, model cards and responsible disclosure (D9.12)

- **Model cards** (Mitchell et al.) describe intended use, out-of-scope use, training data, evaluation results (disaggregated across groups where relevant), limitations and ethical considerations. **Datasheets for datasets** do the same for data. For agents, write a **system card** as well: tools and their permissions, guardrails configuration, autonomy level and human-oversight points, known failure modes, red-team results, and the escalation path.
- **NVIDIA "Model Card++"** is the format NVIDIA uses on its model cards (for example the NemoGuard models). It adds subcards for **Bias, Explainability, Privacy and Safety & Security** alongside ethical considerations. Templates are in `github.com/NVIDIA/Trustworthy-AI`.
- The EU AI Act's **technical documentation** (Annex IV) and **instructions for use** (Art. 13) are the regulated counterparts. Write the card once and derive both from it.
- **Responsible disclosure.** Publish a security contact (for example a `security.txt`) and a vulnerability disclosure policy that explicitly covers AI-specific issues: jailbreaks, prompt injection leading to data exposure, unsafe outputs, bias findings. Triage with severity based on *impact* (data exposure, unauthorized actions), not on "the model said something rude". Coordinate fixes before publication. Model and dataset vendors have their own channels. NVIDIA's model cards direct users to report security vulnerabilities or "NVIDIA AI Concerns" through NVIDIA's product-security reporting process.
- **Change logs and versioning.** Record which model, prompt, guardrail config and tool versions were live, so any incident can be reproduced and explained.

## Licensing and artifact governance

Treat licensing as an **artifact and use-condition** check, separate from content safety and data privacy. Record the provenance and applicable terms for the base model, adapters, datasets, containers, libraries, external services and redistributed outputs where relevant. An open-source framework does not determine the license of the model or dataset used with it.

A release manifest should connect artifact identifiers and versions to the reviewed use: hosted API access, internal inference, redistribution, customization and support may have different conditions. Preserve the exact terms/version assessed and route unresolved questions to the appropriate owner. Do not infer authorization to redistribute weights from permission to call a hosted endpoint.

NVIDIA AI Enterprise support/entitlement, NGC artifact access and a particular model's license are related operational concerns but are not interchangeable. Verify current terms for the selected artifacts rather than memorizing one universal licensing rule for the entire NVIDIA stack.

## Implementation walkthrough

PII masking on all three data paths with the Presidio-based Guardrails rails:

```yaml
rails:
  config:
    sensitive_data_detection:
      input:     {entities: [PERSON, EMAIL_ADDRESS, PHONE_NUMBER]}
      output:    {entities: [PERSON, EMAIL_ADDRESS, PHONE_NUMBER]}
      retrieval: {entities: [EMAIL_ADDRESS, PHONE_NUMBER]}
  input:     {flows: [mask sensitive data on input]}
  output:    {flows: [mask sensitive data on output]}
  retrieval: {flows: [mask sensitive data on retrieval]}
```

An Art. 50 transparency pattern for a customer-facing agent:

```python
FIRST_TURN_NOTICE = ("You're chatting with an AI assistant. It can make mistakes; "
                     "ask for a human at any time by typing 'agent'.")
response.metadata["ai_generated"] = True   # machine-readable marking for downstream channels
```

An audit event (minimized, tamper-evident):

```json
{"ts": "2026-09-25T10:14:03Z", "tenant": "acme", "session": "s-91f", "event": "tool_call",
 "tool": "refund", "args_sha256": "5c1e…", "decision": "confirmed_by_human", "approver": "agent-203",
 "model": "meta/llama-3.3-70b-instruct", "guardrails_config": "support-v14",
 "retrieved_doc_ids": ["kb-12", "kb-40"], "prev_hash": "a9f0…", "hash": "e71c…"}
```

## NVIDIA implementation

- **NeMo Guardrails**: `mask/detect sensitive data on input|output|retrieval` (Presidio) for minimization; `self check facts` and `self check hallucination` as grounding rails, plus the AlignScore and Patronus Lynx integrations; output rails for disclosure text; rail decisions logged via `explain()` and tracing for audit trails.
- **NemoGuard content safety** includes a PII/Privacy category (S9) in its taxonomy. It *flags*, it doesn't redact, so pair it with a masking rail.
- **NIM self-hosting** keeps prompts and embeddings inside your own infrastructure or region, which simplifies data-residency and processor questions compared with a third-party API.
- **NVIDIA model cards** (Model Card++ subcards for bias, explainability, privacy and safety & security) are a template for your own system card.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Mask PII before LLM | The task doesn't need identity (summaries, classification) | The task *is* about the person (account support). Then minimize fields instead. | Presidio/NER pass per message |
| Pseudonymize with keyed tokens + vault re-identification | Need to restore identity after LLM processing | You'd then store the vault with the same access as the data | Vault lookup |
| Per-subject metadata tagging in vector store | Always (enables delete-by-filter) | Relying on it alone. Free-text mentions escape. | Ingestion effort |
| Per-tenant/per-user index | Strong isolation, simple erasure (drop the namespace) | Huge numbers of tiny tenants | Ops overhead |
| Full raw-prompt logging | Short-lived debugging with explicit retention | Default production posture | Storage + erasure burden |
| Citation verification | Any RAG answer shown as authoritative | Creative or brainstorming tasks | String/NLI checks, cheap |
| LLM fact-check output rail | High-stakes answers (policy, medical, finance) | Latency-critical chit-chat | +1 LLM call |

## Exam distinctions

- "Delete the chat history and the erasure request is done." Summaries, embeddings, traces, caches, eval sets and backups hold copies too.
- "Hashing the e-mail anonymizes the logs." It's pseudonymization and still personal data. Unkeyed hashes of e-mails are reversible by dictionary attack.
- "Deleting the text field of a vector record is enough." The embedding encodes the text. Delete the record, and handle asynchronous tombstone compaction.
- "The EU AI Act risk tier is determined by the model's size." The **use case** determines the tier for AI systems. Compute thresholds only matter for GPAI models with systemic risk.
- "Our chatbot is minimal risk, so no obligations." Systems interacting with people carry **Art. 50 transparency** duties: disclose that the user is talking to AI.
- "Audit logs should capture full prompts forever." High-risk logging is about traceability with defined retention. GDPR still requires minimization and storage limits.
- "Citations eliminate hallucination." Unverified citations can themselves be hallucinated. Check that IDs and quotes exist in the retrieved sources, and allow abstention.
- "A model card is marketing." It documents intended and out-of-scope use, disaggregated evaluations, limitations and safety testing. Regulators and deployers rely on it.

## Technical self-assessment

1. A user asks to be forgotten. Your agent stores LangGraph checkpoints, a nightly summary per user, a shared vector index with `tenant_id`/`user_id` metadata, OpenTelemetry traces with prompts, and daily backups kept 35 days. Outline the erasure plan.
<details><summary>Answer</summary>Delete checkpoints by tenant+user key. Delete summaries. Delete vector records by metadata filter **and** by identifier search for untagged mentions, then confirm compaction. Delete or redact traces containing the user (restrict entries under legal hold). Invalidate caches. Propagate to processors. Add a keyed pseudonym to a suppression list so a backup restore within 35 days re-deletes. Verify by re-scan, then write a minimized, tamper-evident audit record. Respond within the statutory period.</details>

2. Classify under the EU AI Act: (a) an internal agent that drafts code comments; (b) a customer-support chatbot; (c) an agent that ranks job applicants for interviews. Name one obligation specific to each non-minimal case.
<details><summary>Answer</summary>(a) Minimal risk, no specific obligations. (b) Limited risk/transparency: inform users they are interacting with AI (Art. 50). (c) High-risk (Annex III, employment): e.g. human oversight (Art. 14), automatic logging (Art. 12), risk management and data governance, technical documentation; deployers keep logs at least six months.</details>

3. Your RAG agent answers with citations, but reviewers find 8% of cited passages don't support the claim. Name two runtime controls and one evaluation control.
<details><summary>Answer</summary>Runtime: mechanical citation verification (the cited ID was retrieved and the quoted span exists), and an output fact-check rail (`self check facts` or an NLI judge) that blocks or flags unsupported claims, with abstention when evidence is missing. Evaluation: a faithfulness / citation-precision metric in the regression suite, run on every model, prompt or retriever change.</details>

## Applied exam analysis

**Existing course bank Q28 · D9.5.** A NeMo Guardrails mask removes identifiers before generation, but the application exports raw input spans first. Which claim is unsupported?

- **A.** That masked text can be passed to a later model check
- **B.** That telemetry needs its own minimization policy
- **C.** That original data should be access-controlled
- **D.** That generation-side masking protects every telemetry path

**Answer: D.** A Guardrails transformation protects only the boundaries downstream of that transformation. Trace export must enforce its own approved data contract.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Sequential transformation can support this.
- **B:** Trace export is a separate data path.
- **C:** Original sensitive input requires protection.

## References

- GDPR, Regulation (EU) 2016/679 (Arts. 5, 12, 17, 19, 25; Recital 26): https://eur-lex.europa.eu/eli/reg/2016/679/oj
- EU AI Act, Regulation (EU) 2024/1689: https://eur-lex.europa.eu/eli/reg/2024/1689/oj
- European Commission, AI Act overview and timeline: https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai
- European Data Protection Board, Opinion 28/2024 on AI models and personal data: https://www.edpb.europa.eu/our-work-tools/our-documents/opinion-board-art-64/opinion-282024-certain-data-protection-aspects_en
- NeMo Guardrails, guardrails library (sensitive data detection, fact-checking, hallucination rails): https://docs.nvidia.com/nemo/guardrails/
- Mitchell et al., "Model Cards for Model Reporting" (2019): https://arxiv.org/abs/1810.03993
- Gebru et al., "Datasheets for Datasets" (2018): https://arxiv.org/abs/1803.09010
- NVIDIA Trustworthy AI (Model Card++ templates): https://github.com/NVIDIA/Trustworthy-AI
- Example NVIDIA Model Card++ (Bias/Explainability/Privacy/Safety subcards): https://huggingface.co/nvidia/llama-3.1-nemoguard-8b-content-safety
- Es et al., "RAGAS: Automated Evaluation of Retrieval Augmented Generation" (2023): https://arxiv.org/abs/2309.15217
- Morris et al., "Text Embeddings Reveal (Almost) As Much As Text" (2023): https://arxiv.org/abs/2310.06816
