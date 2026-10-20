# NCP-AAI Mock Lab

An exam simulator and course player for the **NVIDIA-Certified Professional: Agentic AI (NCP-AAI)** material in this repository. It reads `../mocks/*.md`, `../BLUEPRINT.md` and the ten course modules in `../course/` at build time and turns them into a timed, exam-style web app with lessons, labs, flashcards and per-domain question banks.

## What's in it

Top navigation: **Course · Mocks · Domain drill**.

### Course (`#/course`)

- **Course home**: overall progress, a "continue where you left off" bar, the syllabus (10 module cards with exam weight, hours and a progress ring built from lessons read, labs done, cards mastered and best bank score) and a recommended order (highest exam weight first, D1 → D10).
- **Module page** (`#/course/D01`, tabs `lessons`, `labs`, `flashcards`, `bank`):
  - **Overview**: the module README, a "next step" button, a progress breakdown and the module's 12 blueprint subtopics with links to the lessons that teach them.
  - **Lessons** (`#/course/D01/lessons/<slug>`): lesson list, reader (17–18 px type, ~70ch measure), table of contents from the h2s with scroll-spy, *Mark as read*, and previous/next. The markdown renderer handles GFM tables, syntax-highlighted code, ```mermaid diagrams (themed for light/dark; the source is shown if a diagram fails to parse), `<details>` answers and links between course files.
  - **Labs** (`#/course/D01/labs/<dir>`): the lab README, a **Run locally** box with the exact commands, and a file viewer for `starter.py`, `solution.py` (hidden until you click *Reveal solution*), `test_lab.py` and any extra files or subfolders. Every file has a copy button. *Mark lab done*.
  - **Flashcards**: a Leitner trainer (boxes 1–5, saved per card). Filter by subtopic or tag, study due cards (20 per session) or cram the whole filter. Flip with Space or a click, then grade with `1` Again, `2` Hard, `3` Good or `4` Easy. A session summary follows. A card is *mastered* at box 4 or higher.
  - **Question bank**: practice in the regular runner with instant feedback. Filters: All / Intermediate / Hard / Unseen / Previously wrong, plus subtopic, in bank order or shuffled. There is also a **timed bank test** (all 50 questions, 90 minutes, exam-style, auto-submit). Results reuse the results page with a per-subtopic breakdown. The best test score is tracked per module.
- **Home** adds a course progress panel (per-module meters and a continue button).

### Mock exams

- **Home**: exam facts (60–70 questions, 120 min, $200, and a 70% target line, since NVIDIA does not publish the pass score). It also has four mock cards (theme, best exam score, last attempt, start / practice / resume), the blueprint table with domain weights, a **domain-readiness** panel that combines accuracy per domain across all completed attempts (red < 60%, amber 60–75%, green > 75%), and the attempt history.
- **Exam mode** (`#/exam/mock-01`): 120:00 countdown with warnings at 15 and 5 minutes, and an automatic submit at 00:00. One question per screen, a navigator grid (answered / flagged / current), flag for review, and prev/next. Multiple-response questions show a "Select N" hint and allow exactly N choices. You get no feedback until you submit. Submitting opens an in-page dialog that lists unanswered and flagged questions, each one clickable. Progress is autosaved, so a refresh resumes where you left off.
- **Practice mode** (`#/practice/mock-02`): untimed. **Check** shows whether you were right, highlights the key, and shows the explanation with a note under every option.
- **Results** (`#/results/<id>`): score, above or below the 70% line, correct/total, time used, per-domain bars (weakest first, blueprint weight shown), weakest subtopics, and a review list you can filter (All / Incorrect / Flagged / Unanswered / by domain) showing your answer, the key, the explanation and the distractor notes.
- **Domain drill** (`#/drill`): pick one or more domains and get 10, 20 or 30 random questions from all four mocks, in practice mode. Results link back to a drill preset on your weakest domains (`#/drill/D3,D5`).
- Keyboard: `1`–`5` or `A`–`E` select, `←`/`→` move, `F` flags, `Enter` checks (practice).
- Light and dark theme that follows the system setting, with a manual toggle (system → light → dark).

## Run

```bash
npm install
npm run dev          # builds content, then starts Vite
npm run build        # content → audit → type-check → dist/
npm run preview      # serve dist/
npm run test:e2e     # Playwright smoke test against vite preview (after build)
```

`vite.config.ts` uses `base: './'`, so `dist/` works from any path, including `file://`-style static hosting.

## Architecture

