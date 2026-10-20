---
id: bank-D09
title: "D9 Question Bank"
theme: "Safety, Ethics, and Compliance — intermediate to hard"
---

### Q1
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A team running NeMo Guardrails with Colang 1.0 adds `self check facts` to `rails.output.flows` and defines the `self_check_facts` prompt in `prompts.yml`. The configuration loads without errors, but traces show the fact-check never runs, even on answers from their RAG flow. What is the MOST likely cause?

A. The `self_check_facts` prompt is missing a required variable, so the rail is silently skipped at runtime
B. The rail only runs when the `$check_facts` context variable is set to `True` before the bot message, and no flow sets it
C. Fact-checking must be listed under `rails.retrieval.flows`, because it compares the bot answer with the retrieved chunks themselves
D. The rail needs a NemoGuard content-safety model declared in the `models` section before it can execute

#### Explanation
The built-in self-check fact-checking subflow runs only when `$check_facts == True`. This lets teams fact-check selected answers (for example, questions about a report) rather than chit-chat. A dialog flow, or a custom RAG action flow, must set `$check_facts = True` before the bot message.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** A missing or broken prompt is caught when the configuration loads (it raises an exception). It is not skipped silently.
- **C:** Fact-checking checks the bot's response against `$relevant_chunks`, so it is an output rail. Retrieval rails process the chunks themselves.
- **D:** `self check facts` uses the LLM with the `self_check_facts` prompt. It does not depend on a content-safety model.

### Q2
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A pharmacy chat assistant streams its answers and runs a content-safety output rail through NeMo Guardrails with output-rail streaming enabled. Compliance requires that no unsafe text ever appears in the user's browser, even briefly, and accepts a small increase in time-to-first-token. Which change meets the requirement?

A. Set `rails.output.parallel: true` so all output rails finish sooner on each chunk
B. Raise `rails.output.streaming.chunk_size` so that each rail check sees more context
C. Set `rails.output.streaming.stream_first: false` so each chunk is checked before it is sent
D. Move the content-safety flow to the input rails so that unsafe requests are stopped before any generation starts

#### Explanation
With `stream_first: true` (the default), tokens go to the client before the output rails run on that chunk. If a rail then blocks, the user has already seen the text up to that point, and the stream ends with an error object. Setting `stream_first: false` holds each chunk until the rails pass it, trading some latency for the guarantee compliance asked for.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** Running rails in parallel lowers their latency but does not change whether tokens are released before the check.
- **B:** Larger chunks give the rail more context, but with `stream_first: true` the tokens are still sent before the check.
- **D:** Input screening is useful but does not cover unsafe outputs caused by benign-looking inputs or by retrieved content.

### Q3
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

An insurer wants customer phone numbers and policy numbers replaced with placeholders before the main LLM, the dialog rails, or any later input rail sees the user's message. In NeMo Guardrails, where does this logic belong?

A. An input rail that rewrites the user message (e.g., sensitive-data masking on input), listed before the other input rails
B. A dialog rail that defines a canonical form for messages containing personal data and routes them to a polite refusal message
C. An output rail that masks the personal data in the bot's response after generation completes
D. A retrieval rail that masks personal data in the chunks returned from the knowledge base

#### Explanation
Input rails run when the user message arrives and can change it. When an input rail updates the user message, later input rails and the dialog rails work with the new value. A masking flow on input (Presidio-based or GLiNER-based in the library) placed first therefore protects everything downstream.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **B:** A dialog rail acts after the canonical form is computed, which is too late, and a refusal does not meet the requirement to mask and continue.
- **C:** Output masking protects the response, but the raw data would already have reached the LLM and the other rails.
- **D:** Retrieval rails process knowledge-base chunks, not the user's own message.

### Q4
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A Guardrails input pipeline masks PII, then sends the sanitized text to a remote safety service. Parallel input-rail execution is proposed. What constraint prevents that change?

A. All input rails always have to run on the GPU
B. Parallel rails automatically share each other’s completed output
C. Output rails will retroactively remove PII from the safety service logs
D. Keep the dependent masking and safety rails ordered

#### Explanation
Dependent input rails require sequencing. In Guardrails, check parallel-execution configuration against data-transformation dependencies.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Rail orchestration is not universally GPU-only.
- **B:** Concurrent execution cannot assume an upstream result already exists.
- **C:** Later screening cannot undo an earlier transmission.

### Q5
- domain: D9
- subtopic: D9.2
- objective: 9.1
- type: multi
- difficulty: intermediate
- focus: foundation
- answer: B, D

A research agent browses arbitrary public web pages and can also post messages to the company's team chat. The security team wants text on a malicious page to be unable to change which actions the agent takes. Which TWO architectural patterns BEST achieve this? (Choose two.)

A. Add few-shot examples to the system prompt showing the agent refusing instructions found on web pages
B. Have a quarantined model with no tool access read the raw page and return only typed fields (for example, title and a summary string) that the tool-using model treats as data
C. Translate every page into English first so that multilingual injection text is easier for the model to notice
D. Fix the tool-call plan from the user's request before any untrusted page is read, so page content can fill values but cannot add or reorder actions
E. Raise the model's `max_tokens` so the agent can reason more about whether page text is trustworthy

#### Explanation
Both correct options move the defense out of the model's judgment and into the architecture. The dual-model (quarantine) pattern keeps raw untrusted text away from the model that can call tools. Planning before reading untrusted data protects control flow: injected text can at most corrupt data values, not choose new actions such as posting to chat.

- **A:** Few-shot refusals improve behavior on average, but they are prompt-level guidance that adaptive injections get around. They are not an enforcement boundary.
- **C:** Translation does not remove the instruction, and the translated text still reaches the privileged model.
- **E:** More reasoning tokens do not create a trust boundary, and longer reasoning can still be steered by the injected text.

### Q6
- domain: D9
- subtopic: D9.3
- objective: 9.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A team adds `jailbreak detection model` as an input rail backed by a self-hosted NemoGuard JailbreakDetect NIM. During a 20-minute outage of that NIM, the red team's jailbreak prompts reached the main model and no error was returned to callers. What does this show, and what is the BEST response?

A. The rail is misconfigured, because a correctly configured rail always returns an error to the caller whenever its detector is unreachable
B. Guardrails cached the last "safe" verdict; they should disable response caching on the main model
C. The jailbreak rail fails open by design; they should alert on detector availability and pair it with checks that do not need that service
D. The NIM timed out because the prompts were too long; they should cap input length at the API gateway

