import { useMemo, useState } from 'react'
import { motion } from 'motion/react'
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  Clock3,
  Flag,
  GraduationCap,
  Home as HomeIcon,
  RotateCcw,
  Target,
  XCircle,
} from 'lucide-react'
import type { Catalog, Question } from '../types'
import { DomainBars } from '../components/DomainBars'
import { Inline, Markdown } from '../components/Markdown'
import { domainTallies, focusTallies, focusLabel, formatDuration, isAnswered, isCorrect, pct, subtopicTallies } from '../lib/scoring'
import { CONTENT_REVISION } from '../lib/contentRevision'
import { loadAttempts } from '../lib/storage'

interface Props {
  catalog: Catalog
  qIndex: Map<string, Question>
  attemptId: string
}

type Filter = 'all' | 'incorrect' | 'flagged' | 'unanswered'

export function Results({ catalog, qIndex, attemptId }: Props) {
  const attempt = useMemo(() => loadAttempts().find((a) => a.id === attemptId), [attemptId])
  const [filter, setFilter] = useState<Filter>('all')
  const [domainFilter, setDomainFilter] = useState<string>('')
  const [openIds, setOpenIds] = useState<Set<string>>(new Set())

  const questions = useMemo(
    () => (attempt ? attempt.questionIds.map((id) => qIndex.get(id)).filter((q): q is Question => !!q) : []),
    [attempt, qIndex],
  )

  if (!attempt)
    return (
      <div className="centered inline">
        <h1>Result not found</h1>
        <p className="muted">This attempt isn’t in this browser’s history (it may have been cleared).</p>
        <a className="btn btn-primary" href="#/home">
          Back to mocks
        </a>
      </div>
    )

  const score = pct(attempt)
  const passLine = catalog.exam.passPct
  const passed = score >= passLine
  const currentContent = attempt.contentRevision === CONTENT_REVISION
  const fTally = focusTallies([attempt], qIndex)
  const focusRows = (['foundation', 'nvidia-implementation'] as const).map((id) => ({
    id: id === 'foundation' ? 'General' : 'NVIDIA', label: focusLabel(id), correct: fTally.get(id)?.correct ?? 0, total: fTally.get(id)?.total ?? 0,
  }))
  const dTally = domainTallies([attempt], qIndex)
  const sTally = subtopicTallies([attempt], qIndex)
  const isBank = attempt.mode === 'bank' || attempt.mode === 'bank-test'
  const moduleId = attempt.moduleId
  const subtopicRows = [...sTally.values()]
    .map((t) => ({ id: t.id, label: catalog.subtopics[t.id] ?? t.id, correct: t.correct, total: t.total }))
    .sort((a, b) => pct(a) - pct(b) || a.id.localeCompare(b.id, undefined, { numeric: true }))
  const domainRows = catalog.domains
    .filter((d) => dTally.has(d.id))
    .map((d) => ({ id: d.id, label: d.name, weight: d.weight, correct: dTally.get(d.id)!.correct, total: dTally.get(d.id)!.total }))
    .sort((a, b) => pct(a) - pct(b) || b.weight - a.weight)
  const weakSubs = [...sTally.values()]
    .filter((t) => t.correct < t.total)
    .sort((a, b) => pct(a) - pct(b) || b.total - a.total || a.id.localeCompare(b.id, undefined, { numeric: true }))
    .slice(0, 8)
  const weakDomains = domainRows.filter((r) => pct(r) < 75).slice(0, 3).map((r) => r.id)
  const flaggedSet = new Set(attempt.flagged)
  const unansweredCount = questions.filter((q) => !isAnswered(q, attempt.answers[q.id])).length
  const incorrectCount = questions.filter((q) => !isCorrect(q, attempt.answers[q.id])).length

  const filtered = questions
    .map((q, i) => ({ q, i }))
    .filter(({ q }) => {
      if (domainFilter && q.domain !== domainFilter) return false
      if (filter === 'incorrect') return !isCorrect(q, attempt.answers[q.id])
      if (filter === 'flagged') return flaggedSet.has(q.id)
      if (filter === 'unanswered') return !isAnswered(q, attempt.answers[q.id])
      return true
    })

  const toggle = (id: string) =>
    setOpenIds((s) => {
      const n = new Set(s)
      if (n.has(id)) n.delete(id)
      else n.add(id)
      return n
    })
  const allOpen = filtered.length > 0 && filtered.every(({ q }) => openIds.has(q.id))
  const modeLabel = { exam: 'Exam mode', practice: 'Practice mode', drill: 'Domain drill', bank: 'Bank practice', 'bank-test': 'Timed bank test' }[attempt.mode]
  const R = 52
  const C = 2 * Math.PI * R

  return (
    <div className="results">
      <section className={`score-card ${passed ? 'is-pass' : 'is-fail'}`}>
        <div className="score-ring" aria-hidden>
          <svg viewBox="0 0 120 120">
            <circle cx="60" cy="60" r={R} className="ring-track" />
            <motion.circle
              cx="60"
              cy="60"
              r={R}
              className="ring-fill"
              strokeDasharray={C}
              initial={{ strokeDashoffset: C }}
              animate={{ strokeDashoffset: C * (1 - score / 100) }}
              transition={{ duration: 0.9, ease: 'easeOut' }}
            />
            <line
              x1="60"
              y1="4"
              x2="60"
              y2="16"
              className="ring-target"
              transform={`rotate(${(passLine / 100) * 360} 60 60)`}
            />
          </svg>
          <div className="ring-label">
            <strong>{Math.round(score)}%</strong>
            <span>score</span>
          </div>
        </div>
        <div className="score-copy">
          <p className="eyebrow">
            {attempt.mode === 'drill' ? 'Domain drill' : isBank ? attempt.title.replace(/ · [^·]+$/, '') : attempt.title} · {modeLabel}
          </p>
          <h1>
            {passed ? <CheckCircle2 size={26} aria-hidden /> : <XCircle size={26} aria-hidden />}
            {passed ? `Above the ${passLine}% target` : `Below the ${passLine}% target`}
          </h1>
          <p className="muted">
            {attempt.autoSubmitted && (
              <span className="auto-note">
                <AlertTriangle size={14} aria-hidden /> Time expired — auto-submitted.{' '}
              </span>
            )}
            NVIDIA does not publish the pass score; {passLine}% is this app’s target line.
          </p>
          <dl className="score-stats">
            <div>
              <dt>Correct</dt>
              <dd>
                {attempt.correct}/{attempt.total}
              </dd>
            </div>
            <div>
              <dt>Time used</dt>
              <dd>
                {formatDuration(attempt.durationMs)}
                {attempt.timeLimitMs ? <span className="muted"> / {formatDuration(attempt.timeLimitMs)}</span> : null}
              </dd>
            </div>
            <div>
              <dt>Flagged</dt>
              <dd>{attempt.flagged.length}</dd>
            </div>
            <div>
              <dt>Unanswered</dt>
              <dd>{unansweredCount}</dd>
            </div>
          </dl>
          <div className="score-actions">
            {isBank && moduleId && (
              <>
                <a className="btn btn-primary" href={`#/course/${moduleId}/bank`}>
                  <RotateCcw size={16} aria-hidden /> {attempt.mode === 'bank-test' ? 'Retake from the bank' : 'More bank practice'}
                </a>
                <a className="btn btn-secondary" href={`#/course/${moduleId}/lessons`}>
                  <GraduationCap size={16} aria-hidden /> Back to lessons
                </a>
              </>
            )}
            {attempt.mockId && !isBank && (
              <>
                <a className="btn btn-primary" href={`#/${attempt.mode === 'practice' ? 'practice' : 'exam'}/${attempt.mockId}`}>
                  <RotateCcw size={16} aria-hidden /> Retake
                </a>
                {attempt.mode === 'exam' && (
                  <a className="btn btn-secondary" href={`#/practice/${attempt.mockId}`}>
                    <BookOpen size={16} aria-hidden /> Practice this mock
                  </a>
                )}
              </>
            )}
            {currentContent && weakDomains.length > 0 && !isBank && (
              <a className="btn btn-secondary" href={`#/drill/${weakDomains.join(',')}`}>
                <Target size={16} aria-hidden /> Drill weakest domains
              </a>
            )}
            <a className="btn btn-ghost" href={isBank && moduleId ? `#/course/${moduleId}` : '#/home'}>
              <HomeIcon size={16} aria-hidden /> {isBank ? 'Module' : 'Home'}
            </a>
          </div>
        </div>
      </section>

      {!currentContent && (
        <section className="panel" aria-label="Historical attempt">
          <div className="panel-head"><h2>Historical attempt</h2></div>
          <p className="muted">This attempt began before the balanced question revision. Its saved overall score is preserved. Start a fresh run for current category scores and answer review; rewritten questions cannot reliably reconstruct this attempt.</p>
        </section>
      )}
      {currentContent && <>
      <section className="panel" aria-labelledby="focus-h">
        <div className="panel-head">
          <h2 id="focus-h">By question focus</h2>
          <span className="muted small">Accuracy on this attempt · not an exam pass prediction</span>
        </div>
        <DomainBars rows={focusRows.filter((r) => r.total > 0)} target={passLine} />
        {focusRows.some((r) => r.total === 0) && <p className="muted small">No questions from {focusRows.filter((r) => r.total === 0).map((r) => r.label).join(', ')} in this attempt.</p>}
      </section>
      <div className="two-col">
        {isBank ? (
          <section className="panel" aria-labelledby="dom-h">
            <div className="panel-head">
              <h2 id="dom-h">By subtopic</h2>
              <span className="muted small">Weakest first · {subtopicRows.length} subtopics</span>
            </div>
            <DomainBars rows={subtopicRows} target={passLine} />
          </section>
        ) : (
          <section className="panel" aria-labelledby="dom-h">
            <div className="panel-head">
              <h2 id="dom-h">By domain</h2>
              <span className="muted small">Weakest first · % = blueprint weight</span>
            </div>
            <DomainBars rows={domainRows} target={passLine} />
          </section>
        )}
        <section className="panel" aria-labelledby="sub-h">
          <div className="panel-head">
            <h2 id="sub-h">Weakest subtopics</h2>
            <span className="muted small">Where you lost points</span>
          </div>
          {weakSubs.length === 0 ? (
            <div className="empty">
              <CheckCircle2 size={22} aria-hidden />
              <p>No misses — every subtopic answered correctly.</p>
            </div>
          ) : (
            <ul className="weak-list">
              {weakSubs.map((t) => (
                <li key={t.id}>
                  <span className="chip chip-quiet">{t.id}</span>
                  <span className="weak-text">{catalog.subtopics[t.id] ?? t.id}</span>
                  <span className="weak-score">
                    {t.correct}/{t.total}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section className="panel review" aria-labelledby="rev-h">
        <div className="panel-head review-head">
          <h2 id="rev-h">Review answers</h2>
          <div className="review-controls">
            <div className="segmented" role="tablist" aria-label="Filter questions">
              {(
                [
                  ['all', `All ${questions.length}`],
                  ['incorrect', `Incorrect ${incorrectCount}`],
                  ['flagged', `Flagged ${attempt.flagged.length}`],
                  ...(unansweredCount ? ([['unanswered', `Unanswered ${unansweredCount}`]] as const) : []),
                ] as [Filter, string][]
              ).map(([k, label]) => (
                <button key={k} type="button" role="tab" aria-selected={filter === k} className={filter === k ? 'on' : ''} onClick={() => setFilter(k)}>
                  {label}
                </button>
              ))}
            </div>
            {dTally.size > 1 && (
            <label className="select">
              <span className="sr-only">Domain</span>
              <select value={domainFilter} onChange={(e) => setDomainFilter(e.target.value)}>
                <option value="">All domains</option>
                {catalog.domains
                  .filter((d) => dTally.has(d.id))
                  .map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.id} · {d.name}
                    </option>
                  ))}
              </select>
              <ChevronDown size={16} aria-hidden />
            </label>
            )}
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => setOpenIds(allOpen ? new Set() : new Set(filtered.map(({ q }) => q.id)))}
            >
              {allOpen ? 'Collapse all' : 'Expand all'}
            </button>
          </div>
        </div>

        {filtered.length === 0 ? (
          <div className="empty">
            <Flag size={22} aria-hidden />
            <p>No questions match this filter.</p>
          </div>
        ) : (
          <ol className="review-list">
            {filtered.map(({ q, i }) => {
              const given = attempt.answers[q.id] ?? []
              const ok = isCorrect(q, given)
              const open = openIds.has(q.id)
              const firstLine = q.stem.split('\n')[0]
              return (
                <li key={q.id} className={`review-item ${ok ? 'ok' : 'bad'} ${open ? 'open' : ''}`}>
                  <button type="button" className="review-summary" onClick={() => toggle(q.id)} aria-expanded={open}>
                    <span className="review-status" aria-label={ok ? 'Correct' : 'Incorrect'}>
                      {ok ? <CheckCircle2 size={18} /> : <XCircle size={18} />}
                    </span>
                    <span className="review-num">Q{i + 1}</span>
                    <span className="review-stem">
                      <Inline text={firstLine.length > 180 ? firstLine.slice(0, 177) + '…' : firstLine} />
                    </span>
                    <span className="review-tags">
                      {flaggedSet.has(q.id) && <Flag size={14} className="flag-ic" aria-label="Flagged" />}
                      <span className="chip chip-quiet">{isBank ? q.subtopic : q.domain}</span>
                      <span className={`ans-tag ${ok ? 'ok' : 'bad'}`}>
                        {given.length ? given.join(',') : '—'}
                        {!ok && <> → {q.answer.join(',')}</>}
                      </span>
                    </span>
                    <ChevronDown size={18} className="chev" aria-hidden />
                  </button>
                  {open && (
                    <motion.div className="review-detail" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.15 }}>
                      <Markdown source={q.stem} className="stem stem-sm" />
                      <ul className="review-options">
                        {q.options.map((o) => {
                          const sel = given.includes(o.key)
                          const key = q.answer.includes(o.key)
                          return (
                            <li key={o.key} className={key ? 'is-key' : sel ? 'is-wrong' : ''}>
                              <span className="opt-key sm">{o.key}</span>
                              <div>
                                <p>
                                  <Inline text={o.text} />
                                  {sel && <span className="your-pick">your answer</span>}
                                  {key && <span className="key-pick">key</span>}
                                </p>
                                {q.distractors[o.key] && (
                                  <p className="opt-note">
                                    <Inline text={q.distractors[o.key]} />
                                  </p>
                                )}
                              </div>
                            </li>
                          )
                        })}
                      </ul>
                      <div className="explain neutral">
                        <div className="explain-head">
                          <strong>Explanation</strong>
                          <span className="muted">
                            {q.subtopic} · {catalog.subtopics[q.subtopic]}
                          </span>
                        </div>
                        <Markdown source={q.explanation} />
                      </div>
                    </motion.div>
                  )}
                </li>
              )
            })}
          </ol>
        )}
      </section>

      </>}
      <p className="muted small center">
        <Clock3 size={13} aria-hidden /> Finished {new Date(attempt.finishedAt).toLocaleString()}
      </p>
    </div>
  )
}
