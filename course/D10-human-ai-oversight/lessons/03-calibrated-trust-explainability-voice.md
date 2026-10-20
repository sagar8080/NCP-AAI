---
id: D10-L03
title: "Calibrated Trust: Explainability, Confidence, Expectations and Voice/Accessible UX"
subtopics: [D10.4, D10.5, D10.9, D10.12]
minutes: 40
---
# Calibrated Trust: Explainability, Confidence, Expectations and Voice/Accessible UX

> After this lesson you will be able to design how an agent shows its work, communicates uncertainty, sets expectations about what it can and cannot do, and works over voice and for users with disabilities, so that people trust it exactly as much as it deserves.

## Scope and prerequisites

**Prerequisites:** Evidence provenance, interaction state and oversight. Preparatory readings: [D10-L01 · Risk-Tiered Oversight: Approval Gates, Interrupts and Audit Trails](01-risk-tiered-oversight-and-approval-gates.md); [D10-L02 · Handoffs, Clarifying Questions, Override and Feedback Loops](02-handoff-clarification-override-feedback.md).

**Official study-guide objective references:** 1.1, 8.5, 10.1, 10.3. **Local course tags:** D10.4, D10.5, D10.9, D10.12. These are separate numbering systems; the [domain overview](../README.md) maps official objectives to readings across the course.

## Technical syllabus

1. Explainability for agents: show the work that can be checked (D10.4)
2. Confidence communication and automation bias (D10.5)
3. Setting expectations of capabilities and limits (D10.12)
4. Accessibility and multimodal (voice) interaction (D10.9)

## Problem and design context

Human oversight fails without anyone noticing when people **over-trust** the agent (automation bias: approving whatever it recommends, pasting its output into briefs) or **under-trust** it (ignoring correct recommendations, redoing all its work). Both are design outcomes. What users see determines whether they can verify: the plan, the tool calls, the sources, the uncertainty, and the stated limits. Lesson 1's approval gate is worthless if the approver cannot tell a good proposal from a bad one in the time available.

The target is **calibrated trust**: users rely on the agent when it is right and check it when it might be wrong. Parasuraman and Riley's taxonomy (misuse = over-reliance, disuse = under-reliance) is the classic framing, and the exam's D10 scenarios are usually one of the two.

## Explainability for agents: show the work that can be checked (D10.4)

For an agent, "explainability" is mostly **process and provenance transparency**, not model internals:

| Show | Why it helps | How |
|---|---|---|
| **The plan** before or while executing | The user can spot a wrong goal early and interrupt | A step list with status (pending/running/done/failed), editable before execution |
| **Tool calls and their results** | Separates "the agent reasoned badly" from "the tool returned bad data" | A collapsible "Searched orders for A-17 → delivered 2 Sep" per step, with arguments visible for side-effecting calls |
| **Citations at claim level** | Lets the user verify a specific claim in one click | Pinpoint links from each sentence to the supporting passage (D9.8, D6.12). Flag claims with no retrieved support |
| **Progress** on long runs | Prevents "is it stuck?" abandonment and duplicate submissions | Streamed step events, elapsed time, what's next, and an ETA when it is honest |
| **Why this action** (for approvals) | Gives the approver the evidence, not just the verdict | Rationale plus the data used, and a diff against current state |

What **not** to rely on:

* **Raw chain-of-thought dumps.** They are long, can be unfaithful to the computation that actually produced the answer, may expose sensitive or internal content, and train users to skim. Summarised reasoning *plus* verifiable artefacts (sources, tool results) is better.
* **A generic disclaimer** ("AI may make mistakes"). It is necessary in places, but it changes little behaviour. Users stop seeing it after the first day.

## Confidence communication and automation bias (D10.5)

**Calibration first.** A confidence display is useful only if it is **calibrated**: among answers shown as "80% likely", about 80% should be correct. LLM *verbalised* confidence ("I'm 95% sure") tends to be over-confident, and token-probability scores measure something different from task correctness. Sources of better-calibrated signals:

* agreement across samples (self-consistency, D5.2),
* retrieval support (did every claim get a supporting passage? faithfulness score, D3.3),
* a verifier or judge model scored against human labels (D3.2),
* tool-result checks (did the numbers reconcile?),
* then **empirically calibrate** the score on a labeled set (for example with reliability diagrams, temperature or isotonic scaling), and re-check after model upgrades (D8.11).

**Present it for decisions, not decoration:**

* Prefer **categories tied to actions** ("Verified against 2 sources", "Needs review: no source found for clause 4.2") over raw percentages. A precise-looking "87.3%" invites false precision.
* **Localise uncertainty.** Highlight the *specific* claim or field that is weak, not the whole answer.
* **Route on it.** Low confidence triggers deeper review, escalation (Lesson 2) or abstention ("I couldn't find this in the policy. Here's who can answer"). Abstaining is a feature.
* **Never show a constant "High confidence" badge.** It is miscalibration by design.