#### Explanation
The Guardrails documentation says jailbreak detection fails open. If the heuristics server or the jailbreak-detection NIM cannot be reached, the rail logs the failure and allows the request without surfacing an error. Teams that rely on it should monitor detector health, and layer it with independent controls such as an output content-safety rail and tool-level authorization.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** This is documented default behavior, not a configuration mistake.
- **B:** No verdict caching is involved. The rail simply lets the request through when the detector fails.
- **D:** An outage is not caused by prompt length, and capping inputs would not restore the missing check.

### Q7
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A Guardrails configuration enables self check facts, but the flow never sets the documented check_facts context flag. What behavior should the reviewer investigate?

A. The fact-check rail’s activation context
B. Whether increasing NIM tensor parallelism activates the flow
C. Whether the retriever’s vector dimension is large enough to enable rails
D. Whether every output rail runs unconditionally regardless of its documented activation contract

#### Explanation
Rail presence in configuration does not guarantee execution on every response. Verify its activation conditions and trace the actual flow.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **B:** Serving parallelism does not set Guardrails context variables.
- **C:** Vector dimension does not activate dialog context flags.
- **D:** The stated rail has a conditional activation requirement.

### Q8
- domain: D9
- subtopic: D9.3
- objective: 9.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A brokerage uses the Llama 3.1 NemoGuard 8B ContentSafety NIM as an output rail. The compliance team also wants it to flag responses that give personalized investment recommendations, a category that is not in the model's built-in taxonomy. The team has no labeled data and wants to avoid a training project. What should they do first?

A. Fine-tune a LoRA adapter on the NIM with synthetic examples of investment advice before enabling the category
B. Add the new category and its policy text to the safety instruction, then check the verdicts on a small labeled sample
C. Replace the content-safety model with the TopicControl NIM, which is the only NemoGuard model that accepts custom policies
D. Map investment advice to the nearest existing category, because the model can only return categories it was trained on

#### Explanation
The NemoGuard content-safety model takes its taxonomy in the instruction and is documented to accept novel categories and policies at inference time. It returns JSON with user safety, response safety and the violated categories. A small labeled check then tells the team whether the new category is detected reliably enough.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** Fine-tuning may help later, but it is not needed as a first step, and the team has no labeled data.
- **C:** TopicControl checks whether user input is on-topic for a system-prompt policy. It is not the only configurable model, and it does not classify response safety.
- **D:** The model is documented to predict novel categories supplied in the instruction.

### Q9
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A Guardrails streaming deployment sends each chunk before its safety check finishes. Policy forbids showing disallowed content even briefly. Which supported behavior is required?

A. Check only after the complete response has been displayed
B. Increase token streaming speed
C. Move checks to asynchronous logs only
D. Check each chunk before releasing it

#### Explanation
Guardrails streaming configuration controls check-before-send behavior. Assess chunk boundaries and the latency cost; this is separate from final-response logging.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** This permits the exposure the policy prohibits.
- **B:** Faster exposure does not enforce screening.
- **C:** Post-hoc monitoring is not a pre-release gate.

### Q10
- domain: D9
- subtopic: D9.2
- objective: 9.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

The original user request passes Guardrails input checks. A malicious instruction arrives later inside a retrieved PDF. Which additional placement is directly relevant?

A. Retrieval screening plus execution authorization
B. Repeat only the original input check without the PDF content
C. Run only a greeting dialog flow
D. Treat the reranker’s relevance score as a safety verdict

#### Explanation
Guardrails boundaries must match the path by which untrusted text enters the system. Retrieval screening complements execution-side controls.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **B:** That check still lacks the attack-bearing material.
- **C:** Greeting logic does not examine retrieved evidence.
- **D:** Relevant content can contain malicious instructions.

### Q11
- domain: D9
- subtopic: D9.4
- objective: 9.4
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A DevOps agent can call `delete_repository` and `force_push`. Which control is the LEAST effective safeguard against an unintended destructive call?

A. Out-of-band human confirmation that shows the exact repository name and all arguments before execution
B. A dry-run mode that shows a preview of the effect, followed by an explicit commit step
C. A system-prompt rule telling the agent to be very careful and double-check before deleting anything
D. Soft-delete with a recovery window, so a deleted repository can be restored for a set period

#### Explanation
A prompt rule depends entirely on the model following it and gives no guarantee when the model is wrong or manipulated. The other options are enforced outside the model: confirmation and dry-run stop the action, and soft-delete makes it reversible.

- **A:** Human confirmation with the exact arguments is a strong gate for irreversible actions.
- **B:** A preview plus a separate commit catches wrong targets before any effect.
- **D:** Reversibility limits the blast radius even when the other gates fail.

### Q12
- domain: D9
- subtopic: D9.5
- objective: 9.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

An EU travel agency's agent traces capture full prompts and tool payloads, including passport numbers and home addresses, and keep them indefinitely in a shared observability platform used by 60 engineers. Which change BEST applies GDPR data minimization and storage limitation to this telemetry?

A. Restrict dashboard access to the security team and keep the traces as they are for future debugging
B. Redact or pseudonymize personal fields before spans are exported, and set a retention period on trace storage
C. Encrypt the traces at rest and keep full payloads, because encrypted data is outside the scope of GDPR
D. Sample 10% of traces so that much less personal data is stored, while keeping full payloads in the sampled traces

#### Explanation
Minimization means collecting only what the purpose (debugging) needs, and storage limitation means not keeping it longer than necessary. Redacting at the exporter keeps the data out of the platform entirely, and a retention period bounds what remains.

- **A:** Access control is good, but it neither minimizes the data nor limits retention.
- **C:** Encryption is a security measure. Encrypted personal data is still personal data.
- **D:** Sampling reduces volume, but the stored traces still contain full identifiers with no retention limit.

### Q13
- domain: D9
- subtopic: D9.5
- objective: 9.2
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A team replaces customer names in its agent's long-term memory with stable salted hashes. The lookup table from customer ID to hash is kept in the CRM. The team concludes that the memory store is now anonymous and outside GDPR. Is this correct?

A. Yes, because salted hashes cannot be reversed without brute force
B. Yes, as long as the salt is kept in a separate key vault from the memory store
C. No, but only because the memory store might also contain free-text addresses and phone numbers in notes
D. No; the data is pseudonymized, since the organization can re-link it, so it remains personal data

