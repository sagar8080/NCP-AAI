---
id: D01-LAB03
title: "Router vs supervisor vs swarm over scripted specialists"
subtopics: [D1.4, D1.5, D1.6, D1.11]
minutes: 55
live: optional
---
# Lab 3 · Router vs supervisor vs swarm over scripted specialists

## Goal
Put three specialists (billing, shipping, tech) behind one entry point in three ways, then compare LLM calls, what each agent can see, and how each fails:
1. A **single-pass intent router** that picks one branch.
2. A **supervisor** (hub and spoke) that delegates focused sub-tasks and gets the results back.
3. A **swarm** of peers that hand the conversation to each other over one shared history.

## Exam mapping
- **D1.4**: a router is one classification plus one dispatch. It is the cheapest option and easy to evaluate, but it cannot serve a request that needs two specialists, and it needs a fallback when it is unsure. NeMo Agent Toolkit's `router_agent` takes a `branches:` list and "selects only one branch per request".
- **D1.5**: the supervisor calls the LLM once per hop, and every result comes back to one place. You get central control, a clean audit trail, and **context isolation**: workers see only their sub-task. NeMo Agent Toolkit builds hierarchies by listing agents (for example a `tool_calling_agent` configured as a function) in another agent's `tool_names`.
- **D1.6**: in a swarm there is no coordinator. The active agent answers or hands off, and all agents share the history, so no context is lost at a handoff but none is isolated either. It uses fewer calls, but agents can bounce a conversation back and forth forever, so it needs a guard.
- **D1.11**: count the calls. For the demo request the supervisor makes 3 calls, the swarm 3, and the router 0 routing calls plus one branch. Also check where one worker's mistake propagates.

## Setup
```bash
cd course && pip install -r labs_common/requirements.txt
```

## Steps
1. **TODO 1 `route_intent`**: score each specialist by whole-word keyword hits. The best score wins, and a tie goes to the specialist listed first. Below `min_hits`, return the `fallback` (a generalist) instead of guessing.
2. **TODO 2 `make_route_tool`**: the supervisor's only tool. `worker` is an **enum** of specialist names plus `FINISH`. `worker` and `task` are required, `additionalProperties: false`, and the description lists what each worker does. The enum is what stops the supervisor inventing a worker called `legal`.
3. **TODO 3 `run_supervisor`**: loop up to `max_turns` LLM calls.
   - `FINISH`, or a reply with no tool call, ends the run with the answer.
   - An unknown worker gets an `ERROR:` tool message and the loop continues.
   - Otherwise run the worker on `args["task"]` **only**, and return its output as the tool message.
4. **TODO 4 `run_swarm`**: each turn calls the *active* agent with its own system prompt, the shared history, and only its own `transfer_to_<peer>` tools.
   - A reply with no tool call is the answer.
   - A legal transfer counts one handoff, is checked against `max_handoffs`, appends `transferred to <peer>`, and switches the active agent.
   - A transfer to a non-peer gets an `ERROR:` tool message, and the same agent continues.

## Run & grade
```bash
cd course
LAB_TARGET=starter python -m pytest D01-agent-architecture/labs/lab03_supervisor_vs_swarm
python -m pytest D01-agent-architecture/labs/lab03_supervisor_vs_swarm
cd D01-agent-architecture/labs/lab03_supervisor_vs_swarm && PYTHONPATH=../../.. python solution.py
```

## Live mode
With `NVIDIA_API_KEY` or a local `NIM_BASE_URL` set, the demo's **supervisor** uses a real model. The specialists stay scripted, so you are testing only the coordinator. Things to observe:
- Does the model split the two-part request into two delegations, or send the whole message to one worker?
- Does it ever call `FINISH` without an `answer`? The code falls back to `task`. A production system would validate this. See D2.11.
- Remove the `enum` from the tool and ask about a legal issue. Does the model invent a worker?

## Checkpoints
1. The demo request has two intents. What does the router return, and what happens to the second intent?
2. In the supervisor run, what did `billing` see? Why is that good for token cost and privacy, and bad when the worker needs the user's earlier messages?
3. Two swarm agents keep handing the conversation to each other. Which guard stops it, and why does a supervisor topology make this failure less likely?
4. Your specialists are owned by three teams, deployed separately, and written in different frameworks. Which protocol would you put between the supervisor and the workers, MCP or A2A? (Lesson 4.)

## Stretch goals
- Add a **parallel** supervisor turn: accept several `route` calls in one reply, run them concurrently, and return all results (fan-out/fan-in).
- Give the router a confidence score and send low-confidence requests to the supervisor. This is a common production hybrid.
- Make swarm handoffs carry a **summary** instead of the full history, and measure the token savings against the risk of losing detail.
