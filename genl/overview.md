# NCA-GENL · Five-day revision

You have already studied the material. Use this track to recover distinctions quickly: read a domain, explain its decisions from memory, then open the cheatsheet. Follow the weights when dividing time; spend additional time only where recall breaks down.

## Revision priority

| Priority | Official domain | Weight | Share of a 5-hour reading budget |
|---|---|---|---|
| 1 | Core Machine Learning and AI Knowledge | 30% | 90 minutes |
| 2 | Software Development | 24% | 72 minutes |
| 3 | Experimentation | 22% | 66 minutes |
| 4 | Data Analysis | 14% | 42 minutes |
| 5 | Trustworthy AI | 10% | 30 minutes |

These are domain weights, not published weights for individual concepts. The five-hour budget is an adjustable revision suggestion, not a course-duration estimate. The first three domains account for 76% of the blueprint. All five still deserve a pass.

## Five-day route

Use Day 1–5 relative to your exam; no fixed exam date is assumed. Each day ends with 10–15 minutes of closed-book explanation and a quick cheatsheet pass. This is reading and recall, with no new mocks or labs required.

| Day | Main reading | Finish by explaining |
|---|---|---|
| 1 | [Core ML and AI](core.md) | Leakage, attention, embeddings, and the choice between prompting, RAG and tuning |
| 2 | [Software Development](software.md) | An LLM application's components, the Python/NVIDIA tool map, and latency versus throughput |
| 3 | [Experimentation](experimentation.md) | Fair comparisons, evaluation metrics, RAG failure isolation and RLHF |
| 4 | [Data Analysis](data.md), then [Trustworthy AI](trust.md) | Metric and chart selection, preprocessing, privacy, bias and layered safeguards |
| 5 | [Memory cheatsheet](cheatsheet.md), then weak sections only | Every distinction without looking; revisit the source reading for anything you cannot explain |

For a known weak area, use **priority = domain weight × your uncertainty** as a practical study heuristic. If you can explain a concept and change your answer when its constraints change, move on.

## How these readings are organized

Each domain now includes its original revision notes plus fuller explanations, additional worked examples and decisions under changed constraints. Use the table of contents to jump to a weak topic. The cheatsheet stays shorter than the readings and includes an acronym key. Read the quick distinctions first, then use the expanded sections when a term or mechanism is unclear.

The official objectives overlap: RAG, Python libraries, evaluation and deployment appear in more than one domain. Learn the mechanism once, then revise the domain's perspective: foundations explain why, software explains how, experimentation asks whether it works.

## Coverage map

This map groups the public objectives by the reading that explains them. Several objectives overlap domains; this is a navigation aid, not a claim about the number of questions on each concept. The [official NVIDIA page](https://www.nvidia.com/en-us/learn/certification/generative-ai-llm-associate/) remains the scope reference.

| Domain | What you can now revise here | Sections to use |
|---|---|---|
| [Core ML and AI](core.md) · 30% | ML/feature/model selection; text generation and embeddings; RAG curation; prompting; Python tools; research interpretation | Learning/generalization; traditional models/features; neural mechanics; tokenization; retrieval choices; tools/research |
| [Software](software.md) · 24% | Application components; model/runtime choice; Python implementation roles; serving, scaling and process monitoring | Application patterns; complete RAG request; customization; compatibility/serving; reliability/cost |
| [Experimentation](experimentation.md) · 22% | Data/training preparation; hardware/software comparison; evaluation and benchmarks; human preference collection | Training controls; metric calculations; task-specific evaluation; offline/A/B/ablation tests; human feedback |
| [Data Analysis](data.md) · 14% | Inspection/cleaning; statistical comparisons; visualization; relationships and misleading results | EDA sequence; missingness/outliers; numerical error comparisons; plot interpretation; GPU pipelines |
| [Trustworthy AI](trust.md) · 10% | Ethics; consent/privacy; trust technologies; bias and mitigation | Fairness interventions; provenance/documentation; oversight; resource awareness; layered controls |

## Read at the depth you need

**First pass:** the opening explanations and decision tables in each domain. **When recall is weak:** the additional mechanisms and worked calculations. **Final pass:** the cheatsheet, then explain a changed-constraint example without looking.

The weighted five-hour budget is a starting allocation, not a requirement to finish every expanded section in five hours. If you have already mastered a section, skim it; if you cannot explain why an option wins, spend your remaining time there. Advanced serving and parallelism details remain supplementary recognition material, with no separate official weight assigned.

## Sources and scope

Weights and objective scope were checked against [NVIDIA's current NCA-GENL page](https://www.nvidia.com/en-us/learn/certification/generative-ai-llm-associate/) on October 6, 2026. The current page lists 50–60 multiple-choice questions and a one-hour duration. This is the associate exam.

The linked [alelapi/nca-genl-prep repository](https://github.com/alelapi/nca-genl-prep) was reviewed as a supplementary topic inventory. These local readings are original revision notes, rather than a copied course. Repository chapters about distributed training and detailed hardware sizing are included only at recognition depth. Follow NVIDIA for authoritative scope; supplementary chapters do not establish separate subtopic weights.

Primary references appear at the end of each reading. This is unofficial preparation material; no private exam questions or score guarantee are implied.