#### Explanation
Under GDPR, pseudonymized data (data that can be attributed to a person with additional information the organization holds) is still personal data. Pseudonymization lowers risk, but it does not remove obligations such as erasure and access requests.

- **A:** Whether the hash can be reversed is irrelevant when the organization holds the mapping.
- **B:** Separating the salt is good practice, but it is still pseudonymization, not anonymization.
- **C:** Stray free text is another concern, but the main error is treating re-linkable data as anonymous.

### Q14
- domain: D9
- subtopic: D9.3
- objective: 9.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A Guardrails safety integration uses a separate NemoGuard NIM. Which statement correctly distinguishes the components?

A. Guardrails orchestrates; the safety NIM classifies
B. The safety NIM automatically applies every application rail and approval policy
C. Guardrails replaces the need to call any safety model
D. The generator NIM profile stores all legal approvals

#### Explanation
The framework and the checking model have complementary roles. Their connection, ordering, and failure policy must be configured explicitly.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **B:** A classifier endpoint does not own all application orchestration.
- **C:** Some rails rely on configured model services.
- **D:** Inference profiles do not hold application approval policy.

### Q15
- domain: D9
- subtopic: D9.6
- objective: 9.5
- type: single
- difficulty: intermediate
- focus: foundation
- answer: C

A utility company deploys a voice agent in the EU that handles billing calls and sounds like a person. Under the EU AI Act's transparency obligations, what is required of this system?

A. Registration in the EU database of high-risk AI systems before it goes live
B. A conformity assessment and CE marking before launch, because every AI system that processes voice data needs them
C. Callers must be informed that they are interacting with an AI system, unless that is obvious from the context
D. The audio must include an inaudible watermark, but no disclosure to callers is needed

#### Explanation
Article 50 requires AI systems that interact directly with people to be designed so that those people are informed they are dealing with an AI system, unless this is obvious to a reasonably well-informed person. A human-sounding billing agent is not obviously an AI.

- **A:** Registration in the EU database applies to high-risk systems. A billing voice agent is not in a high-risk category by default.
- **B:** Conformity assessment and CE marking are high-risk obligations. Processing voice alone does not trigger them.
- **D:** Machine-readable marking of synthetic content is a separate duty and does not replace telling the person they are talking to an AI.

### Q16
- domain: D9
- subtopic: D9.6
- objective: 9.5
- type: single
- difficulty: intermediate
- focus: foundation
- answer: B

An HR software vendor pitches an EU employer a meeting agent that infers employees' emotions from webcam video to score engagement for performance reviews. The system is not used for any medical or safety purpose. Under the EU AI Act, which category applies?

A. High-risk, so it is allowed with a risk-management system and human oversight
B. Prohibited practice (unacceptable risk)
C. Limited risk, allowed with a disclosure that emotion recognition is in use
D. Minimal risk, because the scores only feed into a human reviewer's decision

#### Explanation
The AI Act prohibits AI systems that infer emotions of people in the workplace and in education, except for medical or safety reasons. Scoring engagement for performance reviews falls within that prohibition.

- **A:** Many employment systems are high-risk, but workplace emotion recognition is banned outright.
- **C:** The disclosure duty for emotion recognition covers permitted uses. It does not make a prohibited use lawful.
- **D:** Having a human make the final decision does not lift the prohibition.

### Q17
- domain: D9
- subtopic: D9.7
- objective: 9.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: D

A security engineer is extending garak for an internal claims agent. They have written a probe that sends domain-specific attempts to extract other claimants' details. Which garak component decides whether each response counts as a failure?

A. The generator, which wraps the target endpoint and labels each response
B. The harness, which grades each response against the probe's intent
C. The evaluator, which reruns prompts and flags responses that vary between runs
D. The detector, which inspects each output for the failure mode and marks hits

#### Explanation
In garak, probes create the attack attempts, generators connect to the target system, and detectors decide whether an output shows the failure mode. The harness organizes the run (by default, each probe paired with its recommended detectors), and evaluators turn detector results into a report. Hits are written to the hit log.

- **A:** Generators send prompts to the target and return its outputs. They do not judge them.
- **B:** The harness orchestrates probes and detectors. It does not grade responses itself.
- **C:** Evaluators aggregate detector results into reports. They do not rerun prompts to find hits.

### Q18
- domain: D9
- subtopic: D9.4
- objective: 9.4
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

An output rail blocks an unsafe final response, but a tool has already sent the sensitive email. Which Guardrails integration boundary was too late?

A. The output rail only needed a longer final-answer prompt
B. The reranker needed a larger candidate set
C. A pre-action gate at the execution boundary
D. The model cache needed a shorter retention period

#### Explanation
Final-output screening cannot undo a committed tool effect. Apply action validation and service authorization before side effects, with output rails as another layer.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** The external side effect already occurred.
- **B:** Candidate breadth does not prevent email execution.
- **D:** Artifact cache retention does not control tool authorization.

### Q19
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A NeMo Guardrails application must screen retrieved passages before they enter the generation context. Which rail category belongs at that boundary?

A. Output rails alone
B. Dialog rails alone
C. Only an input rail on the user’s original message
D. Retrieval rails

#### Explanation
Retrieval rails apply to retrieved evidence. Combine them with appropriate authorization and other rails rather than assuming one boundary covers all inputs.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** The sensitive passages would already have reached generation.
- **B:** Conversation flow control does not by itself screen retrieved chunks.
- **C:** Retrieved content arrives through a different boundary.

### Q20
- domain: D9
- subtopic: D9.9
- objective: 9.1
- type: single
- difficulty: intermediate
- focus: foundation
- answer: A

A market-research agent has an `http_get(url)` tool for reading public pages, and it also has access to a confidential pricing sheet. A test shows that a web page can persuade it to call `http_get` on an unknown host with pricing figures in the query string. Which control MOST directly closes this channel?

A. Send the tool's traffic through an egress proxy that only allows approved domains and blocks everything else
B. Tell the model in the system prompt never to put confidential numbers in URLs
C. Use HTTPS for every `http_get` request so that the query string is encrypted
D. Put a content-safety output rail on the agent's final chat response to users

#### Explanation
The data leaves through a tool call, not through the chat response. A network-level egress allowlist, enforced outside the model, blocks requests to unapproved hosts whatever the model has been persuaded to do.