- `scripts/build-content.mjs`: parses the BLUEPRINT domain table and subtopic map, plus every `mocks/*.md` (front matter, `### Qn`, `- key: value` metadata, options `A.`–`E.`, `#### Explanation`, `- **X:**` distractor notes) into `public/data/catalog.json`. It also reads `course/D*/`, writes a small course index into `catalog.json` (`course.modules[]`: id, domain, title, weight, hours, objectives, lesson/lab/card ids and counts; `course.syllabus` when `course/README.md` exists), and writes one lazily fetched file per module, `public/data/course/D01.json` … `D10.json`. Each module file holds the README body, lessons (front matter + markdown), labs (front matter, README, and every text file in the lab folder, recursively, with path and language; `__pycache__` is skipped), flashcards (`id`, `subtopic`, `tags[]`, `front`, `back`) and the 50-question bank, parsed by the same parser as the mocks (ids `bank-D01-q1`…).
- `scripts/audit-content.mjs`: re-parses the source and fails the build (see below).
- `scripts/e2e.mjs`: Playwright walkthrough of the mocks (exam, resume, submit, results filters, practice, drill, timer auto-submit, dark theme, 390 px phone) and of the course (course home, lesson reader with table, code, mermaid and details, mark read, lab reveal and mark done, flashcards flip, grade and reload persistence, bank practice, timed bank test to results, every mermaid diagram in every lesson, dark theme, 390 px phone). It fails on any console error. Screenshots go to `output/playwright/` (course shots are prefixed `2x-`).
- `src/App.tsx`: loads the catalog and runs hash routing (`#/home`, `#/exam/:mock`, `#/practice/:mock`, `#/drill`, `#/drill/run`, `#/results/:id`, `#/course`, `#/course/:module[/:tab[/:item]]`, `#/bank/:module`, `#/bank-test/:module`). The course pages are `React.lazy` chunks.
- `src/pages/Home.tsx`, `Runner.tsx` (exam / practice / drill / bank practice / timed bank test), `Results.tsx`, `Drill.tsx`, `CourseHome.tsx`, `ModulePage.tsx` and `pages/course/` (`Overview`, `LessonsTab`, `LabsTab`, `FlashcardsTab`, `BankTab`).
- `src/lib/course.ts`: fetches and caches module files and registers bank questions so the runner, results and readiness panels can resolve them. It also computes progress. `src/lib/srs.ts` holds the Leitner scheduling.
- `src/components/RichMarkdown.tsx`: course markdown via `react-markdown` + `remark-gfm` + `rehype-raw` + `rehype-sanitize` (the default schema plus `details`/`summary` only). Stray `<tag>` text in prose is escaped before parsing. The component also builds heading ids for the table of contents and maps links between course files to app routes. `CodeBlock.tsx` highlights code with `prism-react-renderer`, adding small bash, Colang and INI/TOML grammars; its colours come from CSS variables. `Mermaid.tsx` loads `mermaid` with a dynamic `import()` (a separate chunk), renders with `securityLevel: 'strict'`, re-renders when the theme changes, and falls back to the source on a parse error.
- `src/components/Markdown.tsx`: a small, safe markdown renderer (paragraphs, ordered and unordered lists, `code`, **bold**, *italic*) that builds React elements only, for questions and flashcards. It never uses `dangerouslySetInnerHTML`.
- `src/components/Modal.tsx`: in-page dialog with focus trap and Esc to close (no `window.confirm`).
- `src/components/DomainBars.tsx`: accuracy bars with a 70% target tick.
- `src/lib/storage.ts`: every `localStorage` access is wrapped in try/catch. Keys: sessions `ncp-aai:session:*`, history `ncp-aai:attempts`, theme, and for the course `ncp-aai:course:progress` (lessons read, labs done, last visit), `ncp-aai:course:cards` (Leitner state per card), `ncp-aai:course:bank-best` and `ncp-aai:course:qstats` (last result per bank question, for the Unseen / Previously wrong filters).
- `src/lib/scoring.ts`, `src/lib/session.ts`, `src/lib/router.ts`.
- `src/styles.css`: design tokens (light and dark), NVIDIA green `#76b900` as the accent.

## Content audit

`npm run audit:content` (run as part of `npm run build`) prints a per-mock domain-count table and exits 1 when any of these fail:

- a mock has ≠ 65 questions, or a domain count differs from the blueprint allocation (10, 10, 8, 8, 7, 7, 5, 4, 3, 3)
- duplicate question ids or numbers
- unknown domain or subtopic (must exist in the BLUEPRINT subtopic map and belong to the question's domain)
- answer letters not among the options, or duplicate answer letters
- a single-answer question without exactly 4 options and 1 answer
- a multi-response question whose answer count ≠ its "(Choose N.)", or without 5 options
- missing explanation, or a missing `- **X:**` note for any wrong option
- empty stem or option, bad difficulty, or a parse warning

It then prints a course table (weight, hours, lessons, labs, cards, bank size, intermediate/hard split, multi-response count, subtopics taught, and the fewest cards/questions on any one subtopic). It fails when:

- there are not exactly 10 modules, a module's weight differs from the blueprint, or its README front matter lacks a title or hours
- lesson, lab or flashcard counts differ from the `COURSE_SPEC.md` table
- a lab lacks `README.md`, `starter.py`, `solution.py` or `test_lab.py`
- a bank has ≠ 50 questions or ≠ 20 intermediate + 30 hard, a question's domain is not the module's domain, or its subtopic is not in that domain; the answer, option, Choose-N and distractor-note rules for mocks also apply
- any of the domain's 12 subtopics has fewer than 3 flashcards or 3 bank questions, or appears in no lesson's `subtopics`
- a flashcard lacks a front, back or tags, or a lesson lacks a title, body or subtopics

## Notes

- The exam clock only runs while the page is open. Closing the tab pauses it, and the exam resumes with the time that was left.
- History, in-progress sessions and course progress live in this browser's `localStorage` only.
- Bundle: the main chunk holds the mock app. The course pages, the markdown/highlighting stack (~430 kB, ~130 kB gzip) and mermaid (its core plus per-diagram chunks, including a ~1.4 MB ELK layout chunk) load only when needed.
