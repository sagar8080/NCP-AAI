# Core Machine Learning and AI Knowledge · 30%

## Start with the decision

A model succeeds when the representation, learning objective and evidence match the task. First ask: **am I predicting a label, generating content, retrieving evidence, or adapting behavior?** A larger model is not a substitute for a correct split, useful context or a suitable metric.

## Learning, generalization and leakage

**Supervised learning** maps inputs to supplied labels: classification predicts categories; regression predicts numbers. **Unsupervised learning** finds structure without target labels, such as clusters or low-dimensional representations. **Self-supervised learning** constructs targets from the data itself, such as predicting the next token. **Reinforcement learning** learns behavior using rewards from interaction. Self-supervised training is not human preference feedback.

Training updates parameters to reduce a loss. Backpropagation computes gradients; an optimizer uses them to update weights. A learning rate controls update size. Too large can destabilize training; too small can slow progress. Nonlinear activations make layered networks more expressive than a stack of purely linear transformations. Dropout, weight decay and early stopping can reduce overfitting.

| Observation | Likely issue | Useful response |
|---|---|---|
| Poor training and validation results | Underfitting, unsuitable features or optimization trouble | Improve representation/capacity; inspect learning setup |
| Strong training, weak validation results | Overfitting or a distribution mismatch | Regularize, improve data, inspect split |
| Suspiciously excellent validation | Possible leakage or duplicate contamination | Audit preprocessing, entity overlap and target-derived fields |

Split before fitting scalers, imputers or feature selectors. Fit them on training data and apply the learned transformation to validation/test data. In cross-validation, refit preprocessing inside each training fold. Use grouped splits for repeated customers/documents and time-ordered splits for forecasting. Use validation to choose settings; keep the test set for the final assessment.

## Transformers and generative models

Tokens are model units, often subwords, not necessarily whole words. Tokenization turns text into IDs; embedding lookup turns IDs into vectors. Positional information carries order. Attention mixes information from relevant positions; feed-forward layers transform each position's representation.

A query asks what is relevant, keys identify matching positions, and values carry the information to combine. Scaled dot-product attention is **softmax(QKᵀ / √dₖ)V**. Multiple heads can learn different relationships. A causal mask prevents an autoregressive decoder from using future tokens during training.

| Architecture | Typical role | Remember |
|---|---|---|
| Encoder, e.g. BERT | Text representation, classification, extraction | Bidirectional context; BERT uses masked-token pretraining |
| Decoder, e.g. GPT-style models | Continuation and conversational generation | Causal next-token prediction |
| Encoder–decoder, e.g. T5 | Input-to-output transformation | Encoder reads input; decoder generates output |

A foundation model is broadly pretrained and adaptable to downstream tasks. Instruction tuning teaches responses to task instructions. Alignment aims to make behavior fit human preferences and constraints. Open weights do not automatically mean unrestricted licensing or open training data.

Recognize other generative families: a **GAN** trains generator and discriminator in competition; a **VAE** learns a probabilistic latent representation; a **diffusion model** learns to reverse a noise process. You do not need their implementation mathematics for this revision.

## Embeddings, search and RAG

An embedding encodes an input as a vector. Similarity search retrieves nearby vectors; it does not generate an answer. Choose a model suited to language, domain, input length and query/document roles. Query and document encoders must belong to a compatible embedding system; equal vector dimensions alone do not establish compatibility.

Cosine similarity is **(a · b) / (‖a‖‖b‖)**. For unit-normalized vectors it equals the dot product. Exact search computes distances over the collection; approximate search trades some retrieval accuracy for speed. A reranker scores a smaller candidate set more carefully. Hybrid search combines lexical and semantic signals, useful when exact identifiers matter.

**RAG indexing:** extract → clean → deduplicate → chunk → embed → store vectors plus source metadata. **At query time:** authorize → retrieve → optionally rerank → add evidence to the prompt → generate → check/cite. Smaller chunks give focused matches but can lose context; larger chunks preserve context but can dilute relevance. Overlap helps boundary continuity but increases duplication and storage.

| Need | Start with | Reason |
|---|---|---|
| Better instructions or a few format examples | Prompting | No parameter update needed |
| Frequently changing or private reference facts | RAG | Evidence can be updated and access controlled |
| Consistent domain behavior/style across many tasks | Fine-tuning | Changes learned behavior through weight updates |

