#!/usr/bin/env node
// Audits the parsed content (re-parsed from source markdown, same parser as build-content)
// and exits 1 if any mock or course module is incomplete or inconsistent with the blueprint / COURSE_SPEC.
import { buildCatalog, buildCourse } from './build-content.mjs'
import { readFileSync } from 'node:fs'

const { catalog, warnings } = buildCatalog()
const { domains, subtopics, mocks } = catalog
const errors = []
const err = (where, msg) => errors.push(`${where}: ${msg}`)
const coverage = JSON.parse(readFileSync(new URL('../../question-coverage.json', import.meta.url), 'utf8'))
const coverageById = new Map(coverage.questions.map((q) => [q.id, q]))
const objectiveLimits = [8, 6, 5, 5, 5, 5, 5, 5, 5, 4]
const validObjectives = new Set(objectiveLimits.flatMap((n, i) => Array.from({ length: n }, (_, j) => `${i + 1}.${j + 1}`)))
const objectivesSeen = new Set()
const focusCounts = { bank: { foundation: 0, 'nvidia-implementation': 0 }, mock: { foundation: 0, 'nvidia-implementation': 0 } }
const checkedIds = new Set()
const stemsSeen = new Set()
if (coverageById.size !== coverage.questions.length) err('coverage', 'duplicate question IDs')
const EXPECTED_TOTAL = domains.reduce((n, d) => n + d.perMock, 0)

if (domains.length !== 10) err('BLUEPRINT', `expected 10 domains, parsed ${domains.length}`)
if (EXPECTED_TOTAL !== 65) err('BLUEPRINT', `per-mock allocation sums to ${EXPECTED_TOTAL}, expected 65`)
if (!mocks.length) err('mocks', 'no mock files found')
for (const w of warnings) err('parse', w)

/** Structural rules shared by mock questions and course bank questions. Returns the question type. */
function checkQuestion(q, where) {
  checkedIds.add(q.id)
  const record = coverageById.get(q.id)
  if (!record || record.focus !== q.focus || record.domain !== q.domain || record.subtopic !== q.subtopic || record.objective !== q.objective || !record.basis?.trim())
    err(where, 'coverage record is missing or inconsistent with the question')
  if (!q.stem.trim()) err(where, 'empty stem')
  const stemKey = q.stem.toLowerCase().replace(/\s+/g, ' ').trim()
  if (stemsSeen.has(stemKey)) err(where, 'duplicate question stem')
  stemsSeen.add(stemKey)
  if (!['nvidia-implementation', 'foundation'].includes(q.focus)) err(where, 'missing or invalid question focus')
  else focusCounts[q.id.startsWith('bank-') ? 'bank' : 'mock'][q.focus]++
  if (!validObjectives.has(q.objective) || !q.objective.startsWith(q.domain.slice(1) + '.'))
    err(where, 'missing or invalid official objective mapping')
  else objectivesSeen.add(q.objective)
  if (q.focus === 'nvidia-implementation' && !q.explanation.includes('NVIDIA implementation reference:'))
    err(where, 'NVIDIA implementation question is missing its implementation reference')

  const keys = q.options.map((o) => o.key)
  const expectedKeys = 'ABCDEFGH'.slice(0, keys.length).split('')
  if (keys.join('') !== expectedKeys.join('')) err(where, `option keys out of order: ${keys.join(',')}`)
  for (const o of q.options) if (!o.text.trim()) err(where, `option ${o.key} empty`)
  if (new Set(q.options.map((o) => o.text.toLowerCase().trim())).size !== q.options.length)
    err(where, 'duplicate answer choices')
  if (!q.answer.length) err(where, 'missing answer')
  if (new Set(q.answer).size !== q.answer.length) err(where, 'duplicate answer letters')
  for (const a of q.answer) if (!keys.includes(a)) err(where, `answer ${a} not among options ${keys.join('')}`)

  if (q.type === 'single') {
    if (q.options.length !== 4) err(where, `single-answer must have exactly 4 options (has ${q.options.length})`)
    if (q.answer.length !== 1) err(where, `single-answer has ${q.answer.length} answers`)
    if (/\(Choose\s+\w+\.?\)/i.test(q.stem)) err(where, 'single-answer stem contains "(Choose N.)"')
  } else if (q.type === 'multi') {
    if (!q.choose) err(where, 'multi-response stem lacks "(Choose two.)" / "(Choose three.)"')
    else if (q.answer.length !== q.choose) err(where, `answer count ${q.answer.length} ≠ Choose ${q.choose}`)
    if (q.options.length !== 5) err(where, `multi-response should have 5 options (has ${q.options.length})`)
  } else err(where, `unknown type "${q.type}"`)

  if (!q.explanation.trim()) err(where, 'missing explanation')
  for (const k of keys) {
    if (!q.answer.includes(k) && !(q.distractors[k] || '').trim()) err(where, `missing distractor note for ${k}`)
  }
  return q.type
}