**Automation-bias countermeasures** for human reviewers:

* Show the **evidence before the verdict** (or hide the recommendation until the reviewer has looked at the key fields), for high-stakes reviews.
* **Blind re-review of a sample.** A second reviewer who does not see the agent's recommendation. Disagreement rates measure real oversight quality.
* Monitor **agreement rate and review time**. 99%+ agreement with falling review time is a warning sign, not a success metric.
* **Seed known errors** occasionally (as audits do) to measure whether reviewers catch them.
* Keep humans **skilled**. If the agent handles all routine cases, reviewers lose the practice they need to judge exceptions. Rotate them through manual cases.

```text
            calibrated score ──► high ──► show "verified" + sources; sample audit
agent  ──►                  ──► medium ─► show answer + highlight weak claims; one-click verify
answer                      ──► low ────► abstain / ask / escalate  (never silently answer)
            reviewer QA     ──► agreement %, review time, blind re-review disagreement, seeded-error catch rate
```

## Setting expectations of capabilities and limits (D10.12)

Many "the agent failed" incidents are actually **mismatched expectations**. Users believe the agent did something it cannot do ("I filed my appeal with the assistant"), or they don't know about something it does well. Practices:

* **Onboarding that states scope.** Name what it *can* do and what it *cannot* do ("I can check eligibility and office hours. I **can't** submit applications or appeals; here's the form and the deadline").
* **In-context capability boundaries.** When a request falls outside scope, say so explicitly and give the real path. Never produce an answer that *sounds* like completion ("Your appeal has been noted") when no action occurred.
* **State of the world after actions.** Confirm what actually happened, with an ID or receipt ("Refund R-1043 issued, arrives in 3–5 days"), and say what did *not* happen.
* **Disclose that it is AI** where users could think they are talking to a person. That is an EU AI Act transparency obligation for AI systems that interact with people (D9.6), and a trust requirement anywhere.
* **Knowledge boundaries.** State data freshness ("policies as of 1 Sep"), the sources it uses, and known weak areas.
* **Consistency.** Behaviour should match the stated limits. If the agent sometimes does X and sometimes refuses, users cannot form a correct mental model. Version changes that alter capabilities should be announced (like release notes).
* **Model and system cards** (D9.12) are the documentation-side counterpart of the same expectation-setting, aimed at deployers and auditors.

## Accessibility and multimodal (voice) interaction (D10.9)

**Accessibility baseline (screen UIs).** Follow WCAG 2.2. Streaming output must work with screen readers: announce updates politely (`aria-live="polite"`) and don't re-announce every token. Approval dialogs, stop buttons and citations must be keyboard-operable and properly labeled. Don't use colour alone to convey confidence ("red = low"). Give users time to read before auto-advancing, and offer plain-language summaries.

**Voice is a different medium**, not a chat UI read aloud:

* **Brevity and structure.** Listening is linear and working memory is small. Summarise first ("You have 12 transactions; the largest was $840 at…"), offer drill-down, and send long content to a screen (SMS or app link).
* **Confirmation by read-back** for anything consequential. "Transfer **five hundred** dollars from **checking** to **savings**. Say 'confirm' or 'change'." ASR errors on numbers and names are the main risk.
* **Barge-in.** Let the caller interrupt the TTS at any time. It is the voice equivalent of the stop button.
* **Turn-taking and latency.** Stream partial ASR, detect end-of-utterance well, and start TTS as soon as the first sentence is ready. Fill unavoidable tool latency with a short, honest progress cue ("Checking your account…").
* **Error recovery.** On low ASR confidence, re-prompt with a narrower question, or offer DTMF (keypad) input. After repeated failures, escalate to a human (Lesson 2) instead of looping.
* **Pronunciation and prosody.** Control how amounts, dates, IDs and brand names are spoken, and slow down for digits.
* **Inclusive input.** Support accents and speech differences (custom vocabulary and boosting help), let callers switch to text or keypad, and don't require exact command phrases.
* **Privacy.** Don't read sensitive data aloud without confirming the caller is in a private context, and mask it in transcripts (D8.5).

## Implementation walkthrough

**A progress and provenance event stream** that the UI renders as steps and citations:

```json
{"trace_id":"tr-7f3a","step":2,"of":4,"status":"done","kind":"tool",
 "label":"Searched policy corpus","args":{"query":"return window damaged"},
 "result_summary":"3 passages","citations":[{"doc":"returns-policy.pdf","page":2,"span":"§3.1"}]}
{"trace_id":"tr-7f3a","kind":"answer","confidence_band":"verified","unsupported_claims":[]}
```

**Confidence to presentation mapping** (the thresholds come from a calibration run on labeled data, not from intuition):

