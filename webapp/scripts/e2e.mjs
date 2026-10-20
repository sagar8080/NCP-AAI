#!/usr/bin/env node
// End-to-end smoke test against `vite preview` (run `npm run build` first).
// Screenshots go to output/playwright/. Exits 1 on any failed check or console error.
import { spawn } from 'node:child_process'
import { mkdirSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const shots = join(root, 'output', 'playwright')
mkdirSync(shots, { recursive: true })
const PORT = 4179
const BASE = `http://127.0.0.1:${PORT}/`
const catalog = JSON.parse(readFileSync(join(root, 'public/data/catalog.json'), 'utf8'))
const D01 = JSON.parse(readFileSync(join(root, 'public/data/course/D01.json'), 'utf8'))

const failures = []
const check = (cond, msg) => {
  console.log(`${cond ? '  ✓' : '  ✗'} ${msg}`)
  if (!cond) failures.push(msg)
}

const server = spawn(process.execPath, [join(root, 'node_modules/vite/bin/vite.js'), 'preview', '--port', String(PORT), '--strictPort', '--host', '127.0.0.1'], {
  cwd: root,
  stdio: ['ignore', 'pipe', 'pipe'],
})
await new Promise((res, rej) => {
  const t = setTimeout(() => rej(new Error('preview did not start')), 20000)
  server.stdout.on('data', (d) => String(d).includes(String(PORT)) && (clearTimeout(t), res()))
})

const browser = await chromium.launch({ ...(process.env.PLAYWRIGHT_CHANNEL ? { channel: process.env.PLAYWRIGHT_CHANNEL } : {}) })
const consoleErrors = []
async function newPage(opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, ...opts })
  const page = await ctx.newPage()
  page.on('console', (m) => m.type() === 'error' && consoleErrors.push(m.text()))
  page.on('pageerror', (e) => consoleErrors.push(String(e)))
  return { ctx, page }
}
const noHScroll = (page) => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)
const shot = async (page, name, fullPage = false) => {
  await page.waitForTimeout(450) // let entry animations settle
  await page.screenshot({ path: join(shots, name), fullPage })
}