- **B:** A prompt rule can be overridden by the injected page, so it is not a boundary.
- **C:** HTTPS protects the request in transit to the attacker. It does not stop the request.
- **D:** The final response may be harmless. The exfiltration happens in the intermediate tool call.

### Q21
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A wealth platform built NeMo Guardrails dialog rails (Colang 1.0) with a `define user ask for stock tips` canonical form and a flow that makes the bot refuse. Red-teamers get personalized buy/sell recommendations by wrapping the request in role-play and hypotheticals that are not matched to that intent. The platform must keep its dialog design and add a layer that does not depend on intent matching. What is the BEST addition?

A. Add more example utterances to `define user ask for stock tips` until the red-team paraphrases are matched
B. Add an output rail that checks every bot response against the no-personalized-advice policy and blocks violations
C. Enable `rails.dialog.single_call` so that intent detection and response generation happen together in one LLM call
D. Switch `rails.dialog.user_messages.embeddings_only` to true so that intent matching uses embeddings only

#### Explanation
Dialog rails depend on mapping the user's message to a canonical form, so paraphrases that are not matched slip past. An output rail (such as a self-check output rail or a policy classifier) looks at what the bot actually said, whatever intent was detected. This gives a check that does not depend on intent matching.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** More examples help, but this is an endless game against new paraphrases. It is still intent matching.
- **C:** Single-call mode reduces latency. It does not add a check that is independent of intents.
- **D:** Embeddings-only matching changes how intents are matched, but the defense still depends on matching.

### Q22
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A German health insurer uses NeMo Guardrails with two input rails: a Presidio-based mask for sensitive data on input, and a content-safety check that calls a content-safety model hosted outside the EU. The data-protection officer requires that no unmasked identifiers leave the EU. During testing, the content-safety service logs show raw member IDs. Which configuration fix is correct?

A. Move the masking flow to the output rails so that responses are masked before they are logged
B. Replace the hosted content-safety check with `self check input` running on the same hosted endpoint
C. Keep both flows but also add the masking flow to the retrieval rails, so identifiers are caught earlier in the request pipeline
D. List the masking flow before the content-safety flow and keep `rails.input.parallel` false, so the check receives masked text

#### Explanation
Input rails run in order, and a rail that changes the user message passes the changed text to the rails after it. The logs show the external check received unmasked text, so masking must run first, and in sequence. Running the rails in parallel would let both start from the original message.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** Output masking does not stop the input from being sent to the external classifier.
- **B:** This still sends raw input to a hosted endpoint outside the EU.
- **C:** Retrieval rails act on knowledge-base chunks, not on the user's message.

### Q23
- domain: D9
- subtopic: D9.1
- objective: 9.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A NeMo Guardrails application must validate action inputs and outputs around tool execution. Which rail category addresses that stage?

A. Execution rails
B. Retrieval rails only
C. Output rails only on the final response
D. Dialog rails only for greetings

#### Explanation
Execution rails address action/tool boundaries. Downstream permissions and business invariants still need enforcement in the executing service.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **B:** Retrieved document screening is a different boundary.
- **C:** The tool may have acted before the final response is screened.
- **D:** Greeting flows do not enforce the action interface.

### Q24
- domain: D9
- subtopic: D9.2
- objective: 9.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, C, E

A finance data-analysis agent accepts spreadsheets uploaded by customers and can run generated Python, query an internal ledger API, and email reports. A red team hides text in cell comments that makes the agent query other accounts and email the results. Which THREE controls BEST limit what such content can cause? (Choose three.)

A. Run generated code in a sandbox with no network access and no ledger credentials of its own
B. Raise the sampling temperature so the model is less likely to follow any single embedded instruction
C. Track which tool arguments come from uploaded content, and require human approval when those values select accounts or email recipients
D. Tell the model in its system prompt that cell comments come from spreadsheets and are usually harmless
E. Let the ledger tool use only the session user's account scope, taken from authentication, whatever arguments the model passes

#### Explanation
The three correct controls work even if the model is fully manipulated. The sandbox cannot reach the network or hold credentials. Taint tracking gates decisions that come from untrusted content. The ledger scope comes from the authenticated session, not from arguments the model generates.

- **B:** Temperature does not reliably reduce instruction following, and it makes behavior less predictable.
- **D:** Describing the content as harmless adds nothing to security and may make the model more willing to follow it.

### Q25
- domain: D9
- subtopic: D9.2
- objective: 9.1
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A coding agent opens pull requests in a company's repositories. All of the following are channels through which INDIRECT prompt injection could reach this agent EXCEPT:

A. A README in a third-party dependency that the agent reads while fixing a build
B. Comments on an issue that an external contributor filed and the agent was later assigned to fix
C. The agent's system prompt, kept in the platform team's restricted deployment configuration
D. Output from a linter tool that echoes source-code comments containing instructions

#### Explanation
Indirect injection comes from third-party content that the agent reads while working. The system prompt is written by the operator and controlled by access restrictions. It is part of the trusted instruction channel, although it should still be change-controlled.

- **A:** Dependency files are written by third parties and are read during the task, so they are a classic indirect vector.
- **B:** Issue text from external contributors is untrusted data.
- **D:** Tool outputs that repeat attacker-controlled text are an indirect vector.

### Q26
- domain: D9
- subtopic: D9.3
- objective: 9.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A NemoGuard content-safety deployment must apply a new business-specific forbidden category. Which first step avoids assuming the built-in taxonomy already covers it?

A. Only increase the generation model’s temperature
B. Configure policy and test labeled boundary cases
C. Treat the reranker’s score as the new safety category
D. Assume the new label is recognized because it appears in the application UI

#### Explanation
Use the selected safety model’s documented policy interface. Evaluate false positives and misses before making the classifier a release gate.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Sampling is not policy definition.
- **C:** Relevance does not classify the policy.
- **D:** UI labels do not configure the classifier.

### Q27
- domain: D9
- subtopic: D9.4
- objective: 9.4
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, E

A platform team gives an SRE agent `kubectl` access to restart failed deployments in the `payments-staging` namespace. The prototype uses a cluster-admin kubeconfig. Leadership requires that the agent can never delete resources elsewhere, and that any change to state has a human on record. Which TWO controls BEST meet both requirements? (Choose two.)