```python
def present(answer, score, unsupported):
    if unsupported:                 # any claim without a supporting passage
        return {"band": "needs_review", "highlight": unsupported}
    if score >= CAL_HIGH:           # e.g. empirical precision >= 95% on the calibration set
        return {"band": "verified"}
    if score >= CAL_LOW:
        return {"band": "check_key_facts"}
    return {"band": "abstain", "fallback": "escalate_or_ask"}
```

**Riva for a voice agent.** A Python sketch using the `nvidia-riva-client` package (API shapes per the Riva tutorials; check the exact names against your client version):

```python
import riva.client
auth = riva.client.Auth(uri="localhost:50051")            # or the hosted endpoint for Riva NIMs
asr = riva.client.ASRService(auth)
tts = riva.client.SpeechSynthesisService(auth)

# Read-back confirmation with SSML: slow down and emphasise the amount before an irreversible transfer
ssml = ('<speak>Transfer <prosody rate="85%"><emphasis>five hundred dollars</emphasis></prosody> '
        'from checking to savings. Say confirm, or change.</speak>')
for chunk in tts.synthesize_online(ssml, voice_name=VOICE, language_code="en-US", sample_rate_hz=22050):
    play(chunk.audio)                                    # stream: first audio before the full sentence is synthesized
```

## NVIDIA implementation

* **Riva ASR** (verified in Riva docs): streaming recognition with **intermediate transcripts** for low latency, **word-level confidences** and timestamps, **automatic punctuation** and **inverse text normalization**, speaker diarization, VAD-based and two-pass **end-of-utterance** detection, and customization through **word boosting** (for names, products, domain terms) and custom vocabularies/language models, across 20+ languages and multilingual models. Word-level confidence is what lets a voice agent re-prompt only the uncertain slot ("Did you say *fifteen* or *fifty*?").
* **Riva TTS**: **streaming** (online) synthesis, which returns audio chunks as they are generated so the first words play sooner, and offline synthesis. **SSML** support includes `prosody` (rate, pitch, volume), `phoneme` (custom pronunciation), `sub` (substitutions for acronyms and IDs) and `emphasis`.
* **Riva as NIMs.** ASR and TTS are available as NIM microservices and on build.nvidia.com's speech catalog (D7.8), so the same OpenAI-style deployment and monitoring practices apply.
* **Provenance.** NeMo Retriever reranking and grounded citations (D6.3, D6.12) and Guardrails fact-checking/hallucination rails (D9.8) supply the evidence that D10.4 displays. NeMo Agent Toolkit's profiler and traces (D3.7, D8.1) provide the step events a progress UI streams.
* **Nemotron reasoning on/off** (D7.9) affects *latency* in voice. Keep reasoning off, or use a small budget, for turn-taking responses, and push deep reasoning into background steps with a progress cue.

## Architecture and implementation trade-offs

| Option | Use when | Avoid when | Cost / latency |
|---|---|---|---|
| Plan + step list + claim-level citations | Knowledge work where users must verify (legal, finance, research) | Trivial single-step answers (noise) | UI work, plus small token overhead for citations |
| Raw reasoning trace | Developer debugging views | End-user verification, regulated content | Long, possibly unfaithful, may leak internal content |
| Numeric confidence % | A calibrated score and a numerate expert audience | Uncalibrated scores, or lay users | Needs calibration pipeline |
| Confidence bands + highlighted weak claims | Most user-facing products | Unless you can compute claim-level support | Retrieval-support checks per claim |
| Abstain / escalate on low confidence | High-stakes answers | Low-stakes chat where a hedged answer is fine | More human handling |
| Voice summary + drill-down + send to screen | Long lists, statements, options | Short answers | Extra turn, needs an SMS or app channel |
| Explicit read-back confirmation (voice) | Money, identity, irreversible actions | Every trivial turn (fatigue) | +1 turn |
| Barge-in enabled | Almost always | Short legally required disclosures (allow barge-in after them) | Needs echo cancellation and VAD tuning |

## Exam distinctions

* **"Show the full chain-of-thought for transparency."** For users, plan + tool calls + pinpoint citations + flagged unsupported claims beats a raw reasoning dump.
* **"Display the model's self-reported confidence."** Verbalised LLM confidence is poorly calibrated. Use calibrated signals, and use them to route, not just to display.
* **"99% agreement means oversight works."** High agreement with falling review time suggests automation bias. Measure with blind re-review and seeded errors.
* **"Add a disclaimer."** It is necessary in places, but it is never the *best* fix for over-trust or mistaken beliefs about capability.
* **Voice = read the chat answer aloud.** Long verbatim readouts, required exact phrases, and disabled barge-in are all anti-patterns.
* **Implied completion.** An out-of-scope request answered in language that sounds like success ("noted", "submitted") is an expectation failure. State the limit and the real path.
* **Colour-only confidence cues** fail accessibility. Pair colour with text and icons.
* **Treating Riva as the "agent".** Riva is the speech layer (ASR/TTS). Dialog logic, tools and oversight still live in the agent and orchestration layers.

