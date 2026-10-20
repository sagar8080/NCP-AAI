# NCP-AAI — NVIDIA-Certified Professional: Agentic AI (course + mock exam lab)

**Exam date:** Oct 17, 2026, 12:00 PM ET. **Target:** ≥ 80% on every mock before exam day (70% is the pass line these mocks use; NVIDIA does not publish the real cut score).

**Current reading route:** [14-day technical curriculum](PLAN.md), four focused hours per day. The [course syllabus](course/README.md) explains domain coverage, prerequisites and the official-objective mapping. Full technical explanations, formulas, code/configuration and NVIDIA terminology are in the primary lessons. Labs and mock exams remain separate practice options.

Two layers, both built on the official blueprint:

- **Course** (`course/`) — 10 domain modules: 41 technical lessons with diagrams, implementation walkthroughs and applied exam analysis, 31 runnable labs with offline tests, 510 flashcards, and 500 bank questions (50 per domain, intermediate → hard, none repeated from the mocks). See [course/README.md](course/README.md).
- **Mocks** (`mocks/`) — four hard, full-length exams (65 questions each, 260 total) built to the official
NCP-AAI blueprint: ten domains with a documented normalized allocation, a 120-minute clock, single-answer and
multiple-response ("Choose two / three") questions, NOT/EXCEPT stems, scenario-first style.
Every question has an explanation of why the key wins **and** a note for every distractor.

## Unified web app

Run the whole exam lab from one React + TypeScript application:

**Prerequisites:** Node.js 22.12 or newer and npm. Keep the repository layout intact: the app builds its content from the sibling `course/`, `mocks/` and `genl/` directories.

```bash
cd webapp
npm ci
npm run dev
```

Open the local URL printed by Vite. To verify a checkout and build the static app, run these commands from `webapp/`:

```bash
npm run build        # regenerate content, audit it, type-check, and build dist/
npm run preview      # serve the production build locally
```

The optional browser smoke suite requires Playwright Chromium:

```bash
npx playwright install chromium
npm run test:e2e     # run after npm run build; starts its own preview server
```

See [webapp/README.md](webapp/README.md) for architecture and browser storage details, and [course/README.md](course/README.md) for the Python lab setup.

The app imports every mock from `mocks/*.md` and every module from `course/` automatically (the catalog is rebuilt
before every dev/build run). Modes:

- **Course** — syllabus with progress rings; per module: lesson reader (tables, highlighted code, diagrams), lab viewer with starter/solution/tests and run commands, spaced-repetition flashcards, question bank (practice + 90-min timed test).
- **Exam mode** — 120:00 countdown, question navigator, flag for review, no feedback until submit, autosave/resume, auto-submit at 0.
- **Practice mode** — untimed, check each answer, read the explanation and per-option notes.
- **Domain drill** — pick domains, get 10/20/30 random questions pooled from all four mocks.
- **Results** — score vs 70% line, per-domain and per-subtopic breakdown (weakest first), full review with filters.
- **Home readiness panel** — domain accuracy aggregated across every attempt.

## Project structure

```
README.md        ← you are here
BLUEPRINT.md     ← official exam facts, domain weights, 120-subtopic map, authoring rules, question format
PLAN.md          ← active 14-day course-and-reading sprint (Oct 1–14)
TRACKER.md       ← score log per mock and per domain
course/          ← 10 modules: lessons/, labs/, flashcards.md, questions.md (see course/README.md)
mocks/
  mock-01.md     ← Financial services / banking / IT helpdesk / insurance     (subtopics .1 .5 .9)
  mock-02.md     ← Healthcare / contact centers / voice agents / pharma        (subtopics .2 .6 .10)
  mock-03.md     ← E-commerce / supply chain / coding & analytics agents      (subtopics .3 .7 .11)
  mock-04.md     ← "Final boss": telecom, air-gapped public sector, legal     (subtopics .4 .8 .12, 43% very-hard)
webapp/          ← exam simulator (see webapp/README.md)
```

The four mocks split the 120 blueprint subtopics between them (each mock owns a
different third of every domain), so taking all four covers the whole blueprint
with minimal repetition.

## Blueprint coverage (per mock)

