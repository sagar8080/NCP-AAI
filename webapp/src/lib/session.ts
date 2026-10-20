import type { Attempt, Catalog, Mock, Question, Session } from '../types'
import { isCorrect, newId, shuffle } from './scoring'
import { CONTENT_REVISION } from './contentRevision'
import { clearSession, loadSession, recordBankScore, recordQStats, saveAttempt, saveSession, sessionKey } from './storage'

export function getOrCreateMockSession(catalog: Catalog, mode: 'exam' | 'practice', mock: Mock): Session {
  const key = sessionKey(mode, mock.id)
  const existing = loadSession(key)
  const ids = new Set(mock.questions.map((q) => q.id))
  if (existing && existing.questionIds.every((id) => ids.has(id))) return existing
  const s: Session = {
    contentRevision: CONTENT_REVISION,
    key,
    mode,
    mockId: mock.id,
    title: mock.title,
    questionIds: mock.questions.map((q) => q.id),
    answers: {},
    flagged: [],
    checked: [],
    current: 0,
    startedAt: Date.now(),
    elapsedMs: 0,
    remainingMs: mode === 'exam' ? catalog.exam.minutes * 60_000 : undefined,
    warned: [],
  }
  saveSession(s)
  return s
}

export function createDrillSession(catalog: Catalog, domains: string[], count: number): Session {
  const pool = catalog.mocks.flatMap((m) => m.questions).filter((q) => domains.includes(q.domain))
  const picked = shuffle(pool).slice(0, count)
  const s: Session = {
    contentRevision: CONTENT_REVISION,
    key: sessionKey('drill'),
    mode: 'drill',
    title: `Domain drill · ${domains.join(', ')}`,
    questionIds: picked.map((q) => q.id),
    answers: {},
    flagged: [],
    checked: [],
    current: 0,
    startedAt: Date.now(),
    elapsedMs: 0,
    warned: [],
  }
  saveSession(s)
  return s
}

export const BANK_TEST_MINUTES = 90

/** Practice (instant feedback) or timed test over a module's question bank. */
export function createBankSession(
  moduleId: string,
  moduleTitle: string,
  mode: 'bank' | 'bank-test',
  questionIds: string[],
  label?: string,
): Session {
  const s: Session = {
    contentRevision: CONTENT_REVISION,
    key: sessionKey(mode, moduleId),
    mode,
    mockId: `bank-${moduleId}`,
    moduleId,
    title: `${moduleId.replace(/^D0?/, 'D')} ${moduleTitle} · ${mode === 'bank-test' ? 'Timed bank test' : label ? `Bank practice (${label})` : 'Bank practice'}`,
    questionIds,
    answers: {},
    flagged: [],
    checked: [],
    current: 0,
    startedAt: Date.now(),
    elapsedMs: 0,
    remainingMs: mode === 'bank-test' ? BANK_TEST_MINUTES * 60_000 : undefined,
    timeLimitMs: mode === 'bank-test' ? BANK_TEST_MINUTES * 60_000 : undefined,
    exitTo: `course/${moduleId}/bank`,
    warned: [],
  }
  saveSession(s)
  return s
}

export function finishSession(s: Session, qIndex: Map<string, Question>, opts: { autoSubmitted?: boolean; timeLimitMs?: number } = {}): Attempt {
  let correct = 0
  for (const id of s.questionIds) {
    const q = qIndex.get(id)
    if (q && isCorrect(q, s.answers[id])) correct++
  }
  const attempt: Attempt = {
    contentRevision: s.contentRevision,
    id: newId(),
    mode: s.mode,
    mockId: s.mockId,
    title: s.title,
    startedAt: s.startedAt,
    finishedAt: Date.now(),
    durationMs: s.elapsedMs,
    timeLimitMs: opts.timeLimitMs,
    autoSubmitted: opts.autoSubmitted,
    questionIds: s.questionIds,
    answers: s.answers,
    flagged: s.flagged,
    correct,
    total: s.questionIds.length,
    moduleId: s.moduleId,
  }
  saveAttempt(attempt)
  if (s.mode === 'bank-test' && s.moduleId) {
    recordBankScore(s.moduleId, attempt.total ? (100 * correct) / attempt.total : 0)
    recordQStats(
      s.questionIds
        .filter((id) => (s.answers[id] ?? []).length > 0)
        .map((id) => ({ id, ok: !!qIndex.get(id) && isCorrect(qIndex.get(id)!, s.answers[id]) })),
    )
  }
  clearSession(s.key)
  return attempt
}