## Technical self-assessment

1. Underwriters approve an agent's risk ratings 99% of the time, median review time fell from 90 s to 9 s, and QA finds approved ratings built on a misread revenue figure. Give three changes.
   <details><summary>Answer</summary>(1) Show the evidence the rating depends on (source figures with links, highlighting the extracted revenue number) and flag fields with weak extraction confidence. (2) Route low-confidence or unusual cases to a deeper review with the recommendation hidden until the key fields are checked. (3) Measure oversight quality with blind re-review of a sample and seeded errors, and track agreement and review time per reviewer. A constant confidence badge or a generic disclaimer would not help.</details>
2. A benefits assistant answers "Your appeal has been noted" to users who describe their appeal, although it cannot file appeals. What is the root cause, and what is the fix?
   <details><summary>Answer</summary>An expectation and capability-boundary failure. The response implies an action that did not happen. Fix: state scope during onboarding, recognise out-of-scope intents, and reply explicitly that it cannot file ("I can't submit appeals. Here's the form, the deadline, and how to submit"). Add regression tests to confirm it never uses completion language without an executed action.</details>
3. Your Riva-based phone agent mishears "fifteen" as "fifty" on transfers. Which two Riva capabilities and which UX pattern address it?
   <details><summary>Answer</summary>Use word-level confidence from Riva ASR to detect the uncertain token and re-prompt just that slot (or offer keypad entry), and improve recognition of expected terms (word boosting and custom vocabulary where relevant). UX pattern: an explicit read-back confirmation before executing, using SSML (prosody/emphasis) to slow down and stress the amount, with barge-in so the caller can correct it immediately.</details>

## Applied exam analysis

**Existing course bank Q29 · D10.4.** A cloud-cost agent investigates spending anomalies and recommends actions such as resizing instances. Its explanation panel shows raw tool-call JSON and API responses. Finance managers, the main users, say they cannot tell why a recommendation was made, while platform engineers find the panel useful. Which change BEST serves both groups?

- **A.** Replace the panel with a model-written paragraph explaining its reasoning, since natural language is easier for finance managers to read
- **B.** Keep the raw JSON panel but add a glossary page that explains each API field name so finance managers can interpret the output
- **C.** Lead with a plain-language summary (cost driver, data used, expected saving) and let users expand the exact tool calls beneath it
- **D.** Build separate agents for finance and engineering users, each with its own explanation format and recommendations

**Answer: C.** Explanations should be layered by audience: a readable summary grounded in the actual evidence first, with the verifiable detail (exact tool calls and results) available on demand. Both groups get what they need from the same run.

- **A:** A free-form paragraph can drift from what actually happened and removes the detail that engineers use to verify.
- **B:** A glossary still forces finance managers to read raw JSON to understand a recommendation.
- **D:** Duplicate agents add cost and can diverge; the problem is presentation, not the agent.

## References

* NVIDIA Riva ASR overview (streaming, word confidences, punctuation, EOU, diarization): https://docs.nvidia.com/deeplearning/riva/user-guide/docs/asr/asr-overview.html
* NVIDIA Riva ASR customization (word boosting, custom vocabulary): https://docs.nvidia.com/deeplearning/riva/user-guide/docs/asr/asr-customizing.html
* NVIDIA Riva TTS basics and SSML customization (streaming synthesis; prosody, phoneme, sub, emphasis): https://docs.nvidia.com/deeplearning/riva/user-guide/docs/tutorials/tts-basics-customize-ssml.html
* NVIDIA Riva TTS overview: https://docs.nvidia.com/deeplearning/riva/user-guide/docs/tts/tts-overview.html
* Guo et al. (2017), "On Calibration of Modern Neural Networks": https://arxiv.org/abs/1706.04599
* Kadavath et al. (2022), "Language Models (Mostly) Know What They Know": https://arxiv.org/abs/2207.05221
* Xiong et al. (2023), "Can LLMs Express Their Uncertainty? An Empirical Evaluation of Confidence Elicitation in LLMs": https://arxiv.org/abs/2306.13063
* Parasuraman & Riley (1997), "Humans and Automation: Use, Misuse, Disuse, Abuse": https://doi.org/10.1518/001872097778543886
* Amershi et al. (2019), "Guidelines for Human-AI Interaction": https://www.microsoft.com/en-us/research/publication/guidelines-for-human-ai-interaction/
* W3C WCAG 2.2: https://www.w3.org/TR/WCAG22/
* Mitchell et al. (2019), "Model Cards for Model Reporting": https://arxiv.org/abs/1810.03993