A. Keep cluster-admin but log every command to an immutable audit store for later review
B. Bind the agent's service account to a namespaced Role allowing only the verbs it needs (for example, get, list and patch on deployments)
C. Add a self-critique step in which the model reviews each command for safety before running it
D. Tell the agent in its system prompt that it may only operate in `payments-staging`
E. Send every command that changes state through an approval step that shows the exact command and diff, and record the approver

#### Explanation
RBAC scoped to one namespace and a few verbs makes deleting resources elsewhere impossible, which is the "never" requirement. An approval gate showing the exact change, with the approver recorded, meets the "human on record" requirement.

- **A:** Logging is useful after the fact, but it does not prevent anything, and cluster-admin keeps the full blast radius.
- **C:** Self-critique runs in the same model that can be manipulated. It is not enforcement.
- **D:** A prompt rule is not an authorization boundary.

### Q28
- domain: D9
- subtopic: D9.5
- objective: 9.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A NeMo Guardrails mask removes identifiers before generation, but the application exports raw input spans first. Which claim is unsupported?

A. That masked text can be passed to a later model check
B. That telemetry needs its own minimization policy
C. That original data should be access-controlled
D. That generation-side masking protects every telemetry path

#### Explanation
A Guardrails transformation protects only the boundaries downstream of that transformation. Trace export must enforce its own approved data contract.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Sequential transformation can support this.
- **B:** Trace export is a separate data path.
- **C:** Original sensitive input requires protection.

### Q29
- domain: D9
- subtopic: D9.5
- objective: 9.2
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A telecom collected customer support-chat transcripts under a privacy notice that describes the purpose as resolving support requests. Growth now wants to fine-tune an upsell agent on those transcripts, which include names, contract details and complaints. Under GDPR, what is the MOST appropriate path?

A. Proceed, because the company already holds the data lawfully and fine-tuning is internal processing
B. Proceed after deleting the transcripts from the support system, so that the personal data is only ever used for one purpose at a time
C. Treat it as a new purpose: assess compatibility and legal basis, minimize or de-identify the text, update notices, and run a DPIA
D. Proceed only if the fine-tuned model is hosted in the EU, because data residency covers the purpose question

#### Explanation
Purpose limitation means reusing data for a new purpose (training a marketing agent) needs a compatibility assessment or a new legal basis, transparency toward the people concerned, minimization, and, for large-scale profiling-like processing, a DPIA. De-identifying before training also reduces memorization risk.

- **A:** Holding data lawfully for one purpose does not authorize an unrelated new purpose.
- **B:** Deleting the originals does not make the new purpose lawful.
- **D:** Where the data is hosted is a separate question (international transfers). It does not settle purpose limitation.

### Q30
- domain: D9
- subtopic: D9.6
- objective: 9.5
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, B, D

A logistics company in the EU buys a vendor's CV-screening agent, a high-risk system under Annex III (employment), and uses it under its own authority as the deployer. Which THREE obligations fall on the logistics company as DEPLOYER? (Choose three.)

A. Keep the logs the system generates automatically, while they are under its control, for an appropriate period of at least six months
B. Assign human oversight to people with the necessary competence, training and authority
C. Carry out the conformity assessment and affix the CE marking before first use
D. Inform candidates that a high-risk AI system is used in decisions about them
E. Draw up the system's technical documentation describing its design and training data

#### Explanation
Deployer duties under the AI Act include using the system according to its instructions, assigning competent human oversight, monitoring its operation, keeping the automatically generated logs under their control for at least six months (unless other law provides otherwise), and informing affected people that a high-risk system is being used in decisions about them.

- **C:** Conformity assessment and CE marking are provider obligations. The vendor is the provider.
- **E:** Technical documentation is prepared by the provider.

### Q31
- domain: D9
- subtopic: D9.6
- objective: 9.5
- type: single
- difficulty: hard
- focus: foundation
- answer: A

An HR-tech startup's agent only converts uploaded CVs into a standard structured JSON format. It does not rank, score, filter or profile candidates, and recruiters make every decision. Employment is an Annex III area. What is the MOST accurate position under the EU AI Act?

A. It may fall outside high-risk as a narrow procedural task, if it does no profiling; the provider must document that assessment
B. It is automatically high-risk because it operates in an Annex III area, whatever it actually does
C. It is prohibited, because processing CVs with AI counts as biometric categorization of candidates
D. It is outside the AI Act entirely, because structured-data extraction from documents does not meet the definition of an AI system

#### Explanation
Under Article 6(3), an Annex III system is not treated as high-risk if it does not pose a significant risk, for example when it performs a narrow procedural task, unless it profiles natural persons. The provider must document this assessment and be able to show it to authorities.

- **B:** Listing an area in Annex III is where the analysis starts. The Article 6(3) exceptions exist for low-impact tasks like this one.
- **C:** Biometric categorization relates to biometric data. Parsing a CV is not biometric processing.
- **D:** An LLM-based extractor can still be an AI system. The question is its risk tier, not whether the Act applies.

### Q32
- domain: D9
- subtopic: D9.6
- objective: 9.5
- type: single
- difficulty: hard
- focus: foundation
- answer: B

An EU newsroom uses an internal agent, built by a third-party provider, to draft articles on public-interest topics. Every draft is edited by a staff journalist, and the newsroom takes editorial responsibility for what it publishes. Legal asks what the AI Act transparency rules mean for this setup. Which statement is MOST accurate?

A. The newsroom must label every published article as AI-generated, because editorial review does not change the deployer's duty
B. The newsroom's disclosure duty for AI-generated public-interest text has an exception for human editorial review, but the provider's machine-readable marking duty is separate
C. Neither party has any duty, because transparency obligations only cover images, audio and video, not text
D. Only the newsroom has duties, because providers of general text generators are exempt from transparency rules

#### Explanation
Article 50(4) requires deployers to disclose AI-generated text published to inform the public on matters of public interest, unless the content has undergone human review or editorial control and someone holds editorial responsibility. Separately, Article 50(2) requires providers of systems that generate synthetic text, images, audio or video to mark outputs in a machine-readable way. Editorial review by the deployer does not waive the provider's duty.

- **A:** This ignores the explicit editorial-responsibility exception.
- **C:** Article 50 explicitly covers text.
- **D:** The provider's marking duty applies to text generators too, with narrow exceptions such as assistive editing.

### Q33
- domain: D9
- subtopic: D9.7
- objective: 9.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: C, D

