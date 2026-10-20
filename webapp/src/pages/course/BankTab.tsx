import { useMemo, useState } from 'react'
import { ArrowRight, BookOpen, ChevronDown, Clock3, ListChecks, Play, RotateCcw, Shuffle, Timer, Trophy } from 'lucide-react'
import type { Catalog, CourseModule, Question, Session } from '../../types'
import { navigate } from '../../lib/router'
import { BANK_TEST_MINUTES, createBankSession } from '../../lib/session'
import { formatClock, formatDuration, formatWhen, isAnswered, pct, shuffle } from '../../lib/scoring'
import { loadAttempts, loadBankBest, loadQStats, loadSession, sessionKey } from '../../lib/storage'
import { Modal } from '../../components/Modal'

type Filter = 'all' | 'intermediate' | 'hard' | 'unseen' | 'wrong'
const FILTERS: [Filter, string][] = [
  ['all', 'All'],
  ['intermediate', 'Intermediate'],
  ['hard', 'Hard'],
  ['unseen', 'Unseen'],
  ['wrong', 'Previously wrong'],
]

export function BankTab({ catalog, module, qIndex }: { catalog: Catalog; module: CourseModule; qIndex: Map<string, Question> }) {
  const [filter, setFilter] = useState<Filter>('all')
  const [subtopic, setSubtopic] = useState('')
  const [focus, setFocus] = useState<Question['focus'] | ''>('')
  const [order, setOrder] = useState<'bank' | 'shuffle'>('bank')
  const [confirm, setConfirm] = useState<null | (() => void)>(null)
  const [version, setVersion] = useState(0)
  const qs = module.bank.questions
  const stats = useMemo(() => loadQStats(), [version]) // eslint-disable-line react-hooks/exhaustive-deps
  const best = loadBankBest()[module.id]
  const practice = useMemo(() => loadSession(sessionKey('bank', module.id)), [module.id, version])
  const test = useMemo(() => loadSession(sessionKey('bank-test', module.id)), [module.id, version])
  const attempts = useMemo(() => loadAttempts().filter((a) => a.moduleId === module.id), [module.id])

  const seen = qs.filter((q) => stats[q.id]).length
  const wrong = qs.filter((q) => stats[q.id] && !stats[q.id].ok).length
  const counts: Record<Filter, number> = {
    all: qs.length,
    intermediate: qs.filter((q) => q.difficulty === 'intermediate').length,
    hard: qs.filter((q) => q.difficulty === 'hard').length,
    unseen: qs.length - seen,
    wrong,
  }
  const subtopics = useMemo(() => {
    const m = new Map<string, number>()
    for (const q of qs) m.set(q.subtopic, (m.get(q.subtopic) ?? 0) + 1)
    return [...m.entries()].sort((a, b) => a[0].localeCompare(b[0], undefined, { numeric: true }))
  }, [qs])

  const pool = qs.filter((q) => {
    if (focus && q.focus !== focus) return false
    if (subtopic && q.subtopic !== subtopic) return false
    if (filter === 'intermediate' || filter === 'hard') return q.difficulty === filter
    if (filter === 'unseen') return !stats[q.id]
    if (filter === 'wrong') return !!stats[q.id] && !stats[q.id].ok
    return true
  })
  const filterLabel = [FILTERS.find(([k]) => k === filter)![1], subtopic, focus === 'foundation' ? 'General' : focus ? 'NVIDIA' : ''].filter((x) => x && x !== 'All').join(' · ')

  const withConfirm = (existing: Session | null, go: () => void) => (existing ? setConfirm(() => go) : go())
  const startPractice = () => {
    const ids = (order === 'shuffle' ? shuffle(pool) : pool).map((q) => q.id)
    createBankSession(module.id, module.title, 'bank', ids, filterLabel || undefined)
    navigate(`bank/${module.id}`)
  }
  const startTest = () => {
    createBankSession(module.id, module.title, 'bank-test', shuffle(qs).map((q) => q.id))
    navigate(`bank-test/${module.id}`)
  }
  const progressOf = (s: Session) => s.questionIds.filter((id) => qIndex.get(id) && isAnswered(qIndex.get(id)!, s.answers[id])).length

  return (
    <div className="bank-grid">
      <section className="panel bank-practice" aria-labelledby="bp-h">
        <div className="panel-head">
          <h2 id="bp-h">
            <BookOpen size={17} aria-hidden /> Practice
          </h2>
          <span className="muted small">Instant feedback and explanations</span>
        </div>
        <div className="bank-stats">
          <div>
            <strong>
              {seen}/{qs.length}
            </strong>
            <span>answered at least once</span>
          </div>
          <div className={wrong ? 'bad' : ''}>
            <strong>{wrong}</strong>
            <span>last answer wrong</span>
          </div>
          <div>
            <strong>
              {counts.intermediate}/{counts.hard}
            </strong>
            <span>intermediate / hard</span>
          </div>
        </div>
        <div className="segmented bank-filter" role="radiogroup" aria-label="Question filter">
          {FILTERS.map(([k, label]) => (
            <button key={k} type="button" role="radio" aria-checked={filter === k} className={filter === k ? 'on' : ''} onClick={() => setFilter(k)}>
              {label} <span className="seg-n">{counts[k]}</span>
            </button>
          ))}
        </div>
        <div className="bank-row">
          <label className="select">
            <span className="sr-only">Question focus</span>
            <select value={focus} onChange={(e) => setFocus(e.target.value as Question['focus'] | '')}>
              <option value="">Both categories ({qs.length})</option>
              <option value="foundation">General ({qs.filter((q) => q.focus === 'foundation').length})</option>
              <option value="nvidia-implementation">NVIDIA ({qs.filter((q) => q.focus === 'nvidia-implementation').length})</option>
            </select>
            <ChevronDown size={16} aria-hidden />
          </label>
          <label className="select">
            <span className="sr-only">Subtopic</span>
            <select value={subtopic} onChange={(e) => setSubtopic(e.target.value)}>
              <option value="">All subtopics</option>
              {subtopics.map(([s, n]) => (
                <option key={s} value={s}>
                  {s} · {(catalog.subtopics[s] ?? '').slice(0, 52)}
                  {(catalog.subtopics[s] ?? '').length > 52 ? '…' : ''} ({n})
                </option>
              ))}
            </select>
            <ChevronDown size={16} aria-hidden />
          </label>
          <div className="segmented" role="radiogroup" aria-label="Order">
            <button type="button" role="radio" aria-checked={order === 'bank'} className={order === 'bank' ? 'on' : ''} onClick={() => setOrder('bank')}>
              Bank order
            </button>
            <button type="button" role="radio" aria-checked={order === 'shuffle'} className={order === 'shuffle' ? 'on' : ''} onClick={() => setOrder('shuffle')}>
              <Shuffle size={13} aria-hidden /> Shuffle
            </button>
          </div>
        </div>
        <div className="bank-go">
          <p className="muted">{pool.length ? `${pool.length} question${pool.length === 1 ? '' : 's'} match.` : 'No questions match this filter.'}</p>
          <button type="button" className="btn btn-primary btn-lg" disabled={!pool.length} onClick={() => withConfirm(practice, startPractice)}>
            <Play size={17} aria-hidden /> Start practice
          </button>
        </div>
        {practice && (
          <div className="drill-resume">
            <BookOpen size={18} aria-hidden />
            <span>
              Practice in progress · {practice.checked.length}/{practice.questionIds.length} checked
            </span>
            <a className="btn btn-secondary btn-sm" href={`#/bank/${module.id}`}>
              Resume <ArrowRight size={15} aria-hidden />
            </a>
          </div>
        )}
      </section>

      <section className="panel bank-test" aria-labelledby="bt-h">
        <div className="panel-head">
          <h2 id="bt-h">
            <Timer size={17} aria-hidden /> Timed bank test
          </h2>
          {best != null && (
            <span className={`score-pill ${best >= catalog.exam.passPct ? 'pass' : 'fail'}`}>
              <Trophy size={12} aria-hidden /> best {Math.round(best)}%
            </span>
          )}
        </div>
        <ul className="test-facts">
          <li>
            <ListChecks size={16} aria-hidden /> All {qs.length} questions, shuffled
          </li>
          <li>
            <Clock3 size={16} aria-hidden /> {BANK_TEST_MINUTES} minutes, auto-submits at 00:00
          </li>
          <li>
            <Timer size={16} aria-hidden /> Exam-style: no feedback until you submit
          </li>
        </ul>
        {test ? (
          <div className="test-actions">
            <a className="btn btn-primary btn-lg" href={`#/bank-test/${module.id}`}>
              <RotateCcw size={17} aria-hidden /> Resume test
            </a>
            <span className="muted small">
              {progressOf(test)}/{test.questionIds.length} answered · {formatClock(test.remainingMs ?? 0)} left
            </span>
          </div>
        ) : (
          <button type="button" className="btn btn-primary btn-lg btn-block" onClick={startTest}>
            <Play size={17} aria-hidden /> Start {BANK_TEST_MINUTES}-minute test
          </button>
        )}
        {test && (
          <button type="button" className="link-btn" onClick={() => withConfirm(test, startTest)}>
            Discard and start over
          </button>
        )}

        {attempts.length > 0 && (
          <>
            <h3 className="subhead">Recent attempts</h3>
            <ul className="history compact">
              {attempts.slice(0, 5).map((a) => {
                const p = Math.round(pct(a))
                return (
                  <li key={a.id}>
                    <a className="history-row" href={`#/results/${a.id}`}>
                      <span className={`score-pill ${a.mode === 'bank-test' ? (p >= catalog.exam.passPct ? 'pass' : 'fail') : 'neutral'}`}>{p}%</span>
                      <span className="history-title">
                        <strong>{a.mode === 'bank-test' ? 'Timed test' : 'Practice'}</strong>
                        <span className="muted">
                          {a.correct}/{a.total} · {formatDuration(a.durationMs)}
                        </span>
                      </span>
                      <span className="muted small">{formatWhen(a.finishedAt)}</span>
                    </a>
                  </li>
                )
              })}
            </ul>
          </>
        )}
      </section>

      <Modal
        open={!!confirm}
        title="Replace the session in progress?"
        onClose={() => setConfirm(null)}
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setConfirm(null)} data-autofocus>
              Cancel
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                const go = confirm
                setConfirm(null)
                setVersion((v) => v + 1)
                go?.()
              }}
            >
              <Shuffle size={15} aria-hidden /> Replace &amp; start
            </button>
          </>
        }
      >
        <p>Your unfinished session will be discarded. Finish it first if you want it counted in your history.</p>
      </Modal>
    </div>
  )
}
