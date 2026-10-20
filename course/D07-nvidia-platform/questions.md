---
id: bank-D07
title: "D7 Question Bank"
theme: "NVIDIA Platform Implementation — intermediate to hard"
---

### Q1
- domain: D7
- subtopic: D7.1
- objective: 7.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

For a quarterly audit, an SRE must record which model profile each running LLM NIM replica (NIM for LLMs 2.x) actually selected at start-up, across 40 replicas, without opening a shell in any pod or searching logs. Which NIM endpoint provides this MOST directly?

A. `/v1/health/ready`, whose response includes the selected profile once the model has loaded
B. `/v1/metadata`, which reports the active profile, model information and deployment configuration
C. `/v1/metrics`, whose Prometheus output carries a label with each replica's profile ID
D. `/v1/models`, which lists every served model name together with the profile ID that each one is running on

#### Explanation
The NIM for LLMs 2.x management API includes `/v1/metadata`, which returns deployment metadata including the active model profile ID and name. It is the direct way to audit what each replica chose, and it can be scripted across all replicas.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** The readiness endpoint returns a status for health probes. It is not an inventory of the configuration.
- **C:** The metrics endpoint exposes performance data such as latency, throughput and queue depth, not the chosen profile.
- **D:** `/v1/models` lists the model names that clients can call, including LoRA adapters. It does not report the profile.

### Q2
- domain: D7
- subtopic: D7.1
- objective: 7.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A platform team exposes one LLM NIM to 30 internal applications. Next quarter it will swap the underlying model for a newer one, and it does not want every application team to change the `model` field in their requests. Which NIM setting addresses this MOST directly?

A. `NIM_MODEL_PROFILE`, set to the profile ID of the new model so clients see the same profile
B. `NIM_CACHE_PATH`, pointed at a shared volume that both the old and the new model use
C. `NIM_SERVED_MODEL_NAME`, set to a stable alias that all clients use
D. `NIM_MAX_MODEL_LEN`, kept identical across both models so requests stay compatible

#### Explanation
`NIM_SERVED_MODEL_NAME` overrides the model name the API serves and returns. If clients call a stable alias, the platform team can change the model behind it without touching client code.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** A profile selects backend, precision and parallelism for the hardware. It does not change the name clients put in the `model` field.
- **B:** The cache location decides where artifacts are stored, not how the model is named in the API.
- **D:** Context length has nothing to do with the model name that clients must send.

### Q3
- domain: D7
- subtopic: D7.2
- objective: 7.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A team's NeMo Agent Toolkit workflow needs three tools from an internal MCP server that publishes 45 tools. In testing, the ReAct agent often picks irrelevant tools and the prompts are very long because every tool description is included. What is the most direct fix in the workflow configuration?

A. Configure the `mcp_client` function group with an `include` list that names only the three tools
B. Run `nat mcp serve` against the internal server so that its 45 tools are republished to the agent as a smaller set
C. Replace the MCP server with a remote A2A agent, because A2A exposes skills instead of tools
D. Raise the agent's maximum number of iterations so it has room to recover from wrong tool choices

#### Explanation
The `mcp_client` function group connects to an MCP server, discovers its tools and registers them as functions. Its `include` and `exclude` parameters filter which tools are registered, so the agent only sees the three it needs. This shortens the prompt and removes the distractor tools.