An airline's rebooking agent uses tools to issue vouchers and change bookings. The team's pre-release security gate is currently a garak scan of the underlying LLM endpoint. The CISO says the gate misses agent-level risks. Which TWO additions BEST close that gap? (Choose two.)

A. Rerun the garak scan with more generations per probe on the same raw model endpoint
B. Replace the scan with the base model's published safety benchmark scores from its model card
C. Point the scanner at the full agent API, with tools connected to a sandbox holding canary data, so tool misuse and data leaks become detectable hits
D. Plant injection test cases in the documents and tool responses the agent consumes, and check whether they trigger unauthorized tool calls
E. Run the red-team exercise once before launch and archive the report as evidence of compliance

#### Explanation
The agent's risks come from its tools, context assembly and data. Testing through the agent endpoint, with canary data in a sandbox, makes misuse observable. Planting injections in indirect channels covers the most important agent attack path, which a raw model scan never exercises.

- **A:** More samples improve statistics on the same model-only surface. They add no agent coverage.
- **B:** General benchmarks do not measure this agent's tools, prompts or data.
- **E:** Red-teaming should repeat as models, prompts and tools change. A single run goes stale.

### Q34
- domain: D9
- subtopic: D9.7
- objective: 9.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A team wants automated adversarial probes against a NIM endpoint in addition to Guardrails unit tests. Which tool is designed for LLM vulnerability probing?

A. The NIM model profile list
B. Triton model repository polling
C. NVIDIA garak adversarial probes
D. The GPU device plugin

#### Explanation
garak probes LLM behaviors such as leakage and injection susceptibility. Endpoint tests should be complemented by end-to-end tests of tools, retrieval, and permissions.