try {
  // ── Desktop, light ──
  const { ctx, page } = await newPage({ colorScheme: 'light' })
  console.log('Home')
  await page.goto(BASE + '#/home')
  await page.getByRole('heading', { name: /Rehearse the NCP-AAI exam/ }).waitFor()
  check((await page.locator('.mock-card').count()) === 4, 'four mock cards')
  check((await page.locator('.blueprint tbody tr').count()) === 10, 'blueprint table has 10 domains')
  await shot(page, '01-home-desktop.png', true)

  console.log('Exam mode (mock-01)')
  await page.locator('.mock-card').first().getByRole('link', { name: 'Start exam' }).click()
  await page.waitForURL(/#\/exam\/mock-01/)
  check(/^(120:00|119:5\d)$/.test((await page.locator('.clock').innerText()).trim()), 'timer starts at 120:00')
  await page.keyboard.press('2') // Q1 -> B
  check(await page.locator('.option').nth(1).evaluate((el) => el.classList.contains('selected')), 'key "2" selects option B')
  check((await page.locator('.explain').count()) === 0, 'no feedback in exam mode')
  await page.keyboard.press('ArrowRight')
  await page.locator('.option').nth(2).click() // Q2 -> C
  await page.keyboard.press('ArrowRight')
  await page.keyboard.press('a') // Q3 -> A
  await page.keyboard.press('f') // flag Q3
  check(await page.locator('.flag-btn.on').isVisible(), 'F flags the question')
  await shot(page, '02-exam-question.png')

  const m1 = catalog.mocks[0].questions
  const multiIdx = m1.findIndex((q) => q.type === 'multi')
  const multi = m1[multiIdx]
  await page.locator('.nav-grid .nav-cell').nth(multiIdx).click()
  await page.locator('.select-hint').waitFor()
  check((await page.locator('.select-hint').innerText()).includes(`Select ${multi.choose === 2 ? 'two' : 'three'}`), 'multi-response shows "Select N" hint')
  for (let i = 0; i < multi.choose + 1; i++) await page.locator('.option').nth(i).click()
  check((await page.locator('.option.selected').count()) === multi.choose, `multi-response caps selection at ${multi.choose}`)
  await shot(page, '03-exam-multi.png')

  console.log('Autosave + resume')
  await page.reload()
  await page.locator('.q-card').waitFor()
  check((await page.locator('#q-heading').innerText()).includes(`Question ${multiIdx + 1}`), 'reload resumes on the same question')
  check((await page.locator('.nav-grid .nav-cell.answered').count()) === 4, 'reload keeps 4 answered')
  check((await page.locator('.nav-grid .nav-cell.flagged').count()) === 1, 'reload keeps the flag')

  console.log('Submit via modal')
  await page.getByRole('button', { name: /^Submit$/ }).click()
  const modal = page.getByRole('dialog')
  await modal.waitFor()
  check((await modal.innerText()).includes('61') && (await modal.innerText()).includes('Unanswered'), 'modal lists 61 unanswered')
  await shot(page, '04-exam-submit-modal.png')
  await modal.getByRole('button', { name: 'Submit exam' }).click()
  await page.waitForURL(/#\/results\//)
  await page.locator('.score-card').waitFor()
  check((await page.locator('[aria-labelledby="dom-h"] .bar-row').count()) === 10, 'results: 10 domain bars')
  check((await page.locator('[aria-labelledby="focus-h"] .bar-row').count()) === 2, 'results: separate general and NVIDIA scores')
  const savedAttempt = await page.evaluate(() => JSON.parse(localStorage.getItem('ncp-aai:attempts'))[0])
  for (const focus of ['foundation', 'nvidia-implementation']) {
    const questions = m1.filter((q) => q.focus === focus)
    const correct = questions.filter((q) => {
      const selected = savedAttempt.answers[q.id] || []
      return selected.length === q.answer.length && q.answer.every((k) => selected.includes(k))
    }).length
    const label = focus === 'foundation' ? 'General' : 'NVIDIA'
    const row = page.locator('[aria-labelledby="focus-h"] .bar-row').filter({ has: page.locator('.bar-id', { hasText: label }) })
    check((await row.innerText()).includes(`${correct}/${questions.length}`), `${label} score matches independently computed answers`)
  }
  check((await page.locator('.review-item').count()) === 65, 'results: 65 review items')
  await page.waitForTimeout(900)
  await shot(page, '05-results-desktop.png', true)
  await page.getByRole('tab', { name: /Flagged/ }).click()
  check((await page.locator('.review-item').count()) === 1, 'Flagged filter shows 1')
  await page.getByRole('tab', { name: /Incorrect/ }).click()
  await page.locator('.review-summary').first().click()
  await page.locator('.review-detail').first().waitFor()
  check((await page.locator('.review-detail .opt-note').count()) >= 2, 'review shows distractor notes')
  await page.locator('.review-controls select').selectOption('D1')
  check((await page.locator('.review-item').count()) <= 10, 'domain filter narrows the list')
  await shot(page, '06-results-review.png')

  console.log('Practice mode (mock-02)')
  await page.goto(BASE + '#/practice/mock-02')
  await page.locator('.q-card').waitFor()
  check((await page.getByRole('button', { name: /Check/ }).isDisabled()), 'Check disabled before answering')
  await page.locator('.option').nth(0).click()
  await page.getByRole('button', { name: /Check/ }).click()
  await page.locator('.explain').waitFor()
  check((await page.locator('.option.correct, .option.missed').count()) >= 1, 'practice highlights the key')
  check((await page.locator('.option .opt-note').count()) >= 3, 'practice shows per-option notes')
  await shot(page, '07-practice-checked.png', true)

  console.log('Domain drill')
  await page.goto(BASE + '#/drill')
  await page.getByRole('button', { name: /D3 Evaluation/ }).click()
  await page.getByRole('button', { name: /D5 Cognition/ }).click()
  await page.getByRole('radio', { name: '10' }).click()
  await shot(page, '08-drill-setup.png', true)
  await page.getByRole('button', { name: 'Start drill' }).click()
  await page.waitForURL(/#\/drill\/run/)
  await page.locator('.q-card').waitFor()
  { const n = await page.locator('.nav-grid .nav-cell').count(); check(n === 10, `drill has 10 questions (${n})`) }
  const domainsShown = await page.locator('.q-meta .chip').first().innerText()
  check(/^D(3|5) /.test(domainsShown), `drill question from chosen domains (${domainsShown})`)
  const drillNeed = await page.locator('.select-hint').count() ? 2 : 1
  for (let i = 0; i < drillNeed; i++) await page.locator('.option').nth(i).click()
  await page.keyboard.press('Enter')
  await page.locator('.explain').waitFor()
  await shot(page, '09-drill-checked.png')
  await page.getByRole('button', { name: /^Finish$/ }).first().click()
  await page.getByRole('dialog').getByRole('button', { name: /Finish & see results/ }).click()
  await page.waitForURL(/#\/results\//)
  await page.locator('.score-card').waitFor()
  check((await page.locator('[aria-labelledby="dom-h"] .bar-row').count()) === 2, 'drill results show only drilled domains')

  console.log('Home readiness after attempts')
  await page.goto(BASE + '#/home')
  await page.locator('.bars').waitFor()
  check((await page.locator('.history-row').count()) === 2, 'history lists 2 attempts')
  await page.waitForTimeout(700)
  await shot(page, '10-home-with-history.png', true)

  console.log('Timer warnings + auto-submit (mock-03, 4s left)')
  const ids = catalog.mocks[2].questions.map((q) => q.id)
  await page.evaluate((ids) => {
    localStorage.setItem(
      'ncp-aai:session:exam:mock-03',
      JSON.stringify({ key: 'exam:mock-03', mode: 'exam', mockId: 'mock-03', title: 'Mock Exam 3', questionIds: ids, answers: {}, flagged: [], checked: [], current: 0, startedAt: Date.now(), elapsedMs: 0, remainingMs: 4000, warned: [] }),
    )
  }, ids)
  await page.goto(BASE + '#/exam/mock-03')
  await page.locator('.toast-danger').waitFor({ timeout: 3000 })
  check(true, '5-minute warning toast shown')
  check(await page.locator('.clock.danger').isVisible(), 'clock turns red under 5 minutes')
  await page.waitForURL(/#\/results\//, { timeout: 8000 })
  check((await page.locator('.auto-note').count()) === 1, 'auto-submitted at 00:00')
  await ctx.close()

  // ── Dark ──
  console.log('Dark theme')
  const dark = await newPage({ colorScheme: 'dark' })
  await dark.page.goto(BASE + '#/home')
  await dark.page.locator('.mock-card').first().waitFor()
  await dark.page.waitForTimeout(400)
  await shot(dark.page, '11-home-dark.png')
  await dark.page.goto(BASE + '#/practice/mock-04')
  await dark.page.locator('.option').nth(1).click()
  await dark.page.getByRole('button', { name: /Check/ }).click()
  await dark.page.locator('.explain').waitFor()
  await shot(dark.page, '12-practice-dark.png')
  const bg = await dark.page.evaluate(() => getComputedStyle(document.body).backgroundColor)
  check(bg === 'rgb(11, 13, 10)', `dark background applied (${bg})`)
  await dark.ctx.close()

  // ── Phone ──
  console.log('Phone width 390px')
  const phone = await newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: 'light' })
  const p = phone.page
  await p.goto(BASE + '#/home')
  await p.locator('.mock-card').first().waitFor()
  check(await noHScroll(p), 'home: no horizontal scroll')
  await shot(p, '13-phone-home.png', true)
  await p.goto(BASE + '#/exam/mock-04')
  await p.locator('.q-card').waitFor()
  await p.locator('.option').nth(0).click()
  check(await noHScroll(p), 'exam: no horizontal scroll')
  await shot(p, '14-phone-exam.png')
  await p.getByRole('button', { name: 'Open question navigator' }).click()
  await p.waitForTimeout(300)
  check(await p.locator('.nav-panel.open').isVisible(), 'navigator drawer opens')
  await shot(p, '15-phone-navigator.png')
  await p.getByRole('button', { name: 'Close navigator' }).click()
  await p.getByRole('button', { name: /^Submit$/ }).click()
  await shot(p, '16-phone-submit-modal.png')
  await p.getByRole('dialog').getByRole('button', { name: 'Submit exam' }).click()
  await p.waitForURL(/#\/results\//)
  await p.locator('.review-summary').nth(0).click()
  check(await noHScroll(p), 'results: no horizontal scroll')
  await p.waitForTimeout(900)
  await shot(p, '17-phone-results.png', true)
  await p.goto(BASE + '#/drill')
  await p.locator('.domain-pick').first().waitFor()
  check(await noHScroll(p), 'drill: no horizontal scroll')
  await p.goto(BASE + '#/practice/mock-01')
  await p.locator('.q-card').waitFor()
  await p.locator('.option').nth(3).click()
  await p.getByRole('button', { name: /Check/ }).click()
  check(await noHScroll(p), 'practice: no horizontal scroll')
  await shot(p, '18-phone-practice.png', true)
  await phone.ctx.close()


  // ═════════════ Course ═════════════
  console.log('Course home')
  const cc = await newPage({ colorScheme: 'light' })
  const c = cc.page
  await c.goto(BASE + '#/course')
  await c.locator('.module-card').first().waitFor()
  check((await c.locator('.module-card').count()) === 10, 'course home lists 10 modules')
  check((await c.locator('.order-list li').count()) === 10, 'recommended order lists 10 modules')
  check((await c.locator('.order-list li').first().innerText()).includes('D1'), 'recommended order starts with D1')
  check(await c.getByRole('link', { name: 'Course', exact: true }).isVisible(), 'top nav has Course link')
  await shot(c, '2x-01-course-home.png', true)

  console.log('Module overview (D1)')
  await c.locator('.module-card').first().click()
  await c.waitForURL(/#\/course\/D01$/)
  await c.locator('.overview-readme .prose h2').first().waitFor()
  check((await c.locator('.module-tabs a').count()) === 5, 'module has 5 tabs')
  check((await c.locator('.subtopic-list li').count()) === 12, 'overview lists 12 subtopics')
  await shot(c, '2x-02-module-overview.png')

  console.log('Lesson reader')
  const l1 = D01.lessons[0]
  await c.goto(BASE + `#/course/D01/lessons/${l1.slug}`)
  await c.locator('.lesson-prose h2').first().waitFor()
  check((await c.locator('#lesson-title').innerText()).trim() === l1.title, 'lesson title from frontmatter')
  check((await c.locator('.lesson-prose .table-wrap table').count()) >= 1, 'lesson renders GFM tables')
  check((await c.locator('.lesson-prose .code-block pre .token').count()) > 5, 'lesson code blocks are syntax-highlighted')
  await c.locator('.lesson-prose .mermaid svg').first().waitFor({ timeout: 15000 })
  check(true, 'mermaid diagram renders as SVG (lazy chunk)')
  const detailsN = await c.locator('.lesson-prose details').count()
  check(detailsN >= 3, `<details> blocks render (${detailsN})`)
  const det = c.locator('.lesson-prose details').first()
  await det.locator('summary').click()
  check(await det.evaluate((d) => d.open), 'details opens on click')
  check((await det.innerText()).length > 40, 'details answer content visible')
  check((await c.locator('.lesson-toc button').count()) >= 5, 'table of contents built from h2s')
  check((await c.locator('.lesson-prose script, .lesson-prose iframe').count()) === 0, 'no raw script/iframe in rendered markdown')
  await shot(c, '2x-03-lesson.png')
  await c.locator('.lesson-toc button', { hasText: 'Trade-offs' }).first().click()
  await c.waitForTimeout(700)
  await shot(c, '2x-04-lesson-table.png')
  await c.locator('.lesson-prose details').first().scrollIntoViewIfNeeded()
  await shot(c, '2x-05-lesson-details.png')
  await c.getByRole('button', { name: 'Mark as read' }).click()
  check(await c.getByRole('button', { name: 'Marked as read' }).isVisible(), 'mark as read toggles')
  check((await c.locator('.lesson-list .ll-status.read').count()) === 1, 'lesson list shows 1 read')
  await c.locator('.pager.next').click()
  await c.waitForURL(new RegExp(`lessons/${D01.lessons[1].slug}`))
  check(true, 'next-lesson pager navigates')

  console.log('Labs')
  await c.goto(BASE + '#/course/D01/labs')
  await c.locator('.lab-card').first().waitFor()
  check((await c.locator('.lab-card').count()) === D01.labs.length, `labs list shows ${D01.labs.length} labs`)
  await c.locator('.lab-card').first().click()
  await c.locator('.run-box').waitFor()
  const lab1 = D01.labs[0]
  const runText = await c.locator('.run-box').innerText()
  check(runText.includes('pip install -r labs_common/requirements.txt') && runText.includes(`LAB_TARGET=starter python -m pytest ${lab1.path}`), 'run-locally box shows exact commands')
  check((await c.locator('.file-code').innerText()).includes('NotImplementedError'), 'starter.py shown by default')
  await c.locator('.ft-file', { hasText: 'solution.py' }).click()
  check(await c.locator('.solution-lock').isVisible(), 'solution hidden behind a lock')
  await c.getByRole('button', { name: 'Reveal solution' }).click()
  await c.locator('.file-code').waitFor()
  check((await c.locator('.file-code').innerText()).includes('def '), 'solution revealed')
  await c.locator('.ft-file', { hasText: 'test_lab.py' }).click()
  check((await c.locator('.file-code').innerText()).includes('load_target'), 'test_lab.py viewable')
  await c.getByRole('button', { name: 'Mark lab done' }).first().click()
  check(await c.getByRole('button', { name: 'Lab done' }).first().isVisible(), 'mark lab done toggles')
  await c.locator('.file-viewer').scrollIntoViewIfNeeded()
  await shot(c, '2x-06-lab.png')
  await c.goto(BASE + '#/course/D09/labs/lab01_guardrails_pipeline')
  await c.locator('.file-tree').waitFor()
  check((await c.locator('.ft-dir').allInnerTexts()).some((t) => t.includes('guardrails_config')), 'lab file tree shows subfolders')
  await c.locator('.ft-file', { hasText: 'config.yml' }).click()
  check((await c.locator('.file-code .token').count()) > 3, 'YAML file highlighted')

  console.log('Flashcards')
  await c.goto(BASE + '#/course/D01/flashcards')
  await c.locator('.fc-overview').waitFor()
  const dueBefore = Number(await c.locator('.fc-stats strong').first().innerText())
  check(dueBefore === D01.flashcards.length, `all ${D01.flashcards.length} cards due at first`)
  await c.getByRole('button', { name: /Study 20 due cards/ }).click()
  await c.locator('.flashcard.is-front').waitFor()
  await c.keyboard.press('Space')
  await c.locator('.fc-back').waitFor()
  check(true, 'Space flips the card')
  await shot(c, '2x-07-flashcard-back.png')
  await c.keyboard.press('3')
  await c.locator('.flashcard.is-front').waitFor()
  check((await c.locator('.fc-session-bar').innerText()).includes('card 2 of 20'), 'grade 3 (Good) advances')
  await c.locator('.flashcard.is-front').click()
  await c.locator('.grade-btn.g4').click()
  await c.keyboard.press('Escape')
  await c.reload()
  await c.locator('.fc-overview').waitFor()
  const dueAfter = Number(await c.locator('.fc-stats strong').first().innerText())
  check(dueAfter === dueBefore - 2, `graded cards persist after reload (due ${dueBefore} → ${dueAfter})`)
  const saved = await c.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('ncp-aai:course:cards') || '{}')).length)
  check(saved === 2, 'two card states in localStorage')
  // a short filtered cram session to the summary
  await c.locator('.fc-filters select').selectOption('D1.2')
  await c.locator('.tag-chip', { hasText: 'All tags' }).click()
  await c.getByRole('button', { name: /Cram all/ }).click()
  for (let i = 0; i < 30 && !(await c.locator('.fc-summary').count()); i++) {
    await c.keyboard.press('Space')
    await c.keyboard.press('4')
    await c.waitForTimeout(60)
  }
  check(await c.locator('.fc-summary').isVisible(), 'session summary after the last card')
  await shot(c, '2x-08-flashcards-summary.png')
  await c.getByRole('button', { name: 'Back to deck' }).click()
  await c.locator('.fc-overview').waitFor()
  await shot(c, '2x-09-flashcards-deck.png', true)

  console.log('Question bank practice')
  await c.goto(BASE + '#/course/D01/bank')
  await c.locator('.bank-practice').waitFor()
  await c.getByRole('combobox', { name: 'Question focus' }).selectOption('foundation')
  check((await c.locator('.bank-go p').innerText()).startsWith('34 questions'), 'general focus filter has 34 D1 questions')
  await c.getByRole('combobox', { name: 'Question focus' }).selectOption('nvidia-implementation')
  check((await c.locator('.bank-go p').innerText()).startsWith('16 questions'), 'NVIDIA focus filter has 16 D1 questions')
  await c.getByRole('combobox', { name: 'Question focus' }).selectOption('')
  await c.getByRole('radio', { name: /^Intermediate/ }).click()
  check((await c.locator('.bank-go p').innerText()).startsWith('20 questions'), 'intermediate filter = 20 questions')
  await c.getByRole('radio', { name: /^Hard/ }).click()
  check((await c.locator('.bank-go p').innerText()).startsWith('30 questions'), 'hard filter = 30 questions')
  await c.getByRole('radio', { name: /^Intermediate/ }).click()
  await shot(c, '2x-10-bank.png')
  await c.getByRole('button', { name: 'Start practice' }).click()
  await c.waitForURL(/#\/bank\/D01/)
  await c.locator('.q-card').waitFor()
  const bankNeed = (await c.locator('.select-hint').count()) ? D01.bank.questions[0].choose : 1
  for (let i = 0; i < bankNeed; i++) await c.locator('.option').nth(i).click()
  await c.getByRole('button', { name: /Check/ }).click()
  await c.locator('.explain').waitFor()
  check((await c.locator('.option .opt-note').count()) >= 2, 'bank practice shows explanation and distractor notes')
  check((await c.locator('.q-meta').innerText()).includes('intermediate'), 'bank question shows difficulty')
  await shot(c, '2x-11-bank-practice.png', true)
  await c.getByRole('button', { name: /^Finish$/ }).first().click()
  await c.getByRole('dialog').getByRole('button', { name: /Finish & see results/ }).click()
  await c.waitForURL(/#\/results\//)
  await c.locator('.score-card').waitFor()
  check((await c.locator('#dom-h').innerText()) === 'By subtopic', 'bank results show per-subtopic breakdown')
  await c.goto(BASE + '#/course/D01/bank')
  await c.getByRole('radio', { name: /^Unseen/ }).click()
  check((await c.locator('.bank-go p').innerText()).startsWith('49 questions'), 'unseen filter excludes the answered question')

  console.log('Timed bank test')
  await c.getByRole('button', { name: /Start 90-minute test/ }).click()
  await c.waitForURL(/#\/bank-test\/D01/)
  await c.locator('.q-card').waitFor()
  check(/^(90:00|89:5\d)$/.test((await c.locator('.clock').innerText()).trim()), 'bank test clock starts at 90:00')
  check((await c.locator('.explain').count()) === 0 && !(await c.getByRole('button', { name: /^Check$/ }).count()), 'no feedback in timed bank test')
  check((await c.locator('.nav-grid .nav-cell').count()) === 50, 'bank test has 50 questions')
  await c.locator('.option').nth(0).click()
  await c.reload()
  await c.locator('.q-card').waitFor()
  check((await c.locator('.nav-grid .nav-cell.answered').count()) === 1, 'bank test resumes after reload with the answer kept')
  await c.getByRole('button', { name: /^Submit$/ }).click()
  await c.getByRole('dialog').getByRole('button', { name: 'Submit exam' }).click()
  await c.waitForURL(/#\/results\//)
  await c.locator('.score-card').waitFor()
  check((await c.locator('.review-item').count()) === 50, 'bank test results list 50 questions')
  check((await c.locator('[aria-labelledby="dom-h"] .bar-row').count()) === 12, 'bank test results: 12 subtopic bars')
  await c.waitForTimeout(900)
  await shot(c, '2x-12-bank-results.png', true)
  await c.reload()
  await c.locator('.score-card').waitFor()
  check(true, 'bank results survive a reload (module loaded lazily)')
  await c.goto(BASE + '#/course')
  await c.locator('.module-card').first().waitFor()
  check(!(await c.locator('.module-card').first().locator('.mr-value').nth(3).innerText()).includes('—'), 'course home shows best bank score for D1')
  check((await c.locator('.continue-bar').count()) === 1, 'continue-where-you-left-off shown')
  await c.goto(BASE + '#/home')
  await c.locator('.course-panel').waitFor()
  check((await c.locator('.course-mini li').count()) === 10, 'home shows course progress panel')
  await shot(c, '2x-13-home-course-panel.png')

  console.log('All lessons: mermaid + markdown')
  const mermaidFail = []
  const stuck = []
  let diagrams = 0
  for (const mid of catalog.course.modules.map((m) => m.id)) {
    const mod = JSON.parse(readFileSync(join(root, `public/data/course/${mid}.json`), 'utf8'))
    for (const les of mod.lessons) {
      const n = (les.body.match(/^```mermaid/gm) || []).length
      if (!n) continue
      await c.goto(BASE + `#/course/${mid}/lessons/${les.slug}`)
      await c.locator('.lesson-prose h2').first().waitFor()
      await c
        .waitForFunction((n) => document.querySelectorAll('.lesson-prose .mermaid svg, .lesson-prose .mermaid-fallback').length >= n, n, { timeout: 15000 })
        .catch(() => undefined)
      const ok = await c.locator('.lesson-prose .mermaid svg').count()
      const fb = await c.locator('.lesson-prose .mermaid-fallback').count()
      diagrams += ok
      if (ok + fb < n) stuck.push(`${mid}/${les.slug}`)
      if (fb) mermaidFail.push(`${mid}/${les.slug} (${fb} of ${n})`)
    }
  }
  check(stuck.length === 0, `every mermaid block renders or falls back to its source${stuck.length ? ': stuck in ' + stuck.join(', ') : ''}`)
  console.log(`    ${diagrams} diagrams rendered as SVG`)
  // Content problems (owned by the course authors) are reported, not failed: the reader shows the source instead.
  if (mermaidFail.length) console.log(`  ! mermaid syntax errors in course content (source shown instead): ${mermaidFail.join(', ')}`)
  check(!(await c.evaluate(() => document.body.innerText.includes('Syntax error in text'))), 'no mermaid error bombs in the page')
  await cc.ctx.close()

  console.log('Course dark theme')
  const cd = await newPage({ colorScheme: 'dark' })
  await cd.page.goto(BASE + '#/course')
  await cd.page.locator('.module-card').first().waitFor()
  await shot(cd.page, '2x-14-course-dark.png')
  await cd.page.goto(BASE + `#/course/D01/lessons/${l1.slug}`)
  await cd.page.locator('.lesson-prose .mermaid svg').first().waitFor({ timeout: 15000 })
  await cd.page.locator('.lesson-prose .mermaid').first().scrollIntoViewIfNeeded()
  await shot(cd.page, '2x-15-lesson-dark.png')
  await cd.page.goto(BASE + '#/course/D01/labs/' + lab1.dir)
  await cd.page.locator('.file-code').waitFor()
  await cd.page.locator('.file-viewer').scrollIntoViewIfNeeded()
  await shot(cd.page, '2x-16-lab-dark.png')
  await cd.page.goto(BASE + '#/course/D01/flashcards')
  await cd.page.getByRole('button', { name: /Study 20 due cards/ }).click()
  await cd.page.keyboard.press('Space')
  await cd.page.locator('.fc-back').waitFor()
  await shot(cd.page, '2x-17-flashcard-dark.png')
  await cd.ctx.close()

  console.log('Course at phone width 390px')
  const cp = await newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, colorScheme: 'light' })
  const q = cp.page
  const phoneChecks = [
    ['#/course', '.module-card', '2x-18-phone-course.png', true],
    ['#/course/D01', '.overview-readme h2', '2x-19-phone-overview.png', false],
    [`#/course/D01/lessons/${l1.slug}`, '.lesson-prose .mermaid svg', '2x-20-phone-lesson.png', false],
    [`#/course/D01/labs/${lab1.dir}`, '.run-box', '2x-21-phone-lab.png', false],
    ['#/course/D01/flashcards', '.fc-overview', '2x-22-phone-flashcards.png', false],
    ['#/course/D01/bank', '.bank-practice', '2x-23-phone-bank.png', false],
  ]
  for (const [hash, sel, name, full] of phoneChecks) {
    await q.goto(BASE + hash)
    await q.locator(sel).first().waitFor({ timeout: 15000 })
    check(await noHScroll(q), `phone ${hash}: no horizontal scroll`)
    await shot(q, name, full)
  }
  await q.goto(BASE + `#/course/D01/lessons/${l1.slug}`)
  await q.locator('.lesson-prose .table-wrap').first().scrollIntoViewIfNeeded()
  check(await noHScroll(q), 'phone lesson with table: no page-level horizontal scroll')
  await shot(q, '2x-24-phone-lesson-table.png')
  await q.goto(BASE + '#/course/D01/flashcards')
  await q.getByRole('button', { name: /Study 20 due cards/ }).click()
  await q.locator('.flashcard').tap()
  await q.locator('.fc-back').waitFor()
  check(await noHScroll(q), 'phone flashcard: no horizontal scroll')
  await shot(q, '2x-25-phone-flashcard.png')
  await q.goto(BASE + '#/course/D01/bank')
  await q.getByRole('button', { name: 'Start practice' }).click()
  await q.locator('.q-card').waitFor()
  check(await noHScroll(q), 'phone bank practice: no horizontal scroll')
  await cp.ctx.close()

  console.log('Balanced focus and historical content')
  const balance = await newPage({ viewport: { width: 390, height: 844 } })
  const b = balance.page
  await b.goto(BASE + '#/course/D07/bank')
  await b.getByRole('combobox', { name: 'Question focus' }).selectOption('foundation')
  check(await b.getByRole('button', { name: 'Start practice' }).isDisabled(), 'empty focus category disables practice')
  check(await noHScroll(b), 'phone focus filters: no horizontal overflow')
  await b.goto(BASE + '#/course/D01/bank')
  await b.getByRole('combobox', { name: 'Question focus' }).selectOption('foundation')
  await b.getByRole('button', { name: 'Start practice' }).click()
  await b.locator('.q-card').waitFor()
  const filteredIds = await b.evaluate(() => JSON.parse(localStorage.getItem('ncp-aai:session:bank:D01')).questionIds)
  check(filteredIds.length === 34 && filteredIds.every((id) => D01.bank.questions.find((q) => q.id === id)?.focus === 'foundation'), 'filtered session contains only general questions')
  const legacy = { ...savedAttempt, id: 'legacy-revision-test' }
  delete legacy.contentRevision
  await b.evaluate((a) => localStorage.setItem('ncp-aai:attempts', JSON.stringify([a])), legacy)
  await b.goto(BASE + '#/results/legacy-revision-test')
  await b.getByRole('heading', { name: 'Historical attempt' }).waitFor()
  check((await b.locator('[aria-labelledby="focus-h"]').count()) === 0, 'old attempt does not claim current focus accuracy')
  check((await b.locator('.review-item').count()) === 0, 'old attempt does not reconstruct answers against rewritten questions')
  check(await b.evaluate(() => JSON.parse(localStorage.getItem('ncp-aai:attempts')).length === 1), 'historical attempt remains stored')
  await shot(b, 'balanced-historical-mobile.png', true)
  await balance.ctx.close()

  check(consoleErrors.length === 0, `no console errors${consoleErrors.length ? ': ' + consoleErrors.join(' | ') : ''}`)
} catch (e) {
  failures.push(String(e))
  console.error(e)
} finally {
  await browser.close()
  server.kill()
}

if (failures.length) {
  console.error(`\n✗ ${failures.length} check(s) failed`)
  process.exit(1)
}
console.log(`\n✓ all e2e checks passed — screenshots in output/playwright/`)
