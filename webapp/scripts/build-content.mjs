#!/usr/bin/env node
// Parses ../BLUEPRINT.md (domains + subtopic map) and ../mocks/*.md (questions)
// into public/data/catalog.json. Source markdown is read-only here.
import { existsSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync, mkdirSync } from 'node:fs'
import { dirname, extname, join, relative, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
const webapp = resolve(here, '..')
const repo = resolve(webapp, '..')
const mocksDir = join(repo, 'mocks')
const blueprintPath = join(repo, 'BLUEPRINT.md')
const courseDir = join(repo, 'course')
const outPath = join(webapp, 'public', 'data', 'catalog.json')
const courseOutDir = join(webapp, 'public', 'data', 'course')

const WORDS = { one: 1, two: 2, three: 3, four: 4, five: 5 }

export function parseBlueprint(md) {
  const lines = md.replace(/\r\n/g, '\n').split('\n')
  const domains = []
  for (const line of lines) {
    // | D1 | Agent Architecture and Design | 15% | 10 | 40 |
    const m = line.match(/^\|\s*(D\d+)\s*\|\s*([^|]+?)\s*\|\s*(\d+)%\s*\|\s*(\d+)\s*\|/)
    if (m) domains.push({ id: m[1], name: m[2], weight: Number(m[3]), perMock: Number(m[4]) })
  }
  const subtopics = {}
  let current = null
  for (const line of lines) {
    const head = line.match(/^\*\*(D\d+)\s+[^*]+\*\*\s*$/)
    if (head) { current = head[1]; continue }
    if (/^#{1,3}\s/.test(line)) { current = null; continue }
    const item = current && line.match(/^(\d+)\.\s+(.+)$/)
    if (item) subtopics[`${current}.${item[1]}`] = item[2].trim()
  }
  return { domains, subtopics }
}

export function parseFrontmatter(md) {
  const text = md.replace(/\r\n/g, '\n')
  const m = text.match(/^---\n([\s\S]*?)\n---\n?/)
  const data = {}
  if (!m) return { data, body: text }
  for (const line of m[1].split('\n')) {
    const kv = line.match(/^(\w[\w-]*):\s*(.*)$/)
    if (!kv) continue
    // strip a trailing "# comment" (only when preceded by whitespace and not inside quotes)
    let v = kv[2].trim()
    if (!/^["']/.test(v)) v = v.replace(/\s+#.*$/, '').trim()
    const list = v.match(/^\[(.*)\]$/)
    if (list) data[kv[1]] = list[1].split(',').map((x) => x.trim().replace(/^["']|["']$/g, '')).filter(Boolean)
    else data[kv[1]] = v.replace(/^["']|["']$/g, '')
  }
  return { data, body: text.slice(m[0].length) }
}

const trimBlank = (arr) => {
  let s = 0, e = arr.length
  while (s < e && !arr[s].trim()) s++
  while (e > s && !arr[e - 1].trim()) e--
  return arr.slice(s, e)
}

function parseQuestion(mockId, number, lines) {
  const warnings = []
  const meta = {}
  let i = 0
  while (i < lines.length && !lines[i].trim()) i++
  for (; i < lines.length; i++) {
    const kv = lines[i].match(/^-\s*([a-z_-]+):\s*(.*?)\s*(#.*)?$/i)
    if (!kv) break
    meta[kv[1].toLowerCase()] = kv[2].trim()
  }
  const rest = lines.slice(i)
  const explIdx = rest.findIndex((l) => /^####\s+Explanation\s*$/i.test(l))
  const bodyLines = explIdx === -1 ? rest : rest.slice(0, explIdx)
  const explLines = explIdx === -1 ? [] : rest.slice(explIdx + 1)

  // Options: the trailing run of "A. text" lines (continuation lines attach to the previous option).
  const body = trimBlank(bodyLines)
  let firstOpt = -1
  for (let k = 0; k < body.length; k++) if (/^A\.\s+/.test(body[k])) firstOpt = k
  const options = []
  const stemLines = firstOpt === -1 ? body : body.slice(0, firstOpt)
  if (firstOpt !== -1) {
    for (const l of body.slice(firstOpt)) {
      const om = l.match(/^([A-H])\.\s+(.*)$/)
      if (om) options.push({ key: om[1], text: om[2].trim() })
      else if (l.trim() && options.length) options[options.length - 1].text += ' ' + l.trim()
    }
  } else warnings.push('no options found')

  const distractors = {}
  const explKeep = []
  for (const l of explLines) {
    const dm = l.match(/^[-*]\s+\*\*([A-H])(?:\.|:)?\*\*:?\s*(.*)$/)
    if (dm) distractors[dm[1]] = dm[2].trim()
    else explKeep.push(l)
  }

  const stem = trimBlank(stemLines).join('\n')
  const type = (meta.type || '').toLowerCase()
  const answer = (meta.answer || '').split(/[\s,]+/).map((s) => s.trim().toUpperCase()).filter(Boolean)
  const chooseM = stem.match(/\(Choose\s+(\w+)\.?\)/i)
  const choose = chooseM ? (WORDS[chooseM[1].toLowerCase()] ?? Number(chooseM[1])) || 0 : type === 'single' ? 1 : 0

  return {
    question: {
      id: `${mockId}-q${number}`,
      number,
      domain: meta.domain || '',
      subtopic: meta.subtopic || '',
      type,
      difficulty: meta.difficulty || '',
      focus: meta.focus || '',
      objective: meta.objective || '',
      answer,
      choose,
      stem,
      options,
      explanation: trimBlank(explKeep).join('\n'),
      distractors,
    },
    warnings,
  }
}

export function parseMock(md, fallbackId) {
  const text = md.replace(/\r\n/g, '\n')
  const { data, body } = parseFrontmatter(text)
  const id = data.id || fallbackId
  const questions = []
  const warnings = []
  const parts = body.split(/^###\s+Q(\d+)\s*$/m)
  for (let p = 1; p < parts.length; p += 2) {
    const number = Number(parts[p])
    const { question, warnings: w } = parseQuestion(id, number, parts[p + 1].split('\n'))
    questions.push(question)
    for (const msg of w) warnings.push(`${question.id}: ${msg}`)
  }
  return { mock: { id, title: data.title || id, theme: data.theme || '', questions }, warnings }
}

export function buildCatalog() {
  const { domains, subtopics } = parseBlueprint(readFileSync(blueprintPath, 'utf8'))
  const files = readdirSync(mocksDir).filter((f) => /\.md$/i.test(f)).sort()
  const mocks = []
  const warnings = []
  for (const f of files) {
    const { mock, warnings: w } = parseMock(readFileSync(join(mocksDir, f), 'utf8'), f.replace(/\.md$/i, ''))
    mocks.push(mock)
    warnings.push(...w)
  }
  return {
    catalog: {
      generatedAt: new Date().toISOString(),
      exam: { minutes: 120, passPct: 70, questionCountRange: '60–70', price: '$200' },
      domains,
      subtopics,
      mocks,
    },
    warnings,
  }
}


// ───────────── Course ─────────────

const LANG = {
  '.py': 'python',
  '.yml': 'yaml',
  '.yaml': 'yaml',
  '.json': 'json',
  '.md': 'markdown',
  '.co': 'colang',
  '.txt': 'text',
  '.sh': 'bash',
  '.toml': 'toml',
  '.ini': 'ini',
  '.cfg': 'ini',
}
const SKIP_DIRS = new Set(['__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', 'node_modules', '.venv'])
const TEXT_MAX = 400_000

const posix = (p) => p.split(sep).join('/')
const num = (v) => (v == null || v === '' || Number.isNaN(Number(v)) ? null : Number(v))
const asList = (v) => (Array.isArray(v) ? v : v ? String(v).split(/[\s,]+/).filter(Boolean) : [])

function listFiles(dir, base = dir) {
  const out = []
  for (const name of readdirSync(dir).sort()) {
    if (name.startsWith('.') || SKIP_DIRS.has(name)) continue
    const full = join(dir, name)
    const st = statSync(full)
    if (st.isDirectory()) out.push(...listFiles(full, base))
    else if (st.isFile() && !/\.(pyc|pyo|so|png|jpe?g|gif|pdf|zip|gz)$/i.test(name) && st.size <= TEXT_MAX) out.push(posix(relative(base, full)))
  }
  return out
}

/** Sort lab files: README, starter, solution, test_lab first, then the rest by path. */
const FILE_ORDER = ['README.md', 'starter.py', 'solution.py', 'test_lab.py']
const fileRank = (p) => (FILE_ORDER.includes(p) ? FILE_ORDER.indexOf(p) : FILE_ORDER.length)

export function parseFlashcards(md, moduleId) {
  const { data, body } = parseFrontmatter(md)
  const cards = []
  const warnings = []
  const parts = body.split(/^###\s+C(\d+)\s*$/m)
  for (let p = 1; p < parts.length; p += 2) {
    const n = Number(parts[p])
    const lines = parts[p + 1].split('\n')
    const meta = {}
    let i = 0
    while (i < lines.length && !lines[i].trim()) i++
    for (; i < lines.length; i++) {
      const kv = lines[i].match(/^-\s*([a-z_-]+):\s*(.*?)\s*(#.*)?$/i)
      if (!kv) break
      meta[kv[1].toLowerCase()] = kv[2].trim()
    }
    const rest = lines.slice(i).join('\n')
    const qm = rest.match(/\*\*Q:\*\*\s*([\s\S]*?)(?=\n\s*\*\*A:\*\*|$)/)
    const am = rest.match(/\*\*A:\*\*\s*([\s\S]*)$/)
    const id = `${moduleId}-C${n}`
    const card = {
      id,
      number: n,
      subtopic: meta.subtopic || '',
      tags: (meta.tags || '').split(',').map((t) => t.trim().toLowerCase()).filter(Boolean),
      front: qm ? qm[1].trim() : '',
      back: am ? am[1].trim() : '',
    }
    if (!card.front) warnings.push(`${id}: missing **Q:** front`)
    if (!card.back) warnings.push(`${id}: missing **A:** back`)
    cards.push(card)
  }
  return { deck: { id: data.id || `cards-${moduleId}`, title: data.title || '', domain: data.domain || '' }, cards, warnings }
}

function readIf(path) {
  return existsSync(path) ? readFileSync(path, 'utf8') : null
}

export function buildCourse() {
  const warnings = []
  if (!existsSync(courseDir)) return { index: null, modules: [], warnings }
  const folders = readdirSync(courseDir)
    .filter((f) => /^D\d{2}-/.test(f) && statSync(join(courseDir, f)).isDirectory())
    .sort()
  const modules = []
  for (const folder of folders) {
    const dir = join(courseDir, folder)
    const readme = readIf(join(dir, 'README.md'))
    const { data: fm, body: readmeBody } = parseFrontmatter(readme ?? '')
    const id = fm.id || folder.slice(0, 3)
    if (!readme) warnings.push(`${folder}: missing README.md`)

    // Objectives: bullets under "## Learning objectives"
    const objSection = (readmeBody.match(/^##\s+Learning objectives\s*\n([\s\S]*?)(?=^##\s|$(?![\s\S]))/m) || [])[1] || ''
    const objectives = objSection
      .split('\n')
      .filter((l) => /^\s*[-*]\s+/.test(l))
      .map((l) => l.replace(/^\s*[-*]\s+/, '').trim())

    // Lessons
    const lessonsDir = join(dir, 'lessons')
    const lessons = []
    if (existsSync(lessonsDir)) {
      for (const f of readdirSync(lessonsDir).filter((x) => x.endsWith('.md')).sort()) {
        const { data, body } = parseFrontmatter(readFileSync(join(lessonsDir, f), 'utf8'))
        const slug = f.replace(/\.md$/, '')
        const words = body.replace(/```[\s\S]*?```/g, ' ').split(/\s+/).filter(Boolean).length
        lessons.push({
          id: data.id || `${id}-${slug}`,
          slug,
          file: `lessons/${f}`,
          title: data.title || slug,
          subtopics: asList(data.subtopics),
          minutes: num(data.minutes),
          words,
          body,
        })
      }
    }

    // Labs
    const labsDir = join(dir, 'labs')
    const labs = []
    if (existsSync(labsDir)) {
      for (const d of readdirSync(labsDir).sort()) {
        const labDir = join(labsDir, d)
        if (!statSync(labDir).isDirectory() || SKIP_DIRS.has(d)) continue
        const files = listFiles(labDir)
          .sort((a, b) => fileRank(a) - fileRank(b) || a.localeCompare(b))
          .map((p) => ({
            path: p,
            language: LANG[extname(p).toLowerCase()] || 'text',
            content: readFileSync(join(labDir, p), 'utf8'),
          }))
        const readmeFile = files.find((x) => x.path === 'README.md')
        const { data, body } = parseFrontmatter(readmeFile?.content ?? '')
        labs.push({
          id: data.id || `${id}-${d}`,
          dir: d,
          path: `${folder}/labs/${d}`,
          title: data.title || d,
          subtopics: asList(data.subtopics),
          minutes: num(data.minutes),
          live: data.live || 'none',
          readme: body,
          files: files.filter((x) => x.path !== 'README.md'),
          hasReadme: !!readmeFile,
        })
      }
    }

    // Flashcards
    const cardsMd = readIf(join(dir, 'flashcards.md'))
    const { cards, warnings: cw } = cardsMd ? parseFlashcards(cardsMd, id) : { cards: [], warnings: [`${folder}: missing flashcards.md`] }
    warnings.push(...cw)

    // Question bank (same parser as the mocks)
    const qMd = readIf(join(dir, 'questions.md'))
    let bank = { id: `bank-${id}`, title: `${id} Question Bank`, theme: '', questions: [] }
    if (qMd) {
      const { mock, warnings: qw } = parseMock(qMd, `bank-${id}`)
      bank = mock
      warnings.push(...qw)
    } else warnings.push(`${folder}: missing questions.md`)

    const title = (fm.title || folder).replace(/^D\d+\s*·\s*/, '')
    modules.push({
      id,
      folder,
      domain: fm.domain || `D${Number(id.slice(1))}`,
      title,
      weight: num(fm.weight),
      hours: num(fm.hours),
      objectives,
      readme: readmeBody,
      lessons,
      labs,
      flashcards: cards,
      bank,
    })
  }
  const syllabusMd = readIf(join(courseDir, 'README.md'))
  const index = {
    generatedAt: new Date().toISOString(),
    syllabus: syllabusMd ? parseFrontmatter(syllabusMd).body : null,
    modules: modules.map((m) => ({
      id: m.id,
      folder: m.folder,
      domain: m.domain,
      title: m.title,
      weight: m.weight,
      hours: m.hours,
      objectives: m.objectives,
      lessons: m.lessons.map((l) => ({ id: l.id, slug: l.slug, title: l.title, minutes: l.minutes, subtopics: l.subtopics })),
      labs: m.labs.map((l) => ({ id: l.id, dir: l.dir, title: l.title, minutes: l.minutes })),
      cardIds: m.flashcards.map((c) => c.id),
      bankId: m.bank.id,
      counts: {
        lessons: m.lessons.length,
        labs: m.labs.length,
        cards: m.flashcards.length,
        questions: m.bank.questions.length,
      },
    })),
  }
  return { index, modules, warnings }
}

const isMain = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)
if (isMain) {
  const { catalog, warnings } = buildCatalog()
  const course = buildCourse()
  // The course index (small) rides along in catalog.json; each module's content is a lazily fetched file.
  catalog.course = course.index
  mkdirSync(dirname(outPath), { recursive: true })
  writeFileSync(outPath, JSON.stringify(catalog, null, 2) + '\n')
  const total = catalog.mocks.reduce((n, m) => n + m.questions.length, 0)
  console.log(
    `content: ${catalog.mocks.length} mocks, ${total} questions, ${catalog.domains.length} domains, ` +
      `${Object.keys(catalog.subtopics).length} subtopics -> public/data/catalog.json`,
  )
  for (const w of warnings) console.warn(`  warn: ${w}`)

  // Overwrite in place; only prune stale module files (tolerates filesystems that forbid deletes).
  if (existsSync(courseOutDir)) {
    const keep = new Set((course.modules ?? []).map((m) => `${m.id}.json`))
    for (const f of readdirSync(courseOutDir)) {
      if (!keep.has(f)) {
        try { rmSync(join(courseOutDir, f), { recursive: true, force: true }) } catch { /* ignore */ }
      }
    }
  }
  if (course.index) {
    mkdirSync(courseOutDir, { recursive: true })
    let bytes = 0
    for (const m of course.modules) {
      const json = JSON.stringify(m)
      bytes += json.length
      writeFileSync(join(courseOutDir, `${m.id}.json`), json + '\n')
    }
    const t = (k) => course.index.modules.reduce((n, m) => n + m.counts[k], 0)
    console.log(
      `course: ${course.modules.length} modules, ${t('lessons')} lessons, ${t('labs')} labs, ${t('cards')} cards, ` +
        `${t('questions')} bank questions (${Math.round(bytes / 1024)} KB) -> public/data/course/D01.json…`,
    )
    for (const w of course.warnings) console.warn(`  warn: ${w}`)
  }
}