const seen = new Set()
const rows = []
for (const mock of mocks) {
  const byDomain = Object.fromEntries(domains.map((d) => [d.id, 0]))
  let multi = 0
  const numbers = new Set()
  for (const q of mock.questions) {
    const where = q.id
    if (seen.has(q.id)) err(where, 'duplicate question id')
    seen.add(q.id)
    if (numbers.has(q.number)) err(where, `duplicate number Q${q.number}`)
    numbers.add(q.number)

    if (!(q.domain in byDomain)) err(where, `unknown domain "${q.domain}"`)
    else byDomain[q.domain]++
    if (!subtopics[q.subtopic]) err(where, `unknown subtopic "${q.subtopic}"`)
    else if (!q.subtopic.startsWith(q.domain + '.')) err(where, `subtopic ${q.subtopic} not in domain ${q.domain}`)
    if (!['hard', 'very-hard'].includes(q.difficulty)) err(where, `difficulty "${q.difficulty}" not hard|very-hard`)
    if (checkQuestion(q, where) === 'multi') multi++
  }
  if (mock.questions.length !== EXPECTED_TOTAL)
    err(mock.id, `has ${mock.questions.length} questions, expected ${EXPECTED_TOTAL}`)
  const nvidia = mock.questions.filter((q) => q.focus === 'nvidia-implementation').length
  const expectedNvidia = ['mock-02', 'mock-03'].includes(mock.id) ? 33 : 32
  if (nvidia !== expectedNvidia) err(mock.id, `expected ${expectedNvidia} NVIDIA implementation questions, found ${nvidia}`)
  const negatives = mock.questions.filter((q) => /\b(NOT|EXCEPT|LEAST)\b/.test(q.stem)).length
  if (negatives < 3 || negatives > 5) err(mock.id, `expected 3–5 negative-form questions, found ${negatives}`)
  const singles = mock.questions.filter((q) => q.type === 'single')
  for (const key of 'ABCD') {
    const share = singles.filter((q) => q.answer[0] === key).length / singles.length
    if (share < 0.2 || share > 0.3) err(mock.id, `single-answer key ${key} outside 20–30% balance`)
  }
  for (const d of domains) {
    if (byDomain[d.id] !== d.perMock) err(mock.id, `${d.id} has ${byDomain[d.id]} questions, expected ${d.perMock}`)
  }
  rows.push({ mock, byDomain, multi })
}


// ───────────── Course ─────────────
// Expected per-module counts (COURSE_SPEC.md module table).
const SPEC = {
  D01: { lessons: 5, labs: 4, cards: 60 },
  D02: { lessons: 5, labs: 4, cards: 60 },
  D03: { lessons: 5, labs: 4, cards: 60 },
  D04: { lessons: 5, labs: 3, cards: 60 },
  D05: { lessons: 4, labs: 3, cards: 50 },
  D06: { lessons: 4, labs: 4, cards: 50 },
  D07: { lessons: 4, labs: 3, cards: 50 },
  D08: { lessons: 3, labs: 2, cards: 40 },
  D09: { lessons: 3, labs: 2, cards: 40 },
  D10: { lessons: 3, labs: 2, cards: 40 },
}
const BANK_TOTAL = 50
const BANK_INTERMEDIATE = 20
const BANK_HARD = 30
const MIN_PER_SUBTOPIC = 3
const LAB_FILES = ['starter.py', 'solution.py', 'test_lab.py']

