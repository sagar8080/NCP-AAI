import type { Attempt, Catalog, OptionKey, Question } from '../types'

export function isCorrect(q: Question, given: OptionKey[] | undefined): boolean {
  if (!given || given.length !== q.answer.length) return false
  const set = new Set(given)
  return q.answer.every((a) => set.has(a))
}

/** Answered = exactly the required number of options selected. */
export const isAnswered = (q: Question, given: OptionKey[] | undefined) =>
  !!given && given.length === (q.choose || q.answer.length)

export function indexQuestions(catalog: Catalog): Map<string, Question> {
  const map = new Map<string, Question>()
  for (const m of catalog.mocks) for (const q of m.questions) map.set(q.id, q)
  return map
}

export interface Tally {
  id: string
  correct: number
  total: number
}
export const pct = (t: { correct: number; total: number }) => (t.total ? (100 * t.correct) / t.total : 0)

function tally(
  attempts: Attempt[],
  qIndex: Map<string, Question>,
  keyOf: (q: Question) => string,
): Map<string, Tally> {
  const out = new Map<string, Tally>()
  for (const a of attempts) {
    for (const id of a.questionIds) {
      const q = qIndex.get(id)
      if (!q) continue
      const k = keyOf(q)
      const t = out.get(k) ?? { id: k, correct: 0, total: 0 }
      t.total++
      if (isCorrect(q, a.answers[id])) t.correct++
      out.set(k, t)
    }
  }
  return out
}

export const domainTallies = (attempts: Attempt[], qIndex: Map<string, Question>) =>
  tally(attempts, qIndex, (q) => q.domain)
export const subtopicTallies = (attempts: Attempt[], qIndex: Map<string, Question>) =>
  tally(attempts, qIndex, (q) => q.subtopic)
export const focusTallies = (attempts: Attempt[], qIndex: Map<string, Question>) =>
  tally(attempts, qIndex, (q) => q.focus)

export const focusLabel = (focus: Question['focus']) =>
  focus === 'foundation' ? 'General agent engineering' : 'NVIDIA implementation'

export type Band = 'low' | 'mid' | 'high'
export const band = (p: number): Band => (p < 60 ? 'low' : p <= 75 ? 'mid' : 'high')

/** mm:ss with total minutes (e.g. 120:00), like an exam clock. */
export function formatClock(ms: number): string {
  const total = Math.max(0, Math.ceil(ms / 1000))
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
}

export function formatDuration(ms: number): string {
  const mins = Math.round(ms / 60000)
  if (mins < 1) return '<1 min'
  if (mins < 60) return `${mins} min`
  return `${Math.floor(mins / 60)} h ${mins % 60} min`
}

export function formatWhen(ts: number): string {
  const diff = Date.now() - ts
  const day = 86400000
  if (diff < 60000) return 'just now'
  if (diff < 3600000) return `${Math.floor(diff / 60000)} min ago`
  if (diff < day) return `${Math.floor(diff / 3600000)} h ago`
  if (diff < 7 * day) return `${Math.floor(diff / day)} d ago`
  return new Date(ts).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })
}

export function shuffle<T>(arr: T[]): T[] {
  const a = arr.slice()
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[a[i], a[j]] = [a[j], a[i]]
  }
  return a
}

export const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7)