NVIDIA implementation reference: [NVIDIA inference and agent resources](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **B:** `nat mcp serve` publishes this workflow's own functions as an MCP server. It does not filter another server's tools.
- **C:** Switching protocols is a large redesign and does not answer the need, which is to call three specific tools.
- **D:** More iterations add cost and latency and leave the cause, too many irrelevant tools, in place.

### Q4
- domain: D7
- subtopic: D7.3
- objective: 7.1
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A bank adds the Llama 3.1 NemoGuard 8B TopicControl NIM to NeMo Guardrails as an input rail using `topic safety check input $model=topic_control`. Where does the team define which subjects are allowed or forbidden, such as "no investment advice" and "no questions about competitor products"?

A. In environment variables of the TopicControl NIM container, read when the container starts
B. In a `prompts` entry for the `topic_safety_check_input $model=topic_control` task, written as system-prompt guidelines
C. In a vector collection of example off-topic questions that the TopicControl NIM retrieves from at run time
D. In the fine-tuning data of the TopicControl model, since topic boundaries are fixed during training

#### Explanation
The topic rules go into the system prompt for the topic-safety task in the Guardrails configuration. The flow appends the required output instruction for the model to answer "on-topic" or "off-topic". Changing policy means editing the prompt, not redeploying or retraining the model.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** The NIM serves the model. The application's policy is not set through container environment variables.
- **C:** TopicControl is an instruction-following classifier that reads the rules in its prompt. It does not retrieve examples from a vector store.
- **D:** The model is trained to follow topic rules given at inference time, which is why each application can supply its own.

### Q5
- domain: D7
- subtopic: D7.4
- objective: 7.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A team calls the NeMo Retriever reranking NIM at `/v1/ranking` with 50 candidate chunks per query. Some chunks from long legal contracts are very long, and the requests that contain them fail with an input-length error instead of returning rankings. What is the simplest fix that keeps the reranking step?

A. Call `/v1/embeddings` for the query and all the chunks instead, and then rank the chunks by cosine similarity
B. Send the long chunks to the reranker one request at a time, so each request carries fewer tokens
C. Set `truncate` to `END` in the ranking request, or split documents into smaller chunks at ingestion
D. Convert the returned logits to probabilities with a sigmoid before the ranking step

#### Explanation
The reranking API's `truncate` parameter defaults to `NONE`, which rejects inputs that are too long. Setting it to `END` truncates each query–passage pair to fit the model. Smaller chunks at ingestion avoid the problem at its source.

NVIDIA implementation reference: [NVIDIA enterprise RAG architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** This drops the cross-encoder reranking stage, which the team wants to keep.
- **B:** The limit applies to each query–passage pair, so a long chunk is still too long when sent alone.
- **D:** Score post-processing happens after a successful response. It does nothing for a request that is rejected.

### Q6
- domain: D7
- subtopic: D7.4
- objective: 7.5
- type: multi
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A, C, D

A search-portal team wants the NVIDIA RAG Blueprint's ingestion and retrieval, but will send retrieved chunks to an LLM that it already runs elsewhere. It wants to avoid spending GPU memory on generation. Which THREE components must it still deploy? (Choose three.)

A. An embedding NIM, to embed queries and documents
B. The LLM NIM used for response generation
C. The vector database that stores the document embeddings
D. The RAG server, called through its `/search` endpoint
E. A Riva ASR NIM, to transcribe the search queries

#### Explanation
The Blueprint has a retrieval-only mode. It deploys the embedding NIM, a vector database and the RAG server for `/search` requests, plus the reranking NIM if reranking is wanted. It skips the LLM NIM, which saves the most GPU memory.

NVIDIA implementation reference: [NVIDIA RAG deployment architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **B:** Generation is what the team wants to drop. It has its own LLM.
- **E:** Riva ASR is an optional component for spoken queries and is not needed for text search.

### Q7
- domain: D7
- subtopic: D7.5
- objective: 7.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

A logistics operator has hundreds of warehouse camera feeds plus months of archived footage. Supervisors want to ask questions such as "show forklifts entering aisle 7 after 10 pm", and want alerts raised by existing object detectors to be checked by a vision-language model to cut false positives. Which NVIDIA Blueprint is the BEST starting point?

A. The RAG Blueprint, with NeMo Retriever extraction run over video frames exported as images
B. AI-Q, because it plans multi-step research across several sources before answering
C. Video Search and Summarization (VSS)
D. The Data Flywheel Blueprint, which learns the alert rules from production logs

#### Explanation
VSS is the Blueprint for video agents. It provides natural-language search over live and archived video, summarization, visual Q&A, and alert verification in which a VLM checks detector alerts to reduce false positives.

NVIDIA implementation reference: [NVIDIA AI Blueprints](https://github.com/NVIDIA-AI-Blueprints).

- **A:** The RAG Blueprint is designed for documents. Exporting frames loses time and motion and gives no alert-verification workflow.
- **B:** AI-Q is a research and report agent over text sources, not a video analytics pipeline.
- **D:** A data flywheel improves models from logged traffic. It does not provide video search or alert verification.

### Q8
- domain: D7
- subtopic: D7.5
- objective: 7.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A team selects the NVIDIA RAG Blueprint as the starting point for an internal engineering assistant. Before connecting production documents, what work remains the team's responsibility?

A. Only replace the logo because a Blueprint certifies every deployment as production-ready
B. Remove the embedding and reranking services because a Blueprint supplies all answers itself
C. Assume NVIDIA AI Enterprise licensing automatically grants rights to every ingested document
D. Integrate its data and identity policies, validate retrieval and answer quality, and size and secure the deployment for its workload

#### Explanation
A Blueprint supplies an implementation pattern and integration starting point. Production acceptance still requires workload-specific evaluation, operational controls, and data governance. Distinguish reusable architecture from evidence that this particular deployment is ready.

NVIDIA implementation reference: [NVIDIA RAG Blueprint](https://github.com/NVIDIA-AI-Blueprints/rag).

- **A:** A reference implementation cannot validate an organization's data, permissions, or workload.
- **B:** The Blueprint composes services; it is not a precomputed knowledge base.
- **C:** Software entitlement does not grant rights to customer content.

### Q9
- domain: D7
- subtopic: D7.6
- objective: 7.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A team is preparing data for a LoRA supervised fine-tuning (SFT) job in NeMo Customizer to teach a model the company's ticket-summary style. Which record format fits the SFT schema?

A. JSONL, one example per line, each with `prompt` and `completion` fields
B. JSONL, one example per line, each with a prompt plus a preferred and a rejected response
C. A CSV of raw documents that Customizer chunks and embeds before training starts
D. Parquet files holding a reward score for every candidate response the model produced

#### Explanation
Customizer's SFT data is newline-delimited JSON where each item has a `prompt` and a `completion`. The model learns to produce the completion for the prompt.

NVIDIA implementation reference: [NeMo evaluation services](https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html).

- **B:** Preferred and rejected pairs are the input for preference tuning such as DPO, not SFT.
- **C:** Chunking and embedding documents is retrieval ingestion. SFT needs input–output examples.
- **D:** Reward scores belong to reinforcement-style training, not a supervised style-transfer job.

### Q10
- domain: D7
- subtopic: D7.6
- objective: 7.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A team wants to run the same evaluation (same dataset, metrics and judge settings) against three candidate models every week and compare results over time. How should this be structured in NeMo Evaluator?

A. One target per model, one reusable config, and a job for each target–config pair each week
B. One target that bundles all three candidate models together, plus a brand-new config written each week
C. One config per model, with the dataset stored inside each target definition
D. Jobs only, because Evaluator derives targets and configs from each job's results

#### Explanation
NeMo Evaluator separates what is evaluated (targets), how it is evaluated (configs) and an execution (jobs). One config reused across three targets keeps the method identical, so week-to-week and model-to-model differences reflect the models.

NVIDIA implementation reference: [NeMo evaluation services](https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html).

- **B:** A new config each week changes the method and breaks comparability. A target is one subject of evaluation, not a bundle.
- **C:** The dataset and metrics belong in the config. Duplicating them per model invites drift between models.
- **D:** A job combines an existing target and config. It does not produce them.

### Q11
- domain: D7
- subtopic: D7.7
- objective: 7.4
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: C

An MLOps team runs Triton Inference Server with a repository of 40 models, of which only a handful are needed at any time. Its deployment controller must load and unload models through API calls, and Triton must not react on its own to files changing in the model repository. Which model control mode fits?

A. `NONE`
B. `POLL`
C. `EXPLICIT`
D. `POLL` with a very long `--repository-poll-secs`

#### Explanation
In `EXPLICIT` mode, models are loaded and unloaded only through the model-control API (or listed at start-up). This gives the controller full control and ignores repository changes.

NVIDIA implementation reference: [Triton model serving](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_management.html).

- **A:** `NONE` loads everything at start-up and does not accept load or unload requests.
- **B:** `POLL` reacts to repository changes, which is what the team wants to avoid. Triton's docs also advise against it in production.
- **D:** A longer interval still means Triton acts on file changes by itself, only later.

### Q12
- domain: D7
- subtopic: D7.7
- objective: 7.4
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

A team serves an ONNX document classifier on Triton, called as a tool by an agent. GPU utilization is low and throughput is poor because requests arrive one at a time. The team enables dynamic batching. Which setting lets Triton wait a little so it can form larger batches, trading a small added latency for throughput?

A. `max_queue_delay_microseconds` in the `dynamic_batching` block
B. The `count` value in the model's `instance_group` configuration block
C. Starting the server with `--model-control-mode=poll`
D. The step order in an ensemble scheduler configuration

#### Explanation
`max_queue_delay_microseconds` sets how long the dynamic batcher may hold a request while waiting for others to join its batch. A small delay can greatly improve throughput for a model that receives many small requests.

NVIDIA implementation reference: [Triton batching](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/batcher.html).

- **B:** Instance count adds parallel copies of the model. It does not make batches larger.
- **C:** Model control mode is about loading models, not batching requests.
- **D:** Ensembles chain models. They do not control how requests are grouped for one model.

### Q13
- domain: D7
- subtopic: D7.8
- objective: 7.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A pharmacy voice assistant uses Riva TTS. It mispronounces a handful of drug brand names every time, while the rest of its speech sounds fine. The team does not want to retrain the voice. What is the BEST fix?

A. Fine-tune the TTS acoustic model on studio recordings of each drug name being spoken
B. Specify the pronunciations with the SSML `phoneme` tag or a custom pronunciation dictionary
C. Switch the voice to offline synthesis so that each sentence is synthesized as one complete unit
D. Add the drug names to the word-boosting list of the assistant's Riva ASR requests

#### Explanation
Riva TTS supports pronunciation control without retraining. SSML `phoneme` sets a word's phonetic spelling in the request, and a custom dictionary of grapheme–phoneme pairs applies it to every request. Both are the intended tools for a small set of problem words.

NVIDIA implementation reference: [Riva speech services](https://docs.nvidia.com/deeplearning/riva/user-guide/docs/index.html).

- **A:** Fine-tuning is costly and slow, which conflicts with the no-retraining constraint.
- **C:** Offline synthesis changes when audio is returned, not how a word is pronounced.
- **D:** Word boosting helps speech recognition hear words. It does not affect how TTS speaks them.

### Q14
- domain: D7
- subtopic: D7.9
- objective: 7.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A manufacturer's legal team will approve an LLM only if the company can fine-tune it on proprietary maintenance logs and run it entirely on its own GPUs, with no calls to an outside API. The team is evaluating the NVIDIA Nemotron family. Which property of Nemotron models matters MOST for this requirement?

A. Nemotron models can only be reached through NVIDIA-hosted endpoints, which NVIDIA fine-tunes on request for each customer
B. Nemotron models use a proprietary tokenizer, which means they must be fine-tuned inside the build.nvidia.com browser playground
C. Nemotron models are free only as long as they are called through build.nvidia.com, with self-hosting reserved for NVIDIA partners
D. Nemotron weights are openly published under an NVIDIA open model license that permits commercial use

#### Explanation
Nemotron models are published as open weights (for example on Hugging Face and NGC) under NVIDIA's open model licenses, which allow commercial use. That lets the company fine-tune them (for example with NeMo Customizer) and serve them on its own GPUs as NIMs, with no external API calls.

NVIDIA implementation reference: [NVIDIA model cards](https://huggingface.co/nvidia).

- **A:** The weights are downloadable, so the models are not limited to hosted endpoints, and the company does its own fine-tuning.
- **B:** Fine-tuning is done with standard tooling on your own infrastructure, not in a browser playground.
- **C:** Self-hosting is not reserved for partners. Production use is covered through NVIDIA AI Enterprise for NIM, and the open weights themselves can be used under their license.

### Q15
- domain: D7
- subtopic: D7.10
- objective: 7.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

An engineer runs `docker login nvcr.io` to pull a NIM image. They enter their NGC account email as the username and their NGC API key as the password, and the login fails. What should the username be?

A. The name of the NGC organization that owns the subscription
B. The literal string `$oauthtoken`
C. The account email address written entirely in lowercase
D. The first characters of the API key, followed by the org name

#### Explanation
For the NGC registry, the username is the fixed string `$oauthtoken` for all users and the password is the NGC API key. The key identifies the user.

NVIDIA implementation reference: [NVIDIA AI Enterprise lifecycle](https://docs.nvidia.com/ai-enterprise/lifecycle/latest/application-software.html).

- **A:** The org name is not used as the registry username.
- **C:** Email addresses are not accepted as the username for key-based login.
- **D:** This is not a valid login format.

### Q16
- domain: D7
- subtopic: D7.10
- objective: 7.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: D

A research team is building a proof of concept that needs the newest NVIDIA AI Enterprise framework features as soon as they are released. It will not run production traffic and is happy to re-test often. Which release branch fits?

A. Production Branch
B. Long-Term Support Branch
C. Infrastructure Branch
D. Feature Branch

#### Explanation
Feature Branches ship monthly with the latest features and optimizations and have a short support window. They are aimed at development, testing, research and proofs of concept.

NVIDIA implementation reference: [NVIDIA AI Enterprise lifecycle](https://docs.nvidia.com/ai-enterprise/lifecycle/latest/application-software.html).

- **A:** Production Branches trade newest features for API stability over about nine months. That suits production systems.
- **B:** The LTSB is for regulated environments that need about three years of stability. It is the opposite of what a PoC chasing new features needs.
- **C:** The Infrastructure Branch covers drivers, Kubernetes operators and the container runtime, not AI framework features.

### Q17
- domain: D7
- subtopic: D7.11
- objective: 7.2
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A cluster admin partitions some H100s into 1g.10gb instances and others into 3g.40gb, and leaves a few GPUs unpartitioned. Pod specs must request a specific slice size. Which NVIDIA GPU Operator MIG strategy exposes resources this way?

A. `single`, which exposes every MIG slice under the generic `nvidia.com/gpu` resource
B. `mixed`, which exposes profile-specific resources such as `nvidia.com/mig-1g.10gb`
C. Time-slicing, which advertises each MIG slice as a replica of `nvidia.com/gpu`
D. CUDA MPS, which gives each pod a fixed percentage of the GPU's streaming multiprocessors

#### Explanation
With the `mixed` strategy, MIG and non-MIG GPUs can coexist on a node, and each slice type appears as its own resource name. Pods can then request exactly the size they need.

NVIDIA implementation reference: [NVIDIA MIG guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/index.html).

- **A:** `single` exposes slices as `nvidia.com/gpu` and expects a uniform layout, so pods cannot pick a slice size.
- **C:** Time-slicing shares a GPU in turns. It is not how MIG slice types are advertised.
- **D:** MPS is a separate sharing mechanism with no hardware memory isolation. It does not expose MIG profiles.

### Q18
- domain: D7
- subtopic: D7.12
- objective: 7.5
- type: multi
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A, B

The pipeline is evaluating NVIDIA RAPIDS/cuVS acceleration for its data or vector-search stage.

A data team's chunk-metadata cleanup is a 2,000-line pandas script that runs for hours before each re-index. GPUs are available and the team wants acceleration without a rewrite. Which TWO statements about `cudf.pandas` are correct? (Choose two.)

A. The existing script can run unchanged, for example with `python -m cudf.pandas script.py`
B. Operations that cuDF does not support fall back to CPU pandas automatically
C. The script must first be ported so that it imports `cudf` instead of `pandas`
D. Unsupported operations raise an error, so the script must be audited before it can run
E. It also builds approximate nearest-neighbor indexes over any embedding columns

#### Explanation
`cudf.pandas` is a zero-code-change accelerator. It replaces pandas with proxy objects that try each operation on the GPU first and fall back to CPU pandas, moving data only when needed.

NVIDIA implementation reference: [NVIDIA cuVS](https://github.com/rapidsai/cuvs).

- **C:** No port is needed. That is the point of the `cudf.pandas` mode.
- **D:** Unsupported operations do not fail. They run on the CPU.
- **E:** Vector index building is what cuVS does. `cudf.pandas` accelerates DataFrame operations.

### Q19
- domain: D7
- subtopic: D7.2
- objective: 7.3
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: B

A travel company's orchestrator agent, built by another team on a different framework, should hand whole "rebook this trip" tasks to the rebooking agent that your team built with NeMo Agent Toolkit. The orchestrator should also be able to find out what your agent can do from a published description. Which capability fits BEST?

A. `nat mcp serve`, which publishes each rebooking function as a separate MCP tool
B. `nat a2a serve`, which publishes the workflow as an A2A agent with an Agent Card
C. `nat serve`, and then sharing the service's OpenAPI documentation page with the other team
D. `nat eval`, and then sharing the evaluation report as a description of what the agent can do

#### Explanation
The Agent-to-Agent (A2A) protocol is for delegating tasks between agents. `nat a2a serve` publishes the workflow as an A2A agent, exposes its functions as skills, and serves an Agent Card at `/.well-known/agent-card.json` that other agents use for discovery.

NVIDIA implementation reference: [NVIDIA inference and agent resources](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **A:** MCP exposes tools, so the orchestrator would have to run the rebooking logic itself instead of delegating the task.
- **C:** A plain REST endpoint works, but it has no standard agent discovery or task semantics, so each integration is custom.
- **D:** An evaluation report describes quality. It is not a machine-readable capability description.

### Q20
- domain: D7
- subtopic: D7.12
- objective: 7.5
- type: single
- difficulty: intermediate
- focus: nvidia-implementation
- answer: A

The pipeline is evaluating NVIDIA RAPIDS/cuVS acceleration for its data or vector-search stage.

A team's Milvus cluster takes hours to build indexes over 200 million embeddings, and query throughput falls short at peak. The cluster has GPUs, and the team wants to keep Milvus. What is the most direct option?

A. Use Milvus's GPU index types, which are built on NVIDIA cuVS, such as a CAGRA graph index
B. Replace Milvus with cuDF DataFrames that hold the vectors and are filtered on every query
C. Run the Milvus server process under `cudf.pandas` so that its internal operations use the GPU
D. Load the embeddings into the NeMo Retriever reranking NIM, which indexes them on its GPU

#### Explanation
cuVS is integrated into several vector databases and libraries, including Milvus. Milvus's GPU indexes (for example CAGRA) use it for fast GPU index builds and high-throughput search without leaving the database.

NVIDIA implementation reference: [NVIDIA cuVS](https://github.com/rapidsai/cuvs).

- **B:** DataFrame filtering is not an approximate nearest-neighbor index and would not scale to 200 million vectors.
- **C:** `cudf.pandas` accelerates Python pandas code. It does nothing for a database server.
- **D:** A reranker scores a short candidate list. It does not store or index a corpus.

### Q21
- domain: D7
- subtopic: D7.1
- objective: 7.2
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, B, C

A platform engineer runs `list-model-profiles` in an LLM NIM and sees profile descriptions such as `vllm-bf16-tp2-pp1` and `vllm-bf16-tp1-pp1-lora`. A change board wants to know what pinning a profile fixes about the deployment. Which THREE attributes does a NIM model profile encode? (Choose three.)

A. The inference backend engine that runs the model
B. The numeric precision or quantization format of the weights
C. The tensor-parallel degree, and so how many GPUs one replica uses
D. The maximum number of concurrent client connections that the NIM will accept
E. The NGC entitlement tier of the API key that downloaded the model

#### Explanation
A profile is a validated combination of backend, precision (such as bf16, fp8 or nvfp4), tensor and pipeline parallelism, and optionally LoRA support, as the `<backend>-<precision>-tp<N>-pp<M>[-lora]` naming shows. Pinning one fixes these choices, and with them how many GPUs each replica needs.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **D:** Concurrency is limited by server settings and memory, not by the profile identity.
- **E:** The API key authorizes downloads. It has no role in what the profile contains.

### Q22
- domain: D7
- subtopic: D7.1
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A SaaS vendor serves about 300 customer-specific LoRA adapters from one base-model LLM NIM. An architect writes a design note for the operations team. Which statement in the note is NOT accurate?

A. A client selects its customer's adapter by putting the adapter's name in the `model` field of the request
B. `/v1/models` lists the base model and every available adapter, which is useful for checks after a deployment
C. An adapter trained on a different base model can be served as long as that model's hidden size matches
D. Each adapter adds little GPU memory compared with a separate model, because every adapter shares the base model's weights

#### Explanation
LoRA weights are tied to the exact base model they were trained on, so every adapter must come from that base model. Matching tensor shapes (such as hidden size) is not enough, because the learned low-rank updates only make sense on the original weights.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Accurate. The request's `model` field names the adapter.
- **B:** Accurate. `/v1/models` returns the base model and the adapters.
- **D:** Accurate. Adapters hold only small low-rank matrices on top of the shared base weights, which is why hundreds can be served from one NIM.

### Q23
- domain: D7
- subtopic: D7.1
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A team deploys a long-context model NIM (NIM for LLMs 2.x) on a single 48 GB GPU. `list-model-profiles` marks the compatible profile as low-memory: the weights fit, but the KV cache for the model's full default context window does not. The agent's prompts never exceed 16K tokens. Which change is MOST appropriate?

A. Set `NIM_TENSOR_PARALLEL_SIZE=2` on the single GPU so that the model is split into two halves
B. Pin, with `NIM_MODEL_PROFILE`, the throughput-optimized profile built for a larger GPU
C. Unset `NIM_CACHE_PATH` so that the model streams from NGC straight into GPU memory
D. Set `NIM_MAX_MODEL_LEN` to cover the agent's needs (for example 16384) so the KV cache fits

#### Explanation
In NIM 2.x, `list-model-profiles` classifies a profile as low-memory when the weights fit but the default sequence length does not, and suggests a smaller maximum length. `NIM_MAX_MODEL_LEN` caps the context window. That shrinks the KV cache the engine must reserve, and it costs nothing here because the agent never uses more than 16K tokens.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **A:** Tensor parallelism splits a model across several GPUs. With one GPU there is nothing to split across.
- **B:** A profile for a larger GPU is not compatible with this hardware, and forcing it fails.
- **C:** The cache location has no effect on how much GPU memory the KV cache needs.

### Q24
- domain: D7
- subtopic: D7.1
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A support platform serves per-customer LoRA adapters on one base-model NIM from a mounted `NIM_PEFT_SOURCE` directory. New customers are onboarded daily. Each new adapter only becomes selectable after a pod restart, which drops in-flight chats. All adapters are trained on the same base model. What should the team change?

A. Set `NIM_PEFT_REFRESH_INTERVAL` so NIM rescans the adapter directory on a schedule and picks up new adapters
B. Merge each new adapter into the base weights and deploy a separate NIM for each new customer
C. Set `NIM_SERVED_MODEL_NAME` to the newest customer's adapter name after each onboarding
D. Move the adapters into the model cache path so the profile selector finds them at request time

#### Explanation
With a refresh interval set, NIM checks the PEFT source directory every N seconds and registers new adapters without a restart. Clients then select an adapter by putting its name in the request's `model` field, and `/v1/models` lists it.

NVIDIA implementation reference: [NIM model profiles](https://docs.nvidia.com/nim/large-language-models/latest/deployment/model-profiles-and-selection.html).

- **B:** Merging removes the benefit of one shared base model. It multiplies GPU cost and still needs deployments.
- **C:** The served name is the base model's alias. Changing it does not register new adapters, and it would break existing clients.
- **D:** The model cache and profile selection deal with base-model artifacts at start-up, not adapter discovery.

### Q25
- domain: D7
- subtopic: D7.2
- objective: 7.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A bank ran its NeMo Agent Toolkit claims workflow at several concurrency levels on a 2-GPU test deployment. For launch it must support 200 concurrent users with a p95 workflow runtime of 10 seconds, and finance wants a GPU count backed by data before buying hardware. Which toolkit capability is designed for this estimate?

A. `nat eval` with the profiler's bottleneck analysis, then multiplying the test GPU count by 100 to scale from 2 users to 200
B. `nat optimize`, which picks the GPU count as one of the hyperparameters it searches while tuning the workflow's prompts
C. The profiler's `concurrency_spike_analysis`, which reports the GPU count at which tool-call concurrency stops spiking
D. `nat sizing calc`, which uses metrics collected at several concurrencies plus the target users and p95 runtime to estimate the GPUs needed

#### Explanation
`nat sizing calc` (from the profiler package) estimates GPU requirements from metrics gathered at different concurrencies, online or from earlier runs. It takes inputs such as target users, target p95 workflow runtime or LLM latency, and the GPU count used in the test, and produces the estimate with plots.

NVIDIA implementation reference: [NVIDIA inference and agent resources](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **A:** Bottleneck analysis finds hotspots. Linear multiplication ignores how latency grows with concurrency and has no basis in the data.
- **B:** The optimizer tunes workflow parameters and prompts against eval metrics. It does not size hardware.
- **C:** Concurrency-spike analysis flags moments with many concurrent function calls. It does not calculate GPU counts.

### Q26
- domain: D7
- subtopic: D7.2
- objective: 7.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A team has a NeMo Agent Toolkit workflow and a 300-item evaluation dataset that it scores with `nat eval`. It wants an automated search over LLM temperature, the choice between two NIM-hosted models, and alternative wordings of the planner prompt, to find the combination with the best accuracy at acceptable latency. Which toolkit capability is built for this?

A. `nat eval` over a larger dataset, followed by picking the best of several manual runs by hand
B. The profiler's `workflow_runtime_forecast`, which predicts the fastest configuration
C. `nat optimize`, which tunes numeric parameters and evolves prompts against eval metrics
D. `nat finetune`, which trains the planner prompt's wording into the model weights

#### Explanation
`nat optimize` runs the workflow over an eval dataset while searching a defined space. It uses Optuna for numerical hyperparameters and model choices, and a genetic algorithm for prompt variants, scoring each trial on the metrics you specify, including latency.

NVIDIA implementation reference: [NVIDIA inference and agent resources](https://docs.nvidia.com/nemo/agent-toolkit/latest/).

- **A:** This could work but is manual and slow, which is exactly what the optimizer automates.
- **B:** Forecasts predict runtime and token usage. They do not search configurations.
- **D:** `nat finetune` runs reinforcement-learning fine-tuning that changes model weights. It is expensive and is not a search over prompts, models and parameters.

### Q27
- domain: D7
- subtopic: D7.3
- objective: 7.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A retail bank uses the `jailbreak detection model` input rail backed by a self-hosted NemoGuard JailbreakDetect NIM. During a network incident, the NIM could not be reached for 40 minutes. Users saw no errors, but a later review found that known jailbreak prompts reached the main LLM in that window. What explains this, and what is the BEST mitigation?

A. The rail cached a "safe" verdict for repeated prompts before the outage, so the cache must be cleared after each incident
B. Input rails only take effect when dialog rails are also configured, so a dialog flow must be added to the config
C. The main LLM's own safety training overrides the rail's decision, so the LLM's temperature should be lowered
D. The rail fails open when the detector is unreachable, so alert on detector health and add rails that don't depend on it

#### Explanation
NeMo Guardrails documents that jailbreak detection fails open. On a connection failure, timeout or error response, the rail logs the problem and lets the request through, with no error to the caller. Protection therefore depends on monitoring the detector's availability and on defense in depth from checks that don't share its failure mode.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **A:** Guardrails can cache detector verdicts, but a cache only replays verdicts the detector actually returned. These requests passed because the detector could not be called at all.
- **B:** Input rails run on their own. Dialog rails are not a prerequisite.
- **C:** The rail never blocked anything in that window, so nothing was overridden. Temperature does not replace a jailbreak check.

### Q28
- domain: D7
- subtopic: D7.3
- objective: 7.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A team switches its content-safety input rail to a reasoning-based NVIDIA content-safety guard model. Afterwards, many harmless messages are blocked. Logs show the guard's replies come back empty with `finish_reason="length"`. What is the MOST likely fix?

A. Raise `max_tokens` on the content-safety prompt task so the guard can finish reasoning and emit a verdict
B. Move the content-safety flow from the input rails to the output rails, where more tokens are allowed
C. Lower the main LLM's sampling temperature so that the draft responses it produces are judged safer by the guard
D. Point the flow's `$model=` parameter at the main model so both calls share one endpoint

#### Explanation
Reasoning guards spend tokens on a reasoning trace before the verdict. If the token limit runs out first, the reply is empty, and the output parser usually treats empty output as unsafe, which blocks harmless input. NeMo Guardrails lets you set `max_tokens` per prompt task, with a default of 1024 when it is not set.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **B:** The problem is the token budget, not which side the rail runs on. It would also stop screening user input.
- **C:** This is an input check on the user's message. The main LLM's temperature plays no part.
- **D:** This replaces a purpose-built safety classifier with a general model and does not fix the truncation.

### Q29
- domain: D7
- subtopic: D7.3
- objective: 7.1
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, B

A NeMo Guardrails service executes independent content-safety, topic-control, and jailbreak input checks, each backed by an appropriate model/NIM. They currently run sequentially. The installed version supports parallel execution for this rail group. Which TWO conditions should govern enabling it? (Choose two.)

A. Verify that no check depends on another check's transformed input or result
B. Benchmark latency and guard-service capacity while preserving the intended fail/block behavior for every check
C. Return immediately after the first approving check and ignore slower checks
D. Assume parallel checks reduce total guard-model token cost to one call
E. Apply the parallel setting without checking version support or dependency semantics

#### Explanation
Parallel rails can reduce critical-path latency when the checks are independent, but all required results and error policies still matter. Parallelism also increases instantaneous serving demand; validate it at the intended traffic level.

NVIDIA implementation reference: [NVIDIA RAG Blueprint](https://github.com/NVIDIA-AI-Blueprints/rag).

- **C:** Any remaining required check may block the input.
- **D:** Concurrency overlaps work; it does not eliminate the checks.
- **E:** Configuration support and independence are explicit prerequisites.

### Q30
- domain: D7
- subtopic: D7.3
- objective: 7.1
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A team's `config.yml` defines NemoGuard NIMs in the `models` section with `engine: nim` and a `base_url`, and its content-safety and topic-control rails work. It then adds `jailbreak detection model` to the input rails, and adds a `models` entry with the JailbreakDetect NIM's URL. The rail never reaches that NIM. What is the MOST likely cause?

A. The jailbreak rail reads its service endpoint from `rails.config.jailbreak_detection`, not from the `models` section
B. Jailbreak detection can only run as an output rail, so the input-rail entry is ignored silently
C. The flow name needs `$model=jailbreak` appended, in the same way as the content-safety flows
D. Only one NemoGuard NIM can be active in a single Guardrails configuration at any one time

#### Explanation
Content safety and topic control choose their model with a `$model=` parameter that points into the `models` section. Jailbreak detection calls its own service endpoint, configured under `rails.config.jailbreak_detection`, and does not read model parameters. Adding a `models` entry therefore does not change where the rail sends its requests.

NVIDIA implementation reference: [NeMo Guardrails boundaries](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types).

- **B:** Jailbreak detection is an input rail.
- **C:** The jailbreak flow does not select its detector through `$model=`, so adding it changes nothing.
- **D:** Several NemoGuard checks can be combined in one configuration.

### Q31
- domain: D7
- subtopic: D7.4
- objective: 7.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

To raise recall, a team changes its RAG agent to pull 2,000 candidates from vector search and send all of them to the NeMo Retriever reranking NIM for every query. Requests now fail, and in tests with the limit worked around, reranking alone takes several seconds. What is the BEST correction?

A. Keep 2,000 candidates, and cache the reranker's scores for each passage so later queries can reuse them
B. Swap the cross-encoder reranker for the embedding NIM, scoring all 2,000 candidates by cosine similarity instead
C. Keep 2,000 candidates, but set `truncate` to `END` so that every query–passage pair is shorter and the request succeeds
D. Retrieve a moderate candidate set (on the order of 100) and rerank only those, keeping each request within the NIM's passage limit

#### Explanation
A cross-encoder scores every query–passage pair, so cost grows linearly with the number of candidates. The reranking API also caps the number of passages per request (up to 512). The standard two-stage design retrieves a candidate pool large enough for recall and reranks only that pool, which bounds latency.

NVIDIA implementation reference: [NVIDIA enterprise RAG architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** Reranker scores depend on the query, so per-passage caching can't be reused across different queries.
- **B:** This removes the precision gain that the reranker provides, and the team added it for exactly that.
- **C:** Truncation shortens each pair but does not reduce the number of passages, so both the passage limit and the linear cost remain.

### Q32
- domain: D7
- subtopic: D7.4
- objective: 7.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A RAG agent drops every chunk whose score from the NeMo Retriever reranking NIM is below 0.5, on the assumption that scores are probabilities. On some queries it discards all chunks, including relevant ones. On others it keeps weak ones. What is the underlying mistake, and what is a better approach?

A. The reranker returns cosine distances, where lower means more relevant, so the comparison should be inverted
B. The reranker reuses the vector store's similarity scores, so these should be normalized before the rerank call
C. The API returns raw logits, not probabilities; keep the top-k by rank, or tune a threshold on labeled data
D. Scores are probabilities, but they are only calibrated when exactly 512 passages are sent in a request

#### Explanation
The ranking API returns, for each passage, its index and a `logit`, sorted in descending order. These are unnormalized model outputs, so a fixed 0.5 cut-off has no stable meaning across queries. Rank-based selection, or a threshold tuned on labeled data (for example after a sigmoid), behaves predictably.

NVIDIA implementation reference: [NVIDIA enterprise RAG architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** The score is a relevance logit where higher is better, not a distance.
- **B:** The reranker ignores upstream scores and uses only the query and passage text.
- **D:** 512 is the maximum number of passages per request, not a calibration condition. The scores are still logits.

### Q33
- domain: D7
- subtopic: D7.4
- objective: 7.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A compliance team enables self-reflection in the NVIDIA RAG Blueprint (context-relevance and response-groundedness checks). Groundedness improves, but p95 latency roughly doubles on hard queries and GPU load rises. Which explanation and tuning are MOST accurate?

A. Reflection re-ingests the source documents on every query, so ingestion should be scheduled off-peak
B. Reflection switches off the reranker, so many more chunks reach the LLM, and the reranker should be turned back on
C. Reflection switches the vector store to exact search, so the approximate index should be restored
D. Reflection adds extra LLM calls that retry up to a cap; lower the cap or thresholds, or use a smaller judge model

#### Explanation
The Blueprint's reflection judges context relevance and answer groundedness with an extra LLM. When a score is below its threshold it retries, up to a maximum loop count. Hard queries trigger more loops, so latency and GPU load go up. The documented settings (loop limit, thresholds, and which reflection model and endpoint to use) are the tuning levers.

NVIDIA implementation reference: [NVIDIA RAG deployment architecture](https://docs.nvidia.com/enterprise-reference-architectures/enterprise-rag-deployment-guide/latest/enterprise-rag-on-enterprise-ra.html).

- **A:** Reflection works at query time on retrieved context and answers. It does not re-ingest documents.
- **B:** Reflection and reranking are independent features.
- **C:** Reflection does not change the vector index type.

### Q34
- domain: D7
- subtopic: D7.5
- objective: 7.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

An engineering firm wants its chat assistant to answer questions such as "which of our three pump suppliers changed torque specs between 2023 and 2025?". These questions span several internal documents and need decomposition, but the firm wants a short, cited chat answer within seconds. Long research reports are out of scope. It already runs the NVIDIA RAG Blueprint. What is the BEST next step?

A. Enable the RAG Blueprint's agentic RAG mode, which plans the question, runs parallel sub-searches and synthesizes the answer
B. Replace the RAG Blueprint with AI-Q, since only AI-Q can answer a question that spans several documents
C. Move to the Video Search and Summarization Blueprint, because it aggregates information across long inputs
D. Raise the vector search top-k to 200 so that every relevant document lands in the same prompt

#### Explanation
The RAG Blueprint includes an agentic RAG pipeline for multi-hop, ambiguous and cross-document queries. It is a plan-and-execute flow with scope discovery, parallel sub-tasks and synthesis, and it can be enabled per request. It keeps the chat-style answer and reuses the existing deployment.

NVIDIA implementation reference: [NVIDIA AI Blueprints](https://github.com/NVIDIA-AI-Blueprints).

- **B:** AI-Q targets deeper research and report generation. The firm doesn't need that, and a migration is not required for multi-document Q&A.
- **C:** VSS is for video. The inputs here are documents.
- **D:** A huge top-k floods the context, adds cost and latency, and does not decompose the comparison across suppliers and years.

### Q35
- domain: D7
- subtopic: D7.6
- objective: 7.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

A team ran a full-weight SFT job (not LoRA) in NeMo Customizer to build a domain model. They try to serve it the way they serve their LoRA adapters, by placing the output in the base NIM's adapter directory, and it fails. Why, and what is the correct approach?

A. The adapter directory only accepts files below a fixed size, so the output should be compressed first
B. Full SFT outputs can only be used inside Customizer and Evaluator, so they cannot be served by a NIM
C. The base NIM needs `NIM_MODEL_PROFILE` set to a `-lora` profile before it will accept full-weight outputs
D. Full SFT produces a complete new set of weights, which must be deployed as its own model in a NIM, not loaded as an adapter

#### Explanation
LoRA produces small adapter weights that attach to an unchanged base model, which is why many adapters can be loaded dynamically onto one NIM. Full SFT updates all the weights, so the result is a new model. It needs its own deployment, with the GPU footprint of the full model.

NVIDIA implementation reference: [NeMo evaluation services](https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html).

- **A:** The issue is the kind of artifact, not its file size.
- **B:** Fully fine-tuned models can be deployed for inference. They are just deployed as models, not adapters.
- **C:** LoRA-capable profiles host adapters. They do not turn a full checkpoint into an adapter.

### Q36
- domain: D7
- subtopic: D7.6
- objective: 7.3
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, B

After a data migration, answer quality in a team's RAG pipeline dropped. They want to use NeMo Evaluator to find out whether the drop comes from retrieval or from generation. Which TWO evaluations should they run? (Choose two.)

A. A retriever-pipeline evaluation with metrics such as Recall@K and NDCG@K against labeled relevant documents
B. A RAG-pipeline evaluation with metrics such as faithfulness and answer relevancy on the generated answers
C. An academic benchmark from a code-generation harness, run against the base LLM on its own
D. A BFCL function-calling benchmark run against the embedding model used by the retriever
E. A NeMo Customizer LoRA job, comparing the training loss before and after the migration

#### Explanation
Evaluator supports retriever evaluation (for example Recall@K and NDCG@K) and RAG evaluation (for example faithfulness, answer relevancy and context precision). Running both isolates the fault. If retrieval metrics fell, the migration broke the index. If retrieval holds but faithfulness fell, the problem is generation or prompting.

NVIDIA implementation reference: [NeMo evaluation services](https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html).

- **C:** Code benchmarks measure general LLM ability. They say nothing about this pipeline's retrieval or grounding.
- **D:** BFCL tests function calling by LLMs. It does not apply to an embedding model.
- **E:** Training loss is not a diagnostic for a deployed retrieval pipeline, and nothing was retrained.

### Q37
- domain: D7
- subtopic: D7.6
- objective: 7.3
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A platform team uses NeMo Customizer to produce new LoRA adapters every week. Today an engineer downloads each adapter, bakes it into a custom NIM image and redeploys, which takes a day and restarts serving. The base model and NIM stay the same. What is the BEST way to shorten this?

A. Switch every weekly job to full-weight SFT so each output is a complete model that the NIM can load directly
B. Point the NIM's PEFT source at the store where Customizer publishes adapters, so they load dynamically
C. Merge all adapters into one set of base weights each week and deploy that merged model in place of the base
D. Run the adapters inside NeMo Evaluator, which also serves them to production traffic after the eval job

#### Explanation
NVIDIA's customization docs describe LoRA adapters produced by Customizer being loaded dynamically from the Entity Store by a NIM whose `NIM_PEFT_SOURCE` points there. New adapters become available without rebuilding images or redeploying the base model.

NVIDIA implementation reference: [NeMo evaluation services](https://docs.nvidia.com/nemo/microservices/latest/evaluate/index.html).

- **A:** Full SFT produces full models that each need their own deployment. That is slower and costs more GPU.
- **C:** Merging mixes the adapters' behaviors, prevents choosing an adapter per request, and still needs a redeploy.
- **D:** Evaluator measures models. It is not a production serving layer.

### Q38
- domain: D7
- subtopic: D7.7
- objective: 7.4
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, B

A research lab has fine-tuned an LLM whose architecture TensorRT-LLM supports, but NVIDIA has not packaged the model as a NIM. The platform team is willing to own the serving stack and wants NVIDIA-optimized inference such as in-flight batching, paged KV cache and quantization. Which TWO options fit? (Choose two.)

A. Serve it with TensorRT-LLM's own OpenAI-compatible server, `trtllm-serve`, built on its LLM API
B. Serve it with Triton Inference Server through Triton's TensorRT-LLM backend
C. Serve it with `nat serve`, which loads the model weights into GPU memory for the workflow
D. Serve it with Riva, which can host arbitrary transformer language models for text generation
E. Wait for NeMo Customizer to package a NIM from the checkpoint once the fine-tuning job ends

#### Explanation
Without NIM, the do-it-yourself NVIDIA paths are TensorRT-LLM directly (its PyTorch-based LLM API and `trtllm-serve`) or Triton with the TensorRT-LLM backend. Both provide the optimizations while the team manages the stack.

NVIDIA implementation reference: [Triton model serving](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_management.html).

- **C:** `nat serve` exposes an agent workflow over HTTP. It calls LLM endpoints and does not serve model weights.
- **D:** Riva serves speech AI models (ASR, TTS, translation), not general LLMs.
- **E:** Customizer produces fine-tuned models and adapters. It does not create a NIM for an architecture that has none.

### Q39
- domain: D7
- subtopic: D7.7
- objective: 7.4
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A document-understanding service on Triton runs an OCR model on each page. It must then call a table-structure model only when the OCR output contains a table, and skip it otherwise. The number of downstream calls varies from page to page. Which Triton feature fits this conditional, data-dependent flow?

A. A static ensemble, because ensemble configs can express if/else branches between their steps
B. Business Logic Scripting (BLS) in a Python-backend model that calls the other models conditionally
C. Dynamic batching with a `preferred_batch_size` chosen separately for pages with and without tables
D. The `POLL` model control mode, so the table model loads only when a page containing a table arrives

#### Explanation
An ensemble is a fixed pipeline of models. BLS lets a Python-backend model run custom logic, including branches and loops, and call other Triton models from inside it. That fits calls that depend on intermediate results.

NVIDIA implementation reference: [Triton business logic scripting](https://docs.nvidia.com/deeplearning/triton-inference-server/archives/triton-inference-server-2570/user-guide/docs/user_guide/bls.html).

- **A:** Ensembles connect model inputs and outputs in a static graph. Data-dependent branching is the case BLS exists for.
- **C:** Batching groups requests for throughput. It does not add conditional logic.
- **D:** Model control handles loading models, not routing each request. Loading on demand would also add large latency.

### Q40
- domain: D7
- subtopic: D7.8
- objective: 7.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A publisher uses Riva TTS to produce narration for 5,000 help-center articles overnight. Nobody listens live. The job must finish inside the batch window at the lowest possible GPU cost. Which synthesis mode fits BEST?

A. Streaming synthesis, since returning audio chunks early always gives higher overall throughput
B. Streaming synthesis with sentence-level splitting, to reduce the time until the first audio plays
C. Offline (batch) synthesis, which returns audio when the whole sequence is done and can reach higher throughput
D. Riva ASR with inverse text normalization, to turn the article text into a speech-ready form

#### Explanation
Riva documents that offline synthesis returns audio only after the full sequence is generated and can achieve higher throughput. Streaming lowers time to first audio, which matters for live conversations, not for an unattended batch job.

NVIDIA implementation reference: [NVIDIA RAG Blueprint](https://github.com/NVIDIA-AI-Blueprints/rag).

- **A:** Streaming improves latency to first audio. It does not always improve throughput.
- **B:** First-audio latency is irrelevant when nobody listens live.
- **D:** ASR converts speech to text. It does not synthesize speech.

### Q41
- domain: D7
- subtopic: D7.8
- objective: 7.5
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, B

A collections call center records two-party calls and transcribes them offline with Riva ASR for compliance review. Reviewers complain that (1) they cannot tell which lines the agent said and which the customer said, and (2) amounts appear as "one thousand two hundred dollars" instead of "$1,200", which breaks their regex checks. Which TWO Riva ASR features address these? (Choose two.)

A. Speaker diarization
B. Inverse text normalization (ITN)
C. Word boosting for the word "dollars"
D. Streaming recognition with interim results
E. Endpointing based on voice activity detection

#### Explanation
Speaker diarization labels which speaker said each word, so agent and customer turns are separated. ITN converts spoken forms into written forms such as currency, dates and numbers, which matches what the regex checks expect.

NVIDIA implementation reference: [Riva speech services](https://docs.nvidia.com/deeplearning/riva/user-guide/docs/index.html).

- **C:** Boosting makes the recognizer more likely to hear a word. The word "dollars" is already recognized, just not formatted as a written amount.
- **D:** Interim results reduce live latency, which does not matter for offline review.
- **E:** Endpointing detects the end of an utterance. It neither separates speakers nor formats numbers.

### Q42
- domain: D7
- subtopic: D7.9
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A telecom support agent uses a Nemotron Nano reasoning model. With reasoning on, accuracy on troubleshooting steps is good, but some turns spend thousands of tokens thinking and break the 4-second response SLO. With reasoning off, accuracy drops unacceptably. The model supports a thinking budget. Which approach fits BEST?

A. Keep reasoning on and set a thinking budget, a cap on reasoning tokens sized to fit the SLO
B. Turn reasoning off, and raise the sampling temperature so the model explores more alternatives
C. Keep reasoning on and lower `max_tokens` for the whole response, cutting the answer off if needed
D. Alternate reasoning on and off on successive turns so that the average cost per turn is halved

#### Explanation
Nemotron Nano models expose a thinking budget, a limit on internal reasoning tokens, so developers can trade some accuracy for predictable latency. It keeps most of the reasoning benefit while bounding the worst case that breaks the SLO.

NVIDIA implementation reference: [NVIDIA model cards](https://huggingface.co/nvidia).

- **B:** Temperature adds randomness, not reasoning, and the accuracy loss from reasoning-off remains.
- **C:** A hard cap on total output can cut the response off during reasoning, before any answer is produced.
- **D:** Alternating by turn ignores which turns need reasoning, and the slow turns still break the SLO.

### Q43
- domain: D7
- subtopic: D7.9
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

An architect is sizing GPUs for Nemotron 3 Nano, a hybrid Mamba-Transformer mixture-of-experts model with about 30B total parameters and roughly 3.5B active per token. A colleague proposes budgeting GPU memory as if it were a 3.5B dense model. What is the correct view?

A. The colleague is right, because only the experts active for a token are ever held in GPU memory
B. Memory must hold all ~30B parameters plus cache; per-token compute tracks the ~3.5B active parameters
C. Memory and compute both scale with the full 30B, so the MoE design gives no speed advantage
D. Memory scales with the active parameters only, while compute per token scales with all of the total parameters

#### Explanation
In a mixture-of-experts model, any token may be routed to any expert, so all expert weights must be resident. Only the selected experts run for each token. That is why MoE gives small-model compute cost with the memory footprint of the total parameter count.

NVIDIA implementation reference: [NVIDIA model cards](https://huggingface.co/nvidia).

- **A:** Experts are chosen per token and per layer. Loading them on demand would be far too slow, so they all stay resident.
- **C:** Compute per token follows the active parameters, which is where MoE gets its speed.
- **D:** This reverses the actual relationship.

### Q44
- domain: D7
- subtopic: D7.9
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A healthcare company is using build.nvidia.com during a design sprint for a patient-facing assistant. Which use of the NVIDIA-hosted API catalog endpoints is LEAST appropriate?

A. Comparing several Nemotron and third-party models on de-identified sample prompts before choosing one
B. Prototyping the agent's tool-calling flow through the OpenAI-compatible API before any GPUs are bought
C. Sending the live assistant's full production traffic, with real patient data, to the trial endpoints
D. Reading a model card and trying the model in the browser before downloading its NIM

#### Explanation
The API catalog's hosted endpoints are meant for exploration and prototyping with Developer Program access. Production use calls for an NVIDIA AI Enterprise path, typically self-hosted NIM, which gives the support, stability and data control that a regulated workload needs. Real patient data on trial endpoints fails on every count.

NVIDIA implementation reference: [NVIDIA model cards](https://huggingface.co/nvidia).

- **A:** Model comparison on de-identified data is a typical catalog use.
- **B:** Prototyping against OpenAI-compatible endpoints before buying hardware is exactly what the catalog supports.
- **D:** Model cards and browser trials are intended catalog uses.

### Q45
- domain: D7
- subtopic: D7.10
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

A startup joined the NVIDIA Developer Program and self-hosts downloadable NIM microservices on four GPUs in one server. Which of the following is NOT covered by its free Developer Program access?

A. Building and testing its agent against the self-hosted NIMs during development
B. Running research experiments that compare several models on its own GPUs
C. Serving its paying customers' production traffic from those NIMs
D. Running an internal proof of concept on a small two-node cluster

#### Explanation
Developer Program members can use downloadable NIMs for development, testing and research on up to two nodes or 16 GPUs. Production use requires an NVIDIA AI Enterprise license, and NVIDIA offers a 90-day trial for that move.

NVIDIA implementation reference: [NVIDIA AI Enterprise lifecycle](https://docs.nvidia.com/ai-enterprise/lifecycle/latest/application-software.html).

- **A:** Development and testing are covered.
- **B:** Research is covered.
- **D:** A PoC on two nodes is inside the development and testing limits.

### Q46
- domain: D7
- subtopic: D7.10
- objective: 7.2
- type: multi
- difficulty: hard
- focus: nvidia-implementation
- answer: A, B

A new engineer is setting up an LLM NIM for the first time on a build server with internet access. In which TWO places is the NGC API key used? (Choose two.)

A. As the password for `docker login nvcr.io`, so the NIM container image can be pulled
B. Passed into the container (for example as `NGC_API_KEY`) so NIM can download model files at start-up
C. As the bearer token that client applications send to the self-hosted NIM's `/v1/chat/completions`
D. As the license key that unlocks MIG partitioning on the server's GPUs before NIM can run
E. On the air-gapped production host later, so NIM can check the cached model files at start-up

#### Explanation
The NGC key authenticates two downloads: pulling the container image from the NGC registry, and the NIM process fetching model artifacts for the selected profile.

NVIDIA implementation reference: [NVIDIA AI Enterprise lifecycle](https://docs.nvidia.com/ai-enterprise/lifecycle/latest/application-software.html).

- **C:** Clients call the self-hosted endpoint. The NGC key authenticates to NGC, not to your NIM.
- **D:** MIG is a GPU feature configured through the driver and tools. It has nothing to do with NGC keys.
- **E:** NVIDIA's air-gap procedure says not to set the key on the offline host. All assets must already be local.

### Q47
- domain: D7
- subtopic: D7.11
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: A

A team has a node of L40S GPUs. It wants to run an embedding NIM and a guard NIM on the same GPU with hardware-isolated memory and fault isolation, as it already does on H100s with MIG. What is the correct assessment?

A. The L40S lacks MIG support; use one GPU per service, or accept sharing without memory isolation
B. The L40S supports MIG with up to seven instances, so the H100 MIG layout can be copied to it without any changes
C. Enable CUDA MPS on the L40S, because MPS gives each process the same dedicated memory and fault isolation as MIG
D. Use the GPU Operator's `mixed` MIG strategy, which emulates MIG partitioning on GPUs without it

#### Explanation
MIG is supported on specific Ampere, Hopper and Blackwell data-center and professional GPUs (such as A100, A30, H100, H200, B200 and some RTX PRO parts). The L40S is not one of them. Hard isolation then means separate GPUs. Time-slicing or MPS improve sharing but do not give MIG's dedicated memory paths and fault isolation.

NVIDIA implementation reference: [NVIDIA MIG guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/index.html).

- **B:** This is false for the L40S. The seven-instance maximum applies to GPUs such as the A100 and H100.
- **C:** MPS allows concurrent processes but gives weaker isolation than MIG, and a fault can affect other clients.
- **D:** MIG strategies only decide how existing MIG devices are advertised. They cannot create MIG on unsupported hardware.

### Q48
- domain: D7
- subtopic: D7.11
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: D

During business hours, a cluster admin changes the `nvidia.com/mig.config` label on an H100 node from `all-1g.10gb` to a balanced layout. The node's MIG state sits at pending, and several inference pods on the node are terminated. What explains this, and how should reconfiguration be done?

A. MIG profiles can only be changed by uninstalling and then reinstalling the GPU Operator on the node
B. A balanced layout is invalid on the H100, because only uniform layouts of a single profile are supported there
C. MIG Manager reconfigures slices live under running pods, so the terminated pods must have come from an unrelated OOM event
D. MIG Manager needs the GPUs idle while reconfiguring; cordon and drain the node or use a maintenance window first

#### Explanation
MIG Manager watches the `nvidia.com/mig.config` label and applies the new layout, but it requires that no user workloads are running on the GPUs being configured. It stops GPU pods as part of the change, and it may need a reboot in some environments. Planned draining avoids surprise outages.

NVIDIA implementation reference: [NVIDIA MIG guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/index.html).

- **A:** Relabeling is the supported way to reconfigure. No reinstall is needed.
- **B:** The H100 supports mixed layouts. The GPU Operator ships balanced example configurations.
- **C:** Reconfiguration is not live. The pods were stopped by the reconfiguration itself.

### Q49
- domain: D7
- subtopic: D7.11
- objective: 7.2
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: C

The platform runs NVIDIA GPU inference services with the stated isolation and resource-sharing requirements.

A team wants to pack several small models onto an H100 80 GB split into seven 1g.10gb MIG instances. One of them is an 8B-parameter LLM served in BF16 with a modest KV cache. Which assessment is correct?

A. It fits, because a MIG instance can borrow spare memory from neighboring instances on the same GPU when it runs short
B. It fits, because BF16 uses one byte per parameter, so the 8B model needs only about 8 GB
C. It does not fit: BF16 weights alone are about 16 GB, so it needs a bigger slice or a smaller-precision profile
D. It does not fit, because LLM NIMs cannot run on MIG instances of any size

#### Explanation
BF16 stores two bytes per parameter, so 8B parameters are about 16 GB before the KV cache and runtime overhead. A 1g.10gb instance offers about 10 GB. The model needs a larger slice (such as 3g.40gb) or a quantized profile whose weights and cache fit.

NVIDIA implementation reference: [NVIDIA MIG guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/index.html).

- **A:** MIG memory is strictly partitioned. Instances cannot borrow from each other.
- **B:** One byte per parameter is FP8 or INT8, not BF16.
- **D:** NIMs can run on MIG slices. NVIDIA's RAG Blueprint documents a MIG-based deployment on H100.

### Q50
- domain: D7
- subtopic: D7.12
- objective: 7.5
- type: single
- difficulty: hard
- focus: nvidia-implementation
- answer: B

A team must index 1.5 billion 768-dimensional float32 embeddings (about 4.6 TB of raw vectors) and serve search from a few GPUs with 80 GB each. It can accept a small loss of recall, which a reranking step recovers. Which cuVS index type fits BEST?

A. Brute-force exact search over the full-precision vectors held in GPU memory
B. IVF-PQ, which compresses vectors with product quantization so the index needs far less GPU memory
C. A CAGRA graph built over the full-precision vectors, because graph indexes do not need to store the dataset
D. IVF-Flat, which keeps the full uncompressed vectors inside each inverted list of the index

#### Explanation
At this scale, the raw vectors are far larger than the combined GPU memory, so compression is the deciding constraint. IVF-PQ stores compact product-quantized codes and gives up a little recall, which reranking or refinement can recover. That fits the stated tolerance.

NVIDIA implementation reference: [NVIDIA cuVS](https://github.com/rapidsai/cuvs).

- **A:** Exact search needs every full vector in memory and scans all of them, which is impossible here.
- **C:** CAGRA gives fast, high-recall search, but it searches the stored vectors plus a graph, so the full-precision data would still have to fit.
- **D:** IVF-Flat speeds up search by partitioning but stores uncompressed vectors, so its memory need is the same 4.6 TB.