const course = buildCourse()
for (const w of course.warnings) err('course', w)
const courseRows = []
if (!course.index) err('course', 'course/ folder not found')
else {
  if (course.modules.length !== 10) err('course', `expected 10 modules, found ${course.modules.length}`)
  const bankSeen = new Set()
  for (const m of course.modules) {
    const where = m.id
    const spec = SPEC[m.id]
    const domain = domains.find((d) => d.id === m.domain)
    if (!spec) err(where, `unexpected module id (folder ${m.folder})`)
    if (!domain) err(where, `unknown domain "${m.domain}"`)
    if (!m.title) err(where, 'README frontmatter has no title')
    if (m.weight == null || (domain && m.weight !== domain.weight)) err(where, `weight ${m.weight} ≠ blueprint ${domain?.weight}`)
    if (m.hours == null) err(where, 'README frontmatter has no hours')
    if (!m.readme.trim()) err(where, 'empty README body')
    if (spec) {
      if (m.lessons.length !== spec.lessons) err(where, `${m.lessons.length} lessons, spec says ${spec.lessons}`)
      if (m.labs.length !== spec.labs) err(where, `${m.labs.length} labs, spec says ${spec.labs}`)
      if (m.flashcards.length !== spec.cards) err(where, `${m.flashcards.length} flashcards, spec says ${spec.cards}`)
    }
    const domSubs = Object.keys(subtopics).filter((k) => k.startsWith(m.domain + '.'))
    const inDomain = (st) => domSubs.includes(st)

    // lessons
    const taught = new Set()
    for (const l of m.lessons) {
      const lw = `${m.id}/${l.file}`
      if (!l.title) err(lw, 'missing title')
      if (!l.body.trim()) err(lw, 'empty body')
      if (!l.subtopics.length) err(lw, 'frontmatter has no subtopics')
      for (const st of l.subtopics) {
        if (!subtopics[st]) err(lw, `unknown subtopic "${st}"`)
        taught.add(st)
      }
    }
    // labs
    for (const lab of m.labs) {
      const lw = `${m.id}/labs/${lab.dir}`
      if (!lab.hasReadme) err(lw, 'missing README.md')
      for (const f of LAB_FILES) if (!lab.files.some((x) => x.path === f)) err(lw, `missing ${f}`)
      for (const st of lab.subtopics) if (!subtopics[st]) err(lw, `unknown subtopic "${st}"`)
    }
    // flashcards
    const cardIds = new Set()
    const cardsPer = Object.fromEntries(domSubs.map((k) => [k, 0]))
    for (const c of m.flashcards) {
      if (cardIds.has(c.id)) err(c.id, 'duplicate card number')
      cardIds.add(c.id)
      if (!c.front) err(c.id, 'missing front')
      if (!c.back) err(c.id, 'missing back')
      if (!c.tags.length) err(c.id, 'missing tags')
      if (!inDomain(c.subtopic)) err(c.id, `subtopic "${c.subtopic}" not in ${m.domain}`)
      else cardsPer[c.subtopic]++
    }
    // bank
    const bank = m.bank.questions
    // The 50:50 target applies to the collection, not each domain (D7 is NVIDIA-specific).
    const qPer = Object.fromEntries(domSubs.map((k) => [k, 0]))
    let inter = 0
    let hard = 0
    let multi = 0
    const numbers = new Set()
    if (m.bank.id !== `bank-${m.id}`) err(where, `bank id "${m.bank.id}" ≠ bank-${m.id}`)
    for (const q of bank) {
      const qw = q.id
      if (bankSeen.has(q.id) || seen.has(q.id)) err(qw, 'duplicate question id')
      bankSeen.add(q.id)
      if (numbers.has(q.number)) err(qw, `duplicate number Q${q.number}`)
      numbers.add(q.number)
      if (q.domain !== m.domain) err(qw, `domain "${q.domain}" ≠ module domain ${m.domain}`)
      if (!inDomain(q.subtopic)) err(qw, `subtopic "${q.subtopic}" not a ${m.domain} subtopic`)
      else qPer[q.subtopic]++
      if (q.difficulty === 'intermediate') inter++
      else if (q.difficulty === 'hard') hard++
      else err(qw, `difficulty "${q.difficulty}" not intermediate|hard`)
      if (checkQuestion(q, qw) === 'multi') multi++
    }
    if (bank.length !== BANK_TOTAL) err(where, `bank has ${bank.length} questions, expected ${BANK_TOTAL}`)
    if (inter !== BANK_INTERMEDIATE || hard !== BANK_HARD)
      err(where, `bank difficulty ${inter} intermediate / ${hard} hard, expected ${BANK_INTERMEDIATE} / ${BANK_HARD}`)
    // subtopic coverage
    const gaps = []
    for (const st of domSubs) {
      if (!taught.has(st)) gaps.push(`${st} not in any lesson`)
      if (cardsPer[st] < MIN_PER_SUBTOPIC) gaps.push(`${st} has ${cardsPer[st]} cards`)
      if (qPer[st] < MIN_PER_SUBTOPIC) gaps.push(`${st} has ${qPer[st]} bank questions`)
    }
    for (const g of gaps) err(where, `coverage: ${g} (need ≥${MIN_PER_SUBTOPIC} cards/questions and ≥1 lesson)`)
    const minCards = Math.min(...Object.values(cardsPer))
    const minQs = Math.min(...Object.values(qPer))
    courseRows.push({ m, spec, inter, hard, multi, minCards, minQs, taught: domSubs.filter((s) => taught.has(s)).length, subs: domSubs.length })
  }
}

