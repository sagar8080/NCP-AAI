import type { Attempt, Session } from '../types'

const PREFIX = 'ncp-aai:'
const ATTEMPTS = PREFIX + 'attempts'
const SESSION = PREFIX + 'session:'
const THEME = PREFIX + 'theme'
const MAX_ATTEMPTS = 200

export function read<T>(key: string, fallback: T): T {
  try {
    const raw = window.localStorage.getItem(key)
    return raw == null ? fallback : (JSON.parse(raw) as T)
  } catch {
    return fallback
  }
}

export function write(key: string, value: unknown): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value))
  } catch {
    /* storage full, blocked or unavailable — the app keeps working in memory */
  }
}

function remove(key: string): void {
  try {
    window.localStorage.removeItem(key)
  } catch {
    /* ignore */
  }
}

export const sessionKey = (mode: string, mockId?: string) => (mockId ? `${mode}:${mockId}` : mode)

export function loadSession(key: string): Session | null {
  const s = read<Session | null>(SESSION + key, null)
  return s && Array.isArray(s.questionIds) ? s : null
}
export const saveSession = (s: Session) => write(SESSION + s.key, s)
export const clearSession = (key: string) => remove(SESSION + key)

export function loadAttempts(): Attempt[] {
  const list = read<Attempt[]>(ATTEMPTS, [])
  return Array.isArray(list) ? list : []
}
export function saveAttempt(a: Attempt): void {
  const list = [a, ...loadAttempts().filter((x) => x.id !== a.id)].slice(0, MAX_ATTEMPTS)
  write(ATTEMPTS, list)
}
export function deleteAttempt(id: string): void {
  write(ATTEMPTS, loadAttempts().filter((x) => x.id !== id))
}

export type ThemePref = 'light' | 'dark' | 'system'
export const loadTheme = (): ThemePref => {
  const t = read<string>(THEME, 'system')
  return t === 'light' || t === 'dark' ? t : 'system'
}
export const saveTheme = (t: ThemePref) => (t === 'system' ? remove(THEME) : write(THEME, t))

// ───────────── Course progress ─────────────

const PROGRESS = PREFIX + 'course:progress'
const CARDS = PREFIX + 'course:cards'
const BANK_BEST = PREFIX + 'course:bank-best'
const QSTATS = PREFIX + 'course:qstats'

export interface LastVisit {
  moduleId: string
  tab: string
  item?: string
  title: string
  at: number
}
export interface CourseProgress {
  lessonsRead: string[]
  labsDone: string[]
  last?: LastVisit
}

export function loadProgress(): CourseProgress {
  const p = read<Partial<CourseProgress> | null>(PROGRESS, null)
  return {
    lessonsRead: Array.isArray(p?.lessonsRead) ? p.lessonsRead : [],
    labsDone: Array.isArray(p?.labsDone) ? p.labsDone : [],
    last: p?.last && typeof p.last.moduleId === 'string' ? p.last : undefined,
  }
}
export const saveProgress = (p: CourseProgress) => write(PROGRESS, p)

function toggleIn(list: string[], id: string, on: boolean) {
  const rest = list.filter((x) => x !== id)
  return on ? [...rest, id] : rest
}
export function setLessonRead(id: string, on: boolean): CourseProgress {
  const p = loadProgress()
  const next = { ...p, lessonsRead: toggleIn(p.lessonsRead, id, on) }
  saveProgress(next)
  return next
}
export function setLabDone(id: string, on: boolean): CourseProgress {
  const p = loadProgress()
  const next = { ...p, labsDone: toggleIn(p.labsDone, id, on) }
  saveProgress(next)
  return next
}
export function setLastVisit(last: Omit<LastVisit, 'at'>): void {
  const p = loadProgress()
  saveProgress({ ...p, last: { ...last, at: Date.now() } })
}

/** Leitner state per flashcard. box 0 = never studied; 1–5 = Leitner boxes. */
export interface CardState {
  box: number
  due: number
  reviews: number
  lapses: number
  last: number
}
export function loadCardStates(): Record<string, CardState> {
  const m = read<Record<string, CardState> | null>(CARDS, null)
  return m && typeof m === 'object' ? m : {}
}
export function saveCardState(id: string, s: CardState): void {
  write(CARDS, { ...loadCardStates(), [id]: s })
}
export function resetCardStates(ids: string[]): void {
  const m = loadCardStates()
  for (const id of ids) delete m[id]
  write(CARDS, m)
}

/** Best timed bank-test score (0–100) per module. */
export function loadBankBest(): Record<string, number> {
  const m = read<Record<string, number> | null>(BANK_BEST, null)
  return m && typeof m === 'object' ? m : {}
}
export function recordBankScore(moduleId: string, pct: number): void {
  const m = loadBankBest()
  if (!(moduleId in m) || pct > m[moduleId]) write(BANK_BEST, { ...m, [moduleId]: Math.round(pct * 10) / 10 })
}

/** Per bank question: times answered and whether the latest answer was right. */
export interface QStat {
  n: number
  ok: boolean
  at: number
}
export function loadQStats(): Record<string, QStat> {
  const m = read<Record<string, QStat> | null>(QSTATS, null)
  return m && typeof m === 'object' ? m : {}
}
export function recordQStats(results: { id: string; ok: boolean }[]): void {
  if (!results.length) return
  const m = loadQStats()
  const at = Date.now()
  for (const r of results) m[r.id] = { n: (m[r.id]?.n ?? 0) + 1, ok: r.ok, at }
  write(QSTATS, m)
}