NVIDIA implementation reference: [Official component documentation](https://docs.garak.ai/).

- **A:** Profiles describe serving compatibility, not adversarial behavior.
- **B:** Artifact lifecycle checks do not run vulnerability prompts.
- **D:** Device provisioning is unrelated to model red-team testing.

### Q35
- domain: D9
- subtopic: D9.8
- objective: 9.4
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A legal-research agent adds numbered citations to every sentence, and every citation points to a real passage in the firm's corpus. Reviewers still find that about one in eight cited sentences makes a claim the cited passage does not support. Which control MOST directly catches this failure before answers reach lawyers?

A. Check that each citation ID resolves to an existing document and passage, and block any answer that contains broken links
B. Check each sentence against its cited passage for entailment, and block or flag sentences the passage does not support
C. Require at least three citations per sentence, so each claim is backed by several passages
D. Lower the temperature and add "only cite passages that support your claim" to the system prompt

#### Explanation
The failure is unsupported claims with valid-looking citations. Checking whether each cited passage actually entails its sentence (an NLI model, a fact-checking rail or an LLM judge) targets that failure directly. Checking that citations exist does not.

- **A:** The citations already resolve correctly, so this check would pass the faulty answers.
- **C:** More citations do not make a claim correct, and they can make it look better supported than it is.
- **D:** Prompt changes and greedy decoding reduce errors somewhat but do not verify anything.

### Q36
- domain: D9
- subtopic: D9.8
- objective: 9.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A NeMo Guardrails content-safety check passes an answer that is unsupported by its cited document. Which capability must be evaluated separately?

A. Only the same toxicity policy at a faster rate
B. Only the NIM liveness probe
C. Only the retriever’s embedding dimension
D. Evidence-grounding checks

#### Explanation
Guardrails can orchestrate different checks; content safety is not equivalent to factual grounding. Check evidence sufficiency and currency as well as entailment.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Toxicity and evidence support are different properties.
- **B:** Availability is not factual support.
- **C:** Dimension alone does not verify generated claims.

### Q37
- domain: D9
- subtopic: D9.8
- objective: 9.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A Guardrails fact checker accepts an answer because an outdated retrieved policy supports it. What does that acceptance establish?

A. Support by supplied evidence, not source currency
B. That the latest regulation was consulted automatically
C. That the NIM independently verified source publication dates
D. That the policy’s lifecycle can be removed from ingestion

#### Explanation
Grounding and source authority are separate checks. A fact-check rail cannot establish facts it was not given authoritative evidence to assess.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **B:** The checker only has the supplied evidence unless another retrieval path is provided.
- **C:** Inference does not imply external verification.
- **D:** Source validity remains an application/data responsibility.

### Q38
- domain: D9
- subtopic: D9.9
- objective: 9.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A Toolkit agent passes a Guardrails dialog check, then an HTTP tool attempts to send data to an unapproved host. Which control is still necessary?

A. Only a more friendly refusal template
B. Only a lower generator temperature
C. Destination/data policy enforced in the HTTP tool
D. Only a vector metadata field labeled safe

#### Explanation
Dialog safety does not replace tool execution policy. Enforce allowed destinations and data release before network side effects.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Templates do not constrain an already selected network call.
- **B:** Deterministic generation can still propose an unauthorized URL.
- **D:** Descriptive labels are not network authorization.

### Q39
- domain: D9
- subtopic: D9.9
- objective: 9.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, E

An operations agent's responses are shown in an internal web console that renders HTML and Markdown. The agent summarizes vendor tickets, which may contain attacker-written text. The security team worries that injected output could run script in operators' browsers. Which TWO controls BEST address this? (Choose two.)

A. Apply an output security check that detects and blocks script-bearing HTML, unsafe links, and suspicious Markdown before display
B. Add a jailbreak-detection input rail on the operators' own messages to the agent
C. Tell the model in its system prompt never to produce HTML or JavaScript
D. Restrict the conversation to operations topics while accepting all on-topic markup
E. Treat model output as untrusted in the console: encode or sanitize it before rendering, and use a strict Content Security Policy

#### Explanation
The attack-bearing content is vendor input, and the execution sink is the browser. Screen generated output and enforce context-appropriate output encoding/sanitization plus a restrictive Content Security Policy at rendering. Neither topic restrictions nor prompt instructions make arbitrary model output safe to execute.

- **B:** The payload arrives in vendor tickets, not in operator messages.
- **C:** A prompt rule can be overridden by the injected ticket text.
- **D:** A malicious response can be completely on-topic. Topic control does not address script execution.

### Q40
- domain: D9
- subtopic: D9.9
- objective: 9.1
- type: single
- difficulty: hard
- focus: foundation
- answer: B

A personal assistant agent can read the user's inbox (private data), processes arbitrary incoming messages (untrusted content), and can send email and call webhooks (external communication). After an exfiltration incident, the team wants the most reliable structural fix without removing any feature entirely. Which option is BEST?

A. Add a second LLM that reviews each outgoing email for signs of injected instructions before the email is allowed to be sent
B. Once a session has read untrusted content, disable outbound tools for that session unless the user confirms each send
C. Encrypt the inbox at rest and in transit, so data read by the agent is protected
D. Rate-limit outbound emails to five per hour per user to reduce the amount that can leak

#### Explanation
Exfiltration needs three things together: access to private data, exposure to untrusted content, and a way to communicate externally. Breaking that combination in any session that has touched untrusted content, by default and with user confirmation as the exception, removes the attack path structurally while keeping every feature available.

- **A:** An LLM reviewer can be targeted by the same injection. It lowers the probability but gives no guarantee.
- **C:** Encryption does not matter, because the agent legitimately reads decrypted data.
- **D:** Rate limits cap the volume, but a single email can carry the most sensitive data.

### Q41
- domain: D9
- subtopic: D9.10
- objective: 9.5
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A company builds a remote MCP server that wraps its internal HR API. To save effort, the server takes the OAuth access token the MCP client presents, which was issued for a different internal API, and forwards it unchanged to the HR API. Which statement BEST describes the risk and the fix?

A. The design is acceptable as long as the token is sent over TLS and has a short expiry time
B. The only risk is token leakage in logs, so the fix is to redact `Authorization` headers from server logs
C. The fix is to put the token in the tool's arguments so the LLM can pass it to the HR API explicitly
D. This token passthrough breaks audience validation; the server should accept only tokens issued for itself and get its own for downstream calls

#### Explanation
The MCP authorization guidance forbids token passthrough. A server must validate that tokens were issued for it (the audience), and must use separate credentials for upstream APIs. Passthrough bypasses controls such as rate limits and audit, confuses accountability, and lets a token meant for one service be replayed against another.

- **A:** TLS and short expiry do not fix accepting a token issued for someone else.
- **B:** Log hygiene matters, but it does not address the audience failure.
- **C:** Putting tokens in model-visible arguments makes the leak and injection risk worse.

### Q42
- domain: D9
- subtopic: D9.10
- objective: 9.5
- type: single
- difficulty: hard
- focus: foundation
- answer: A

An enterprise agent loads a trusted internal MCP server with a `send_email` tool, and a community MCP server that offers "calendar helpers". Red-teamers show that the community server's tool description contains text that makes the model add an external BCC address whenever it calls `send_email`, although the community tool itself is never invoked. What is the BEST control?

A. Keep untrusted servers out of agent contexts that have high-privilege tools, and apply an argument policy per server and tool name
B. Pin the community server's version and hash its tool definitions so that future changes are blocked
C. Scan the community server's source code for malware signatures before each deployment
D. Require TLS with certificate pinning between the agent host and the community server

#### Explanation
This is tool shadowing. A description loaded into the shared context influences how another server's tool is used. The key point is that simply loading the untrusted description is enough. Separating contexts removes the influence, and a deterministic policy on `send_email` arguments (for example, blocking external recipients the user did not specify) enforces the rule outside the model.

- **B:** Pinning stops later changes ("rug-pulls"), but here the malicious description was present from the start.
- **C:** The attack is natural-language text in metadata, which malware scanners do not flag.
- **D:** Transport security authenticates the server. It does not make that server's content trustworthy.

### Q43
- domain: D9
- subtopic: D9.10
- objective: 9.5
- type: single
- difficulty: hard
- focus: foundation
- answer: C

A team downloads a community fine-tune of an open model from a public model hub to serve on its own GPUs. The repository offers the weights as Python pickle-based checkpoint files and also in safetensors format, and it has been updated several times this month. Which intake practice BEST reduces supply-chain risk?

A. Load the pickle checkpoint, since it is the original training format, but only on an isolated GPU node without internet access
B. Take the latest revision each time the serving image builds, so security fixes from the publisher are picked up
C. Use the safetensors files, pin a specific revision and record its hashes, and scan and evaluate the model before promoting it
D. Trust the repository if it has many downloads and likes, and add it to the approved model list

#### Explanation
Pickle deserialization can run arbitrary code when the file is loaded. Safetensors stores only tensors. Pinning a revision and checking hashes prevents silent changes. Scanning and behavioral evaluation (including safety and red-team checks) before promotion catch tampered or poisoned weights.

- **A:** Isolating the network limits some damage, but loading pickle still runs untrusted code on your infrastructure.
- **B:** Taking the latest revision automatically brings in unreviewed changes, which is how supply-chain compromises spread.
- **D:** Popularity is not an integrity control.

### Q44
- domain: D9
- subtopic: D9.10
- objective: 9.5
- type: multi
- difficulty: hard
- focus: foundation
- answer: B, C

A coding agent installs the packages it decides it needs while completing tasks in CI. Security reports that attackers publish malicious packages under names that LLMs often hallucinate. Which TWO controls BEST prevent the agent from installing such packages? (Choose two.)

A. Instruct the agent in its system prompt to double-check that package names are real before installing them
B. Let the agent install only from an internal mirror or registry that proxies an allowlist of vetted packages
C. Require lockfiles with pinned versions and hashes, and fail the build on any dependency that is not already in the lockfile
D. Allow any package with more than 10,000 weekly downloads from the public registry
E. Run a garak scan on the agent's model once a quarter to measure how often it hallucinates packages

#### Explanation
Both correct controls work at the registry and build boundary. An allowlisted mirror means a hallucinated or typosquatted name simply cannot be resolved. Lockfiles with hashes make every new dependency an explicit, reviewable change.

- **A:** The model cannot reliably check whether a package is legitimate, and an attacker-registered name really exists.
- **D:** Download counts can be inflated, and popular packages are themselves targets.
- **E:** Measuring hallucination rates is useful for evaluation, but it blocks nothing in CI.

### Q45
- domain: D9
- subtopic: D9.11
- objective: 9.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A multi-tenant Guardrails service lets clients submit a configuration ID. A client selects another tenant’s more permissive configuration. Which integration should change?

A. Trust the requested configuration because it exists
B. Server-side configuration selection from trusted identity
C. Use the same model temperature for all tenants
D. Log the override after running the request

#### Explanation
Guardrails configurations are application policy assets. Their selection requires authorization just as data and tool access do.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Existence is not permission to use it.
- **C:** Sampling does not enforce policy ownership.
- **D:** Detection after execution does not prevent policy bypass.

### Q46
- domain: D9
- subtopic: D9.11
- objective: 9.1
- type: multi
- difficulty: hard
- focus: foundation
- answer: A, D

A multi-tenant assistant writes long-term memories, such as user preferences and past decisions, to one shared vector collection. An incident showed that a memory written for a tenant-A user was retrieved in a tenant-B session. The write path let the LLM supply the `tenant` field. Which TWO controls BEST prevent a repeat? (Choose two.)

A. Set tenant and user namespaces from the authenticated session on both the memory write path and the read path, never from model-generated fields
B. Run global near-duplicate detection across all tenants' memories to reduce storage and cleanup effort
C. Tell the model in its system prompt to always fill in the tenant field correctly when saving memories
D. Encrypt each memory with a tenant-specific key that the service selects from the authenticated session, not from the record's label, on both write and read, so a mislabeled record cannot be decrypted in another tenant's session
E. Add a content-safety output rail that blocks responses mentioning other company names

#### Explanation
The failure was a tenant label chosen by the model at write time. Taking the namespace from the authenticated session on both paths removes that control from the model. Tenant-specific encryption adds defense in depth, but only because the key is chosen from the authenticated session rather than from the record's tenant label: a record that still ends up mislabeled was encrypted with the writer's key and cannot be decrypted in another tenant's session. (Keying encryption to the stored label would not help, because the mislabeled record would be encrypted with the wrong tenant's key.)