// Summary table
const pad = (s, n) => String(s).padEnd(n)
const padL = (s, n) => String(s).padStart(n)
const header = pad('mock', 9) + domains.map((d) => padL(d.id, 5)).join('') + padL('total', 7) + padL('multi', 7)
console.log('\nNCP-AAI content audit')
console.log(header)
console.log(pad('target', 9) + domains.map((d) => padL(d.perMock, 5)).join('') + padL(EXPECTED_TOTAL, 7) + padL('9–13', 7))
console.log('-'.repeat(header.length))
for (const { mock, byDomain, multi } of rows) {
  const cells = domains.map((d) => padL(byDomain[d.id] === d.perMock ? byDomain[d.id] : `${byDomain[d.id]}!`, 5))
  const total = mock.questions.length === EXPECTED_TOTAL ? mock.questions.length : `${mock.questions.length}!`
  console.log(pad(mock.id, 9) + cells.join('') + padL(total, 7) + padL(multi, 7))
}
console.log('')

if (courseRows.length) {
  const cols = [
    ['module', 8, (r) => r.m.id],
    ['weight', 7, (r) => `${r.m.weight}%`],
    ['hours', 6, (r) => r.m.hours],
    ['lessons', 8, (r) => flag(r.m.lessons.length, r.spec?.lessons)],
    ['labs', 6, (r) => flag(r.m.labs.length, r.spec?.labs)],
    ['cards', 7, (r) => flag(r.m.flashcards.length, r.spec?.cards)],
    ['bank', 6, (r) => flag(r.m.bank.questions.length, BANK_TOTAL)],
    ['int/hard', 9, (r) => (r.inter === BANK_INTERMEDIATE && r.hard === BANK_HARD ? `${r.inter}/${r.hard}` : `${r.inter}/${r.hard}!`)],
    ['multi', 6, (r) => r.multi],
    ['taught', 8, (r) => (r.taught === r.subs ? `${r.taught}/${r.subs}` : `${r.taught}/${r.subs}!`)],
    ['min c/q', 8, (r) => `${r.minCards}/${r.minQs}${r.minCards < MIN_PER_SUBTOPIC || r.minQs < MIN_PER_SUBTOPIC ? '!' : ''}`],
  ]
  function flag(v, want) {
    return want == null || v === want ? v : `${v}!`
  }
  const head = cols.map(([h, w], i) => (i === 0 ? pad(h, w) : padL(h, w))).join('')
  console.log('Course modules  (min c/q = fewest flashcards / bank questions on any one subtopic)')
  console.log(head)
  console.log('-'.repeat(head.length))
  for (const r of courseRows) console.log(cols.map(([, w, f], i) => (i === 0 ? pad(f(r), w) : padL(f(r), w))).join(''))
  const tot = (f) => courseRows.reduce((n, r) => n + f(r), 0)
  console.log('-'.repeat(head.length))
  console.log(
    pad('total', 8) + padL('', 7) + padL(tot((r) => r.m.hours ?? 0), 6) + padL(tot((r) => r.m.lessons.length), 8) +
      padL(tot((r) => r.m.labs.length), 6) + padL(tot((r) => r.m.flashcards.length), 7) + padL(tot((r) => r.m.bank.questions.length), 6),
  )
  console.log('')
}

for (const id of coverageById.keys()) {
  if (!checkedIds.has(id)) err('coverage', `record references absent question ${id}`)
}
for (const [source, expected] of [['bank', 250], ['mock', 130]]) {
  for (const focus of ['foundation', 'nvidia-implementation']) {
    if (focusCounts[source][focus] !== expected) err(source, `expected ${expected} ${focus} questions, found ${focusCounts[source][focus]}`)
    if (coverage.targets?.[source]?.[focus] !== expected) err('coverage', `invalid ${source}/${focus} target`)
  }
}
for (const objective of validObjectives) {
  if (!objectivesSeen.has(objective)) err('objectives', `${objective} has no question`)
}

if (errors.length) {
  const shown = errors.slice(0, 60)
  console.error(`✗ content audit failed with ${errors.length} error(s):`)
  for (const e of shown) console.error('  - ' + e)
  if (errors.length > shown.length) console.error(`  … and ${errors.length - shown.length} more`)
  process.exit(1)
}
console.log(
  `✓ content audit passed: ${mocks.length} mocks, ${seen.size} questions, ${Object.keys(subtopics).length} subtopics` +
    (courseRows.length ? `; course: ${courseRows.length} modules, ${courseRows.reduce((n, r) => n + r.m.bank.questions.length, 0)} bank questions` : ''),
)
console.log(`✓ balanced focus: bank ${focusCounts.bank.foundation}/250 general and ${focusCounts.bank['nvidia-implementation']}/250 NVIDIA; mocks ${focusCounts.mock.foundation}/130 general and ${focusCounts.mock['nvidia-implementation']}/130 NVIDIA; ${objectivesSeen.size} official objectives covered`)
