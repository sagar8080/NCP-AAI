import { useEffect, useState, useSyncExternalStore } from 'react'
import type { Attempt, CourseIndex, CourseModule, CourseModuleMeta, Question } from '../types'
import { loadBankBest, loadCardStates, loadProgress, type CardState, type CourseProgress } from './storage'

/**
 * Lazy loader for per-module course content (public/data/course/Dxx.json).
 * Loaded modules are cached for the life of the page, and their question-bank
 * questions are registered in `bankQuestions` so the runner / results / readiness
 * panels can resolve bank question ids like any mock question.
 */

const cache = new Map<string, CourseModule>()
const pending = new Map<string, Promise<CourseModule>>()
export const bankQuestions = new Map<string, Question>()
let version = 0
const listeners = new Set<() => void>()
const notify = () => {
  version++
  for (const l of listeners) l()
}

export function loadModule(id: string): Promise<CourseModule> {
  const hit = cache.get(id)
  if (hit) return Promise.resolve(hit)
  let p = pending.get(id)
  if (!p) {
    p = fetch(`${import.meta.env.BASE_URL}data/course/${encodeURIComponent(id)}.json`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json() as Promise<CourseModule>
      })
      .then((m) => {
        cache.set(id, m)
        for (const q of m.bank.questions) bankQuestions.set(q.id, q)
        notify()
        return m
      })
      .finally(() => pending.delete(id))
    pending.set(id, p)
  }
  return p
}

export const getCachedModule = (id: string) => cache.get(id)

/** Re-renders whenever a module finishes loading. */
export function useCourseVersion(): number {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb)
      return () => listeners.delete(cb)
    },
    () => version,
  )
}

export function useModule(id: string | undefined): { module: CourseModule | null; error: string | null } {
  const [state, setState] = useState<{ id?: string; module: CourseModule | null; error: string | null }>(() => ({
    id,
    module: id ? cache.get(id) ?? null : null,
    error: null,
  }))
  useEffect(() => {
    if (!id) return
    let alive = true
    if (cache.has(id)) setState({ id, module: cache.get(id)!, error: null })
    else
      loadModule(id)
        .then((m) => alive && setState({ id, module: m, error: null }))
        .catch((e: unknown) => alive && setState({ id, module: null, error: e instanceof Error ? e.message : String(e) }))
    return () => {
      alive = false
    }
  }, [id])
  if (state.id !== id) return { module: id ? cache.get(id) ?? null : null, error: null }
  return { module: state.module, error: state.error }
}

export const bankModuleId = (mockId?: string) => (mockId && mockId.startsWith('bank-') ? mockId.slice(5) : undefined)

/** Module ids referenced by saved bank attempts (so readiness / results can resolve their questions). */
export function referencedModules(attempts: Attempt[]): string[] {
  const s = new Set<string>()
  for (const a of attempts) {
    const id = a.moduleId ?? bankModuleId(a.mockId)
    if (id) s.add(id)
  }
  return [...s]
}

// ───────────── Progress ─────────────

export const MASTERED_BOX = 4

export interface ModuleProgress {
  lessonsRead: number
  lessons: number
  labsDone: number
  labs: number
  mastered: number
  cards: number
  bankBest: number | null
  /** 0–1: mean of lessons, labs, mastered cards and best bank score. */
  overall: number
}

export function moduleProgress(
  m: CourseModuleMeta,
  p: CourseProgress = loadProgress(),
  cards: Record<string, CardState> = loadCardStates(),
  best: Record<string, number> = loadBankBest(),
): ModuleProgress {
  const read = new Set(p.lessonsRead)
  const done = new Set(p.labsDone)
  const lessonsRead = m.lessons.filter((l) => read.has(l.id)).length
  const labsDone = m.labs.filter((l) => done.has(l.id)).length
  const mastered = m.cardIds.filter((id) => (cards[id]?.box ?? 0) >= MASTERED_BOX).length
  const bankBest = best[m.id] ?? null
  const f = (a: number, b: number) => (b ? a / b : 0)
  const overall = (f(lessonsRead, m.lessons.length) + f(labsDone, m.labs.length) + f(mastered, m.cardIds.length) + (bankBest ?? 0) / 100) / 4
  return { lessonsRead, lessons: m.lessons.length, labsDone, labs: m.labs.length, mastered, cards: m.cardIds.length, bankBest, overall }
}

export function courseProgress(index: CourseIndex) {
  const p = loadProgress()
  const cards = loadCardStates()
  const best = loadBankBest()
  const rows = index.modules.map((m) => ({ m, prog: moduleProgress(m, p, cards, best) }))
  const sum = (k: keyof ModuleProgress) => rows.reduce((n, r) => n + ((r.prog[k] as number) ?? 0), 0)
  const bankScores = rows.map((r) => r.prog.bankBest).filter((x): x is number => x != null)
  return {
    rows,
    last: p.last,
    lessonsRead: sum('lessonsRead'),
    lessons: sum('lessons'),
    labsDone: sum('labsDone'),
    labs: sum('labs'),
    mastered: sum('mastered'),
    cards: sum('cards'),
    bankTaken: bankScores.length,
    bankAvg: bankScores.length ? bankScores.reduce((a, b) => a + b, 0) / bankScores.length : null,
    overall: rows.length ? rows.reduce((n, r) => n + r.prog.overall, 0) / rows.length : 0,
  }
}

export const TAB_LABEL: Record<string, string> = {
  overview: 'Overview',
  lessons: 'Lesson',
  labs: 'Lab',
  flashcards: 'Flashcards',
  bank: 'Question bank',
}