| Domain | Weight | Q |
|---|---|---|
| D1 Agent Architecture and Design | 15% | 10 |
| D2 Agent Development | 15% | 10 |
| D3 Evaluation and Tuning | 13% | 9 |
| D4 Deployment and Scaling | 13% | 8 |
| D5 Cognition, Planning, and Memory | 10% | 7 |
| D6 Knowledge Integration and Data Handling | 10% | 7 |
| D7 NVIDIA Platform Implementation | 7% | 5 |
| D8 Run, Monitor, and Maintain | 5% | 3 |
| D9 Safety, Ethics, and Compliance | 5% | 3 |
| D10 Human-AI Interaction and Oversight | 5% | 3 |

## How the questions were made and checked

The collection contains **500 course-bank questions and 260 mock/practice questions**, balanced by knowledge focus. The separate flashcard collection still contains 510 cards.

| Collection | General agent engineering | NVIDIA implementation |
|---|---:|---:|
| Course bank | 250 | 250 |
| Four mocks | 130 | 130 |
| Total | 380 | 380 |

- General items retain technical architecture, retrieval, evaluation, planning, reliability, security, and oversight decisions. Incidental NVIDIA framing has been removed.
- NVIDIA items test component capabilities, interfaces, configuration, and integration boundaries. Their explanations include implementation references. Product/backend/version restrictions still matter; a serving example is not a guarantee for every release.
- Each 65-item mock contains 32/33 of the two categories, alternating across the four mocks. Domain proportions vary; platform implementation is entirely NVIDIA-focused, while architecture, memory, and oversight lean general.
- Every item has a separately numbered official objective and a local teaching subtopic. [question-coverage.json](question-coverage.json) records the classification discriminator. The audit enforces counts, category totals, objective coverage, answer validity, multi-response format, and minimum local subtopic coverage.
- The public domain weights currently sum to 98%, while the linked study-guide PDF sums to 92% with different D4/D8 weights. [BLUEPRINT.md](BLUEPRINT.md) documents the webpage-based normalization and rounding used for our mocks.
- Bank practice can be filtered by general/NVIDIA focus. Fresh results show accuracy by focus as well as domain/subtopic. The 50:50 split is a study design, **not a measured real-exam ratio**.

These are original practice questions aligned to public objectives, not verified copies of exam questions. Structural and browser checks do not establish psychometric equivalence to the private exam. Historical independent reviews apply to their original wording, not all subsequent revisions.

Question IDs, answer positions, response counts, and bank difficulty counts remain stable. All 41 embedded lesson question analyses match their canonical banks. Saved history is retained; older attempts are labeled historical and do not show reconstructed category scores or answer reviews against rewritten content. Start a fresh run to assess this revision.

## How to use the full practice suite (optional alongside the reading sprint)

1. **Mock 1 in exam mode first, cold.** It sets your baseline per domain. Use PLAN.md for the current conceptual reading route.
2. **Review every question, not just the misses.** For each: what constraint in the stem decided it? Why is each distractor wrong *here*?
3. **Drill the two weakest domains** (the Results page links straight to a drill) and read the matching NVIDIA docs.
4. **Space the mocks.** Don't retake a mock within 5 days — you'll be scoring memory, not skill.
5. **Pace:** 1.8 min per question. Flag anything over 2.5 min and move on; the exam rewards finishing.

## Exam-day tactics

- Read the **last sentence first** (BEST / MOST / LEAST / NOT / Choose two), then the constraints.
- Underline the discriminator: latency SLO, irreversibility, cost cap, data residency, air-gap, observation-dependence.
- Two options both "work"? Pick the one that satisfies the stated constraint with the least new machinery.
- For multi-response, judge each option independently as true/false against the scenario.

## NCA-GENL revision

The same app now includes an **NCA-GENL** navigation entry (`#/genl`): five original domain readings ordered by the current official 30/24/22/14/10 weights, a five-day revision route, and a memory cheatsheet. Source files are in `genl/`; primary references and the supplementary alelapi repository are linked inside. Read markers use separate local storage. Print any reading or the cheatsheet from its reader toolbar. This reading-only track does not add mock questions.