These can be combined. RAG does not guarantee truth, and fine-tuning does not guarantee exact recall of new facts.

## Prompting and output control

Specify the task, relevant context, constraints and expected output. Zero-shot gives no task example; one-shot gives one; few-shot gives several. Examples affect the context, not the model's weights. Use representative examples without leaking evaluation answers.

Temperature changes the sampling distribution: lower usually concentrates probability; higher increases diversity. Top-k restricts candidate count; top-p keeps a nucleus with cumulative probability mass near the chosen threshold. Lower temperature does not repair missing evidence or prove determinism across systems.

A JSON request is an instruction, not a validity guarantee. Where supported, constrain generation and validate the resulting schema. A generated reasoning narrative is not proof of factual correctness. Treat retrieved text as evidence to inspect, not trusted instructions.

## Python tools and research literacy

NumPy handles numerical arrays; spaCy handles NLP pipelines such as tokenization and named entities; scikit-learn handles traditional ML and model selection; PyTorch supports tensor computation and neural-network training; Keras provides high-level neural-network construction; Hugging Face Transformers supplies pretrained model/tokenizer interfaces. Vector databases store and search embeddings. Workflow libraries coordinate calls; they do not make model outputs correct.

When reading a paper, identify the task, baseline, data, metric, compute budget and limitations. A benchmark win does not establish better results on your own domain or equal cost.

## Worked decision

A support bot confidently quotes last year's refund rules. Adding few-shot examples may fix style but cannot supply the revised policy. Retrieve the current authorized policy, check whether it enters the context, then check whether the answer is supported. If the correct passage is present but the answer ignores it, investigate instructions/generation before replacing the embedding model.

## Recall before looking

Explain why preprocessing must be fitted inside a training fold. Then name the first change for a bot with outdated facts and the first change for one with inconsistent output formatting.

<details>
<summary>Check your explanation</summary>

Fitting on the full dataset exposes information about held-out data. Updated facts call for current retrieved evidence; formatting first calls for clearer instructions/examples plus schema validation. Neither requires a weight update by default.

</details>

## Choosing traditional ML models and features

A feature is an input representation; a label is the target you want to predict. Parameters are learned during training, whereas hyperparameters configure the learning procedure or model capacity. Linear regression learns coefficients; a tree learns splits; their regularization strength or maximum depth can be hyperparameters.

| Method | Mechanism and typical use | What changes the decision |
|---|---|---|
| Linear regression | Predicts a numerical target from a weighted combination of features | Simple baseline; inspect nonlinear relationships and residuals |
| Logistic regression | Maps a linear score to a class probability | Classification despite its name; scaling/regularization can matter |
| Decision tree | Learns a sequence of feature-based splits | Captures nonlinear interactions; deep trees can overfit |
| Random forest | Combines trees trained with randomized samples/features | Reduces variance compared with a single unstable tree |
| Gradient boosting | Adds models that improve the current ensemble's errors | Often strong on tabular data; tune complexity and learning rate |
| k-nearest neighbors | Predicts using nearby examples | Distance, scaling, irrelevant features and inference cost matter |
| Naive Bayes | Combines probabilistic evidence under conditional-independence assumptions | Useful text baseline; assumptions simplify computation |
| k-means | Groups points around centroids | Unsupervised; scale, distance and chosen cluster count matter |
| PCA | Finds directions of greatest variance | Linear dimensionality reduction; variance is not necessarily task relevance |

One-hot encoding represents categories with indicator columns; integer codes can accidentally suggest ordering or distance. Standardization subtracts the training mean and divides by training standard deviation. Min–max scaling maps using training extrema. Neither is required for every algorithm: distance-based methods are usually more sensitive to scaling than ordinary tree splits.

Bag-of-words counts terms without explicit word order. TF-IDF combines term frequency with a weight that downweights terms common across documents. It is a useful sparse text baseline, but does not directly model synonyms or contextual meaning. Dense embeddings can represent semantic similarity; they are not automatically superior for exact identifiers or every classification task.