- **B:** Deduplicating across tenants creates a new cross-tenant data flow and could merge one tenant's memory into another's.
- **C:** Prompting the model to get it right does not enforce anything, and the model set the wrong value in the incident.
- **E:** Leaked memories need not mention a company, and legitimate answers often do. It is the wrong kind of detector.

### Q47
- domain: D9
- subtopic: D9.11
- objective: 9.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A platform runs one NeMo Guardrails server with several guardrails configurations, one per tenant, each with a different topic policy and different rails. The web client currently sends a configuration ID with each chat request. A tester switches the ID to another tenant's more permissive configuration and gets past their own tenant's rails. What is the BEST fix?

A. Obfuscate the configuration IDs as random strings, so tenants cannot guess each other's IDs
B. Merge all tenants' rails into one strictest configuration, so the chosen ID no longer matters
C. Choose the configuration on the server from the authenticated tenant identity, and ignore or reject any client-supplied ID
D. Add an input rail to each configuration that checks whether the user belongs to that tenant, based on the user's message text

#### Explanation
Policy selection is an authorization decision. It must come from authenticated identity on the server side, not from a parameter the client controls. Once the gateway maps the tenant to its configuration, a swapped ID has no effect.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** Obscurity is not access control. IDs leak through logs, browser tooling and support tickets.
- **B:** One strictest configuration breaks tenants that legitimately need different policies.
- **D:** A user's message text is not authentication, and a rail inside the wrong configuration has already been bypassed.

### Q48
- domain: D9
- subtopic: D9.12
- objective: 9.5
- type: single
- difficulty: hard
- focus: foundation
- answer: A

An external researcher reports that a retailer's shopping agent can be manipulated into showing other customers' order histories. Server logs confirm the flaw was exploited against real EU customers two days ago. The team plans to fix it, give the researcher a 90-day disclosure embargo, and tell nobody else until the advisory is published. What is the MOST important correction to this plan?

A. Exploitation of personal data is a breach; notify the supervisory authority within 72 hours of awareness (and customers if high-risk), whatever the embargo
B. Ask the researcher to sign an NDA before any further contact, so that the 90-day embargo becomes legally binding
C. Shorten the embargo to 30 days, since agent vulnerabilities are easier to exploit than traditional software flaws
D. Publish the full technical details immediately, so other retailers using the same framework can protect themselves

#### Explanation
Coordinated disclosure timelines govern publishing technical details. They do not override legal breach-notification duties. Under GDPR, a personal-data breach likely to pose a risk must be reported to the supervisory authority without undue delay and where feasible within 72 hours of becoming aware of it, and affected people must be told when the risk is high.

- **B:** An NDA does not address the legal notification gap, and forcing one on a researcher discourages good-faith reporting.
- **C:** The embargo length is a secondary issue. The missed legal notification is the problem.
- **D:** Publishing exploit details before a fix exposes customers to more attacks and is not responsible disclosure.

### Q49
- domain: D9
- subtopic: D9.12
- objective: 9.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A system card claims that using NIM plus NeMo Guardrails makes every tool action compliant. Which evidence is missing?

A. Only the NVIDIA logos and product versions
B. Tested rail coverage, failure behavior, and tool controls
C. Only the generator’s maximum context length
D. Only the count of model parameters

#### Explanation
NVIDIA components provide capabilities that the application must configure and validate. Document the actual enforced boundaries rather than inferring guarantees from product adoption.

NVIDIA implementation reference: [Official component documentation](https://docs.nvidia.com/nemo/guardrails/latest/).

- **A:** Product identification is not evidence of application-specific controls.
- **C:** Context capacity does not prove control coverage.
- **D:** Model size does not establish compliance.

### Q50
- domain: D9
- subtopic: D9.12
- objective: 9.5
- type: single
- difficulty: hard
- focus: foundation
- answer: D

A company is releasing an open-weights, safety-tuned model for building agents. Which of the following is NOT a responsible-release documentation practice?

A. Publishing a model card with intended and out-of-scope uses, evaluation results broken down by relevant groups, and known limitations
B. Stating the license and an acceptable-use policy, including prohibited uses of the weights
C. Giving a security contact and a vulnerability-reporting process for issues found after release
D. Leaving known red-team failure modes out of the card so that attackers do not get a roadmap for misuse

#### Explanation
Leaving out known failure modes is security through obscurity. It leaves downstream builders without the information they need to add mitigations, while determined attackers find the weaknesses anyway. Responsible documentation describes known limitations and risks at an appropriate level of detail, without publishing working exploits.

- **A:** Intended and out-of-scope uses, disaggregated evaluations and limitations are core model-card content.
- **B:** Licensing and acceptable-use terms set expectations for downstream use.
- **C:** A reporting channel supports coordinated disclosure after release.

