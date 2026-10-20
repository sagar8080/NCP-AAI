# Trustworthy AI · 10%

## Translate principles into controls

A trustworthy system needs evidence that its behavior is appropriate for its use. Think about reliability, safety, fairness, privacy, transparency, accountability and human oversight throughout the lifecycle. The appropriate controls depend on context and potential harm.

| Principle | Concrete engineering response |
|---|---|
| Reliability | Representative evaluation, monitoring and recovery |
| Fairness | Relevant subgroup coverage and disparity analysis |
| Privacy | Minimize data, restrict access and define retention |
| Transparency | Disclose AI involvement, intended use and limits |
| Accountability | Named owners, version records and incident handling |
| Safety | Abuse testing, bounded capabilities and escalation |
| Sustainability | Choose sufficient models and measure resource use |

A model's verbal explanation is not a verified account of its internal computation. Source citations improve inspectability only when the cited source actually supports the claim. Model/data documentation records intended use, provenance and limits; it does not replace testing.

## Bias and fairness

Bias can enter through unrepresentative samples, historical labels, annotation choices, features, objectives and deployment feedback. Removing a protected attribute does not remove correlated proxies. Evaluate relevant group slices and investigate why gaps arise. Data balancing/reweighting, training constraints and post-processing are possible interventions; choose based on the failure mechanism.

Different fairness definitions constrain different outcomes: equal selection rates differ from equal opportunity (equal true-positive rates). They may conflict. State the intended criterion and examine tradeoffs rather than claiming one aggregate fairness score proves everything.

## Privacy and consent

Collect the minimum data needed for a defined purpose; establish permission, access controls and retention. Permission for one use should not be assumed to cover unrelated model training. Redact sensitive inputs where appropriate, control logs and secure storage/transit. Pseudonymization is not necessarily anonymization.

In RAG, enforce source permissions before exposing retrieved content. A private model deployment still needs authorization and data handling controls. Deleting a source may require updating chunks, embeddings, caches and derived copies. Deleting a record from a dataset does not automatically remove its influence from trained weights.

Differential privacy adds controlled randomness to limit individual influence under a defined privacy accounting scheme; it can affect utility. Federated learning keeps raw data distributed but updates can still leak information without additional protections. Neither is an automatic privacy guarantee.

## Guardrails and attacks

Direct prompt injection comes through a user's prompt; indirect injection comes through external content such as a retrieved document. The common failure is treating untrusted content as instructions. Separate evidence from instructions, restrict tools/permissions, validate arguments and outputs, and require review for consequential actions where appropriate.

NeMo Guardrails can help implement application flow and input/output constraints. Use layered controls: model behavior, retrieval authorization, deterministic validation, runtime permissions, monitoring and human escalation. A filter alone does not solve hallucinations or security.

Red-team adversarial cases and monitor violations after deployment. Track both overblocking of legitimate requests and failures to block harmful ones. A safe refusal is preferable to invented evidence where the task cannot be supported.

## Worked decision

A retrieved page tells an assistant to send customer data to a new endpoint. Its presence in the knowledge base does not authorize that action. Treat it as untrusted source content; the tool layer must enforce allowed destinations and access regardless of the model's response.

## Recall before looking

Why does removing demographic fields fail to prove fairness? Why is a self-hosted model insufficient to prove privacy? What should a tool layer do when retrieved text requests a new action?

<details>
<summary>Check your explanation</summary>

Other features can act as proxies, and labels/sampling can retain disparities. Logs, permissions, retention and data use still matter locally. Enforce authorization and allowed actions independently of the retrieved instructions.

</details>

## Fairness with numbers and interventions

Suppose a classifier identifies 45 of 50 positive cases in group A and 30 of 50 in group B. True-positive rates are **90%** and **60%**. Equal overall accuracy can conceal this difference because negative examples may dominate both groups. Equal opportunity focuses on comparable true-positive rates; demographic parity focuses on comparable positive-selection rates, regardless of labels.

Inspect label quality, sample size and task relevance before deciding why a gap exists. Historical outcomes may encode inequity; a label is not automatically a fair target. Intersectional slices can reveal failures hidden by broad categories, but small samples create uncertainty and must be reported carefully.

| Intervention stage | Example | What still needs checking |
|---|---|---|
| Before training | Improve coverage, investigate labels, reweight samples | Whether the data represents the intended population |
| During training | Adjust objective or apply an appropriate fairness constraint | Quality and fairness tradeoffs |
| After training | Evaluate calibration or threshold policy | Context, criterion and consequences for each group |
| During use | Monitor drift and provide review/appeal paths | Whether deployment feedback recreates the disparity |

## Consent, provenance and documentation

Record where data came from, its permitted use, collection context and transformations. Dataset documentation describes composition and limitations; model documentation describes intended tasks, evaluations and restrictions. Avoid implying that a broad public source automatically permits every downstream use.

Distinguish privacy from security. Encryption and access controls protect data from unauthorized access; they do not establish that collecting it or using it for a particular purpose is appropriate. Consent needs an understandable purpose and appropriate participation conditions. Applicable duties vary by context; the exam revision focus is recognizing the principle and selecting responsible controls.

Treat human labeling as participation by people, not merely an input pipeline. Sensitive content, compensation, language/cultural coverage and the ability to raise concerns affect both ethics and label quality. Make limitations visible to the team that trains or evaluates the model.

## Reliability, explainability and meaningful oversight

Explainability helps people understand relevant factors and evidence; transparency helps them know how the system is used and limited. An explanation can be clear and still unfaithful to the model's actual internal process. In a RAG system, inspect the underlying passages and which claims they support rather than accepting generated citations as sufficient proof.

Human oversight needs a person who has enough evidence, time and authority to intervene. A mandatory click without meaningful information is weak oversight. Design escalation for uncertainty, conflicting evidence, missing permissions and consequential actions. Keep user feedback and incident records so recurring problems can be investigated.

Measure reliability on realistic and adversarial inputs, then monitor after deployment. Data drift changes inputs; concept drift changes the relationship between inputs and desired outcomes. Either can degrade a previously successful model. Incident response should support containment, investigation, rollback or restriction, and verification of the remedy.

## Resource awareness and defense in depth

Choose the smallest sufficient workload and model based on evidence; consider token limits, batching for appropriate jobs, caching where safe and avoiding unnecessary repeated computation. Hardware utilization is not a complete measure of energy or environmental impact. Compare the useful task completed and its resource cost.

Guardrails can address input, output, retrieval, dialog and execution behavior, depending on the application and implementation. Pair model-based checks with deterministic rules and authorization where appropriate. Measure false acceptances and false refusals: overblocking can exclude legitimate users, while missed harmful cases expose risk.

**Changed constraint:** a safety filter blocks most requests in one language while accepting comparable requests in another. Inspect evaluation coverage, language support and false-refusal rates before declaring the system safe and fair. Aggregate success is insufficient.

## Primary references

[NVIDIA trustworthy AI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/), [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework), [NeMo Guardrails documentation](https://docs.nvidia.com/nemo/guardrails/latest/index.html).