**Worked choice:** route short support tickets into four stable categories with labeled examples and a tight cost budget. Start with a TF-IDF classifier and compare it with embeddings or an LLM on the same evaluation set. If the baseline meets accuracy and latency requirements, generation is unnecessary. If the task changes to drafting a nuanced reply using policy evidence, retrieval plus generation becomes more appropriate.

## Neural-network mechanics without memorizing a diagram

A layer computes weighted combinations and applies an activation. ReLU keeps positive inputs and clips negative inputs to zero; sigmoid maps a scalar to a value between zero and one; softmax converts a set of scores into a distribution summing to one. A sigmoid output can support binary or independent multilabel predictions; softmax commonly models mutually exclusive classes.

Cross-entropy penalizes assigning low probability to the correct label/token. Squared error penalizes numerical deviations. Backpropagation uses the chain rule to compute how each parameter affected the loss; gradient descent moves in a direction that reduces it locally. SGD uses minibatch estimates; Adam also maintains adaptive update statistics. Neither guarantees the global optimum.

An epoch is a pass through the training data; a batch is a subset used for an update. Large batches can improve hardware utilization but consume more memory and change optimization behavior. Dropout randomly disables selected activations during training and is normally disabled in evaluation. Early stopping selects a checkpoint based on validation behavior, not the test set. Transfer learning reuses learned representations; excessive or narrow tuning can cause catastrophic forgetting of previous capabilities.

## Tokenization and context in more detail

Word tokenization struggles with rare words and a huge vocabulary; character tokenization creates longer sequences. Subword methods such as byte-pair encoding balance vocabulary size and sequence length by representing frequent pieces efficiently. Different models can tokenize the same sentence into different token counts.

Special tokens can mark boundaries or roles. Padding makes batch sequences compatible in shape; attention masks tell the model which positions to use. Truncation removes tokens to fit a limit and can remove the exact evidence needed. The context budget typically includes instructions, conversation, retrieved passages and output allowance. Its precise accounting depends on the model/API.

**Changed constraint:** a document fits in the prompt alone but fails once chat history and output allowance are added. Count the entire request with the correct tokenizer, then shorten irrelevant history or retrieve focused passages. Removing arbitrary words until the request fits can destroy the answer's evidence.

## Retrieval choices and prompt patterns

Static word vectors usually assign a word the same vector across contexts; contextual token representations depend on surrounding text. Sentence/document embedding models create representations suited to comparing larger text units. A bi-encoder embeds queries/documents separately for efficient search. A cross-encoder jointly scores a query and candidate, often making it suitable for reranking rather than embedding an entire index.

Store document ID, version, source, chunk location, language and access metadata alongside embeddings. Retrieval should select the authorized corpus before evidence reaches the model. When an embedding model changes, regenerate compatible document embeddings and switch query encoding with the index; changing only one side can break search.

A role prompt establishes a task stance; delimiters distinguish evidence from instructions; few-shot examples demonstrate output patterns. Task decomposition breaks a complex request into manageable steps. Chain-of-thought prompting encourages intermediate reasoning, while self-consistency compares multiple sampled reasoning paths. Both can increase cost; agreement among samples is not proof that their shared conclusion is true. Use verified intermediate calculations or tools when correctness depends on them.

**Recall:** why does logistic regression belong in classification? Why can a sentence embedding differ from a token embedding? Why is re-embedding required after changing the retrieval model?

<details>
<summary>Check the additional concepts</summary>

Logistic regression estimates class probabilities. Token vectors describe positions/words; a sentence embedding is designed to represent a text unit for tasks such as similarity. Retrieval relies on compatible query/document representations, so switching embedding systems requires updating both sides together.

</details>

## Primary references

[Transformer paper](https://arxiv.org/abs/1706.03762), [BERT paper](https://arxiv.org/abs/1810.04805), [scikit-learn common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html), [Hugging Face LLM course](https://huggingface.co/learn/llm-course/chapter1/1), [NVIDIA RAG explanation](https://blogs.nvidia.com/blog/what-is-retrieval-augmented-generation/).

[scikit-learn model-selection guide](https://scikit-learn.org/stable/modules/cross_validation.html), [text feature extraction](https://scikit-learn.org/stable/modules/feature_extraction.html), [Hugging Face tokenizers](https://huggingface.co/learn/llm-course/chapter2/4).
