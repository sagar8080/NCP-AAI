import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  Clock,
  Flag,
  Grid3x3,
  Keyboard,
  LogOut,
  Send,
  Timer,
  X,
  XCircle,
} from 'lucide-react'
import type { Catalog, Mock, Mode, Question, Session } from '../types'
import { BrandMark } from '../components/Brand'
import { Inline, Markdown } from '../components/Markdown'
import { Modal } from '../components/Modal'
import { ThemeToggle } from '../components/ThemeToggle'
import { navigate } from '../lib/router'
import { formatClock, isAnswered, isCorrect } from '../lib/scoring'
import { finishSession, getOrCreateMockSession } from '../lib/session'
import { CONTENT_REVISION } from '../lib/contentRevision'
import { focusLabel } from '../lib/scoring'
import { loadSession, recordQStats, saveSession, sessionKey } from '../lib/storage'

interface Props {
  catalog: Catalog
  qIndex: Map<string, Question>
  mode: Mode
  mock?: Mock
  /** bank / bank-test: course module id (D01…) */
  moduleId?: string
}

const NUM_WORD: Record<number, string> = { 2: 'two', 3: 'three', 4: 'four' }
const WARN_AT = [15, 5] // minutes

export function Runner({ catalog, qIndex, mode, mock, moduleId }: Props) {
  const [session, setSession] = useState<Session | null>(() =>
    mode === 'drill'
      ? loadSession('drill')
      : mode === 'bank' || mode === 'bank-test'
        ? loadSession(sessionKey(mode, moduleId))
        : getOrCreateMockSession(catalog, mode, mock!),
  )
  const [submitOpen, setSubmitOpen] = useState(false)
  const [navOpen, setNavOpen] = useState(false)
  const [toast, setToast] = useState<{ text: string; tone: 'warn' | 'danger' | 'info' } | null>(null)
  const [limitPulse, setLimitPulse] = useState(0)
  const finished = useRef(false)
  const timed = mode === 'exam' || mode === 'bank-test'
  const learn = !timed // practice, drill and bank practice give feedback
  const isBank = mode === 'bank' || mode === 'bank-test'
  const timeLimitMs = session?.timeLimitMs ?? catalog.exam.minutes * 60_000
  const exitTo = session?.exitTo ?? (mode === 'drill' ? 'drill' : isBank ? `course/${moduleId}/bank` : 'home')

  useEffect(() => {
    if (!session) navigate(isBank ? `course/${moduleId}/bank` : 'drill')
  }, [session, isBank, moduleId])

  // Autosave every change.
  useEffect(() => {
    if (session && !finished.current) saveSession(session)
  }, [session])

  const questions = useMemo(
    () => (session ? session.questionIds.map((id) => qIndex.get(id)).filter((q): q is Question => !!q) : []),
    [session?.questionIds, qIndex], // eslint-disable-line react-hooks/exhaustive-deps
  )

  const submit = useCallback(
    (auto = false) => {
      if (!session || finished.current) return
      finished.current = true
      const attempt = finishSession(session, qIndex, {
        autoSubmitted: auto,
        timeLimitMs: timed ? timeLimitMs : undefined,
      })
      navigate(`results/${attempt.id}`)
    },
    [session, qIndex, timed, timeLimitMs],
  )

  // Clock: elapsed for all modes, countdown for exam. Runs while the page is open.
  useEffect(() => {
    let last = Date.now()
    const t = window.setInterval(() => {
      const now = Date.now()
      const dt = now - last
      last = now
      setSession((s) =>
        s
          ? {
              ...s,
              elapsedMs: s.elapsedMs + dt,
              remainingMs: s.remainingMs != null ? Math.max(0, s.remainingMs - dt) : undefined,
            }
          : s,
      )
    }, 1000)
    return () => window.clearInterval(t)
  }, [])

  const currentIdx = session?.current
  useEffect(() => {
    if (window.scrollY > 0) window.scrollTo({ top: 0 })
  }, [currentIdx])

  const remaining = session?.remainingMs
  useEffect(() => {
    if (!timed || remaining == null || !session) return
    if (remaining <= 0) {
      submit(true)
      return
    }
    const due = WARN_AT.filter((m) => remaining <= m * 60_000 && !(session.warned ?? []).includes(m))
    if (due.length) {
      const m = Math.min(...due)
      setToast({
        text: m <= 5 ? `5 minutes left — the exam submits automatically at 00:00.` : `15 minutes remaining.`,
        tone: m <= 5 ? 'danger' : 'warn',
      })
      setSession((s) => (s ? { ...s, warned: [...(s.warned ?? []), ...due] } : s))
    }
  }, [remaining, timed, session, submit])

  useEffect(() => {
    if (!toast) return
    const t = window.setTimeout(() => setToast(null), 7000)
    return () => window.clearTimeout(t)
  }, [toast])

  const q = session ? questions[Math.min(session.current, questions.length - 1)] : undefined
  const given = (q && session?.answers[q.id]) || []
  const need = q ? q.choose || q.answer.length : 1
  const checked = !!(q && session?.checked.includes(q.id))
  const flagged = !!(q && session?.flagged.includes(q.id))

  const update = (fn: (s: Session) => Session) => setSession((s) => (s ? fn(s) : s))

  const go = useCallback(
    (i: number) => {
      setSession((s) => (s ? { ...s, current: Math.max(0, Math.min(questions.length - 1, i)) } : s))
      setNavOpen(false)
    },
    [questions.length],
  )

  const select = useCallback(
    (key: string) => {
      if (!q || checked) return
      if (!q.options.some((o) => o.key === key)) return
      const cur = session?.answers[q.id] ?? []
      let next: string[]
      if (need <= 1) next = [key]
      else if (cur.includes(key)) next = cur.filter((k) => k !== key)
      else if (cur.length >= need) {
        setLimitPulse((n) => n + 1)
        return
      } else next = [...cur, key].sort()
      update((s) => ({ ...s, answers: { ...s.answers, [q.id]: next } }))
    },
    [q, checked, need, session?.answers],
  )

  const toggleFlag = useCallback(() => {
    if (!q) return
    update((s) => ({
      ...s,
      flagged: s.flagged.includes(q.id) ? s.flagged.filter((id) => id !== q.id) : [...s.flagged, q.id],
    }))
  }, [q])

  const check = useCallback(() => {
    if (!q || !learn || checked || !isAnswered(q, given)) return
    update((s) => ({ ...s, checked: [...s.checked, q.id] }))
    if (mode === 'bank') recordQStats([{ id: q.id, ok: isCorrect(q, given) }])
  }, [q, learn, checked, given, mode])

  // Keyboard shortcuts.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (submitOpen || e.metaKey || e.ctrlKey || e.altKey) return
      const target = e.target as HTMLElement
      if (target.closest('input, textarea, select, [contenteditable="true"]')) return
      if (!q || !session) return
      const k = e.key
      if (/^[1-9]$/.test(k)) {
        const opt = q.options[Number(k) - 1]
        if (opt) {
          e.preventDefault()
          select(opt.key)
        }
      } else if (/^[a-hA-H]$/.test(k) && k.toLowerCase() !== 'f') {
        const key = k.toUpperCase()
        if (q.options.some((o) => o.key === key)) {
          e.preventDefault()
          select(key)
        }
      } else if (k === 'f' || k === 'F') {
        e.preventDefault()
        toggleFlag()
      } else if (k === 'ArrowRight') {
        e.preventDefault()
        go(session.current + 1)
      } else if (k === 'ArrowLeft') {
        e.preventDefault()
        go(session.current - 1)
      } else if (k === 'Enter' && learn && (!target.closest('button, a') || target.closest('.option'))) {
        e.preventDefault()
        if (!checked) check()
        else go(session.current + 1)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [q, session, submitOpen, select, toggleFlag, go, check, learn, checked])

  if (!session || !q) return null

  const answeredCount = questions.filter((x) => isAnswered(x, session.answers[x.id])).length
  const unanswered = questions.map((x, i) => ({ x, i })).filter(({ x }) => !isAnswered(x, session.answers[x.id]))
  const flaggedList = questions.map((x, i) => ({ x, i })).filter(({ x }) => session.flagged.includes(x.id))
  const checkedCorrect = questions.filter((x) => session.checked.includes(x.id) && isCorrect(x, session.answers[x.id])).length
  const isLast = session.current === questions.length - 1
  const remainingMs = session.remainingMs ?? 0
  const clockTone = !timed ? '' : remainingMs <= 5 * 60_000 ? 'danger' : remainingMs <= 15 * 60_000 ? 'warn' : ''
  const modeLabel = { exam: 'Exam mode', practice: 'Practice mode', drill: 'Domain drill', bank: 'Question bank · practice', 'bank-test': 'Timed bank test' }[mode]
  const barTitle = mode === 'drill' ? 'Domain drill' : isBank ? session.title.replace(/ · [^·]+$/, '') : session.title
  const subtopicText = catalog.subtopics[q.subtopic]
  const domain = catalog.domains.find((d) => d.id === q.domain)

  return (
    <div className={`runner mode-${mode}`}>
      <header className="runner-bar">
        <div className="runner-bar-inner">
          <div className="runner-title">
            <BrandMark size={26} />
            <div className="runner-title-text">
              <strong>{barTitle}</strong>
              <span>{mode === 'drill' ? `${session.title.replace(/^Domain drill · /, '')} · practice` : modeLabel}</span>
            </div>
          </div>
          <div className="runner-actions">
            {timed ? (
              <div className={`clock ${clockTone}`} role="timer" aria-live="off" aria-label={`Time remaining ${formatClock(remainingMs)}`}>
                <Timer size={16} aria-hidden />
                <span>{formatClock(remainingMs)}</span>
              </div>
            ) : (
              <div className="clock subtle" title="Time spent (untimed)">
                <Clock size={16} aria-hidden />
                <span>{formatClock(session.elapsedMs)}</span>
              </div>
            )}
            <button type="button" className="icon-btn nav-toggle" onClick={() => setNavOpen(true)} aria-label="Open question navigator">
              <Grid3x3 size={18} aria-hidden />
            </button>
            <span className="hide-sm">
              <ThemeToggle />
            </span>
            <button type="button" className="btn btn-ghost btn-sm hide-sm" onClick={() => navigate(exitTo)} title="Progress is saved — resume any time">
              <LogOut size={16} aria-hidden /> Save &amp; exit
            </button>
            <button type="button" className="icon-btn show-sm" onClick={() => navigate(exitTo)} aria-label="Save and exit">
              <LogOut size={18} aria-hidden />
            </button>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => setSubmitOpen(true)}>
              <Send size={15} aria-hidden /> {timed ? 'Submit' : 'Finish'}
            </button>
          </div>
        </div>
        <div className="runner-progress" aria-hidden>
          <div style={{ width: `${(100 * answeredCount) / questions.length}%` }} />
        </div>
      </header>

      <div className="runner-body">
        <main className="q-col">
          {session.contentRevision !== CONTENT_REVISION && (
            <div className="panel" role="status">
              <p>This saved session predates the balanced question revision. Its answers are preserved, but the questions have changed. Start a fresh run from the practice page for a comparable score.</p>
              <a className="btn btn-secondary" href={`#/${exitTo}`}>Return to practice</a>
            </div>
          )}
          <AnimatePresence>
            {toast && (
              <motion.div
                className={`toast toast-${toast.tone}`}
                role="alert"
                initial={{ opacity: 0, y: -8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
              >
                <AlertTriangle size={18} aria-hidden />
                <span>{toast.text}</span>
                <button type="button" className="icon-btn" onClick={() => setToast(null)} aria-label="Dismiss">
                  <X size={16} aria-hidden />
                </button>
              </motion.div>
            )}
          </AnimatePresence>

          <motion.article
            key={q.id}
            className="q-card"
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18, ease: 'easeOut' }}
            aria-labelledby="q-heading"
          >
            <div className="q-head">
              <div className="q-meta">
                <h1 id="q-heading">
                  Question {session.current + 1}
                  <span className="muted"> of {questions.length}</span>
                </h1>
                {learn && (
                  <span className="chip" title={domain?.name}>
                    {q.domain} · {domain?.name}
                  </span>
                )}
                {mode === 'bank' && (
                  <span className={`chip chip-quiet diff-${q.difficulty}`}>
                    Bank Q{q.number} · {q.difficulty}
                  </span>
                )}
                {mode === 'drill' && (
                  <span className="chip chip-quiet">
                    {catalog.mocks.find((m) => q.id.startsWith(m.id + '-'))?.title ?? 'Mock'} · Q{q.number}
                  </span>
                )}
              </div>
              <button
                type="button"
                className={`btn btn-sm flag-btn ${flagged ? 'on' : ''}`}
                onClick={toggleFlag}
                aria-pressed={flagged}
                title="Flag for review (F)"
              >
                <Flag size={15} aria-hidden fill={flagged ? 'currentColor' : 'none'} /> {flagged ? 'Flagged' : 'Flag'}
              </button>
            </div>

            <Markdown source={q.stem} className="stem" />

            {need > 1 && (
              <motion.div
                key={limitPulse}
                className={`select-hint ${given.length === need ? 'done' : ''} ${limitPulse ? 'pulse' : ''}`}
                animate={limitPulse ? { x: [0, -5, 5, -3, 3, 0] } : undefined}
                transition={{ duration: 0.35 }}
                aria-live="polite"
              >
                <CheckCircle2 size={16} aria-hidden />
                <strong>Select {NUM_WORD[need] ?? need}.</strong>
                <span>
                  {given.length} of {need} selected
                  {given.length >= need && !checked ? ' — deselect one to change your choice' : ''}
                </span>
              </motion.div>
            )}

            <div className={`options ${need > 1 ? 'multi' : 'single'}`} role={need > 1 ? 'group' : 'radiogroup'} aria-label="Answer options">
              {q.options.map((o, idx) => {
                const sel = given.includes(o.key)
                const isKey = q.answer.includes(o.key)
                let state = sel ? 'selected' : ''
                if (checked) state = isKey ? (sel || need <= 1 ? 'correct' : 'missed') : sel ? 'wrong' : 'dim'
                const note = checked ? q.distractors[o.key] : undefined
                return (
                  <button
                    key={o.key}
                    type="button"
                    className={`option ${state}`}
                    role={need > 1 ? 'checkbox' : 'radio'}
                    aria-checked={sel}
                    disabled={checked}
                    onClick={() => select(o.key)}
                  >
                    <span className="opt-key" aria-hidden>
                      {checked && isKey ? <Check size={15} strokeWidth={3} /> : checked && sel ? <X size={15} strokeWidth={3} /> : o.key}
                    </span>
                    <span className="opt-body">
                      <span className="opt-text">
                        <span className="sr-only">{o.key}. </span>
                        <Inline text={o.text} />
                      </span>
                      {note && (
                        <span className="opt-note">
                          <Inline text={note} />
                        </span>
                      )}
                      {checked && isKey && !sel && need > 1 && <span className="opt-note">You missed this one — it is part of the key.</span>}
                    </span>
                    <span className="opt-num" aria-hidden>
                      {idx + 1}
                    </span>
                  </button>
                )
              })}
            </div>

            {checked && (
              <motion.section
                className={`explain ${isCorrect(q, given) ? 'ok' : 'bad'}`}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.2 }}
                aria-live="polite"
              >
                <div className="explain-head">
                  {isCorrect(q, given) ? <CheckCircle2 size={20} aria-hidden /> : <XCircle size={20} aria-hidden />}
                  <strong>{isCorrect(q, given) ? 'Correct' : 'Incorrect'}</strong>
                  <span className="muted">
                    Key: {q.answer.join(', ')}
                    {!isCorrect(q, given) && ` · You chose ${given.join(', ') || '—'}`}
                  </span>
                </div>
                <Markdown source={q.explanation} />
                <p className="muted small">{focusLabel(q.focus)} · Official objective {q.objective}</p>
                <p className="subtopic-line">
                  <span className="chip chip-quiet">{q.subtopic}</span> {subtopicText}
                </p>
              </motion.section>
            )}
          </motion.article>

          <div className="q-footer">
            <button type="button" className="btn btn-ghost" onClick={() => go(session.current - 1)} disabled={session.current === 0}>
              <ArrowLeft size={16} aria-hidden /> <span>Previous</span>
            </button>
            <div className="q-footer-mid">
              {learn && !checked && (
                <button type="button" className="btn btn-primary" onClick={check} disabled={!isAnswered(q, given)} title="Check answer (Enter)">
                  <Check size={16} aria-hidden /> Check
                </button>
              )}
            </div>
            {isLast ? (
              <button type="button" className={`btn ${learn && !checked ? 'btn-ghost' : 'btn-primary'}`} onClick={() => setSubmitOpen(true)}>
                <span>{timed ? 'Review & submit' : 'Finish'}</span> <Send size={16} aria-hidden />
              </button>
            ) : (
              <button type="button" className={`btn ${learn && !checked ? 'btn-ghost' : 'btn-secondary'}`} onClick={() => go(session.current + 1)}>
                <span>Next</span> <ArrowRight size={16} aria-hidden />
              </button>
            )}
          </div>
          <p className="kbd-hint hide-sm">
            <Keyboard size={14} aria-hidden /> <kbd>1</kbd>–<kbd>{q.options.length}</kbd> or <kbd>A</kbd>–<kbd>{q.options[q.options.length - 1].key}</kbd> select ·{' '}
            <kbd>←</kbd> <kbd>→</kbd> move · <kbd>F</kbd> flag{learn && <> · <kbd>Enter</kbd> check</>}
          </p>
        </main>

        {navOpen && <div className="drawer-backdrop" onClick={() => setNavOpen(false)} aria-hidden />}
        <aside className={`nav-panel ${navOpen ? 'open' : ''}`} aria-label="Question navigator">
          <div className="nav-panel-head">
            <h2>Questions</h2>
            <button type="button" className="icon-btn nav-close" onClick={() => setNavOpen(false)} aria-label="Close navigator">
              <X size={18} aria-hidden />
            </button>
          </div>
          <div className="nav-stats">
            <div>
              <strong>{answeredCount}</strong>
              <span>answered</span>
            </div>
            <div>
              <strong>{questions.length - answeredCount}</strong>
              <span>left</span>
            </div>
            <div>
              <strong>{session.flagged.length}</strong>
              <span>flagged</span>
            </div>
            {learn && (
              <div>
                <strong>
                  {checkedCorrect}/{session.checked.length}
                </strong>
                <span>correct</span>
              </div>
            )}
          </div>
          <ol className="nav-grid">
            {questions.map((x, i) => {
              const ans = isAnswered(x, session.answers[x.id])
              const fl = session.flagged.includes(x.id)
              const ck = session.checked.includes(x.id)
              const cls = [
                'nav-cell',
                i === session.current && 'current',
                ans && 'answered',
                fl && 'flagged',
                ck && (isCorrect(x, session.answers[x.id]) ? 'right' : 'wrongc'),
              ]
                .filter(Boolean)
                .join(' ')
              return (
                <li key={x.id}>
                  <button
                    type="button"
                    className={cls}
                    onClick={() => go(i)}
                    aria-current={i === session.current ? 'step' : undefined}
                    aria-label={`Question ${i + 1}${ans ? ', answered' : ', unanswered'}${fl ? ', flagged' : ''}`}
                  >
                    {i + 1}
                  </button>
                </li>
              )
            })}
          </ol>
          <ul className="legend">
            <li>
              <span className="nav-cell sample current" /> Current
            </li>
            <li>
              <span className="nav-cell sample answered" /> Answered
            </li>
            <li>
              <span className="nav-cell sample" /> Unanswered
            </li>
            <li>
              <span className="nav-cell sample flagged" /> Flagged
            </li>
            {learn && (
              <>
                <li>
                  <span className="nav-cell sample right" /> Correct
                </li>
                <li>
                  <span className="nav-cell sample wrongc" /> Incorrect
                </li>
              </>
            )}
          </ul>
          <button type="button" className="btn btn-primary btn-block" onClick={() => setSubmitOpen(true)}>
            <Send size={15} aria-hidden /> {timed ? 'Review & submit' : 'Finish session'}
          </button>
        </aside>
      </div>

      <Modal
        open={submitOpen}
        title={timed ? 'Submit exam?' : 'Finish this session?'}
        onClose={() => setSubmitOpen(false)}
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setSubmitOpen(false)} data-autofocus>
              Keep working
            </button>
            <button type="button" className="btn btn-primary" onClick={() => submit(false)}>
              <Send size={15} aria-hidden /> {timed ? 'Submit exam' : 'Finish & see results'}
            </button>
          </>
        }
      >
        <div className="submit-stats">
          <div>
            <strong>{answeredCount}</strong>
            <span>Answered</span>
          </div>
          <div className={unanswered.length ? 'warn' : ''}>
            <strong>{unanswered.length}</strong>
            <span>Unanswered</span>
          </div>
          <div className={flaggedList.length ? 'flag' : ''}>
            <strong>{flaggedList.length}</strong>
            <span>Flagged</span>
          </div>
          {timed && (
            <div>
              <strong>{formatClock(remainingMs)}</strong>
              <span>Time left</span>
            </div>
          )}
        </div>
        {unanswered.length > 0 && (
          <JumpList
            label="Unanswered"
            items={unanswered.map(({ i }) => i)}
            onJump={(i) => {
              setSubmitOpen(false)
              go(i)
            }}
          />
        )}
        {flaggedList.length > 0 && (
          <JumpList
            label="Flagged for review"
            items={flaggedList.map(({ i }) => i)}
            onJump={(i) => {
              setSubmitOpen(false)
              go(i)
            }}
          />
        )}
        <p className="muted small">
          {timed
            ? 'Unanswered questions are scored as incorrect. You can’t change answers after submitting.'
            : 'Unanswered questions count as incorrect in the results.'}
        </p>
      </Modal>
    </div>
  )
}

function JumpList({ label, items, onJump }: { label: string; items: number[]; onJump: (i: number) => void }) {
  return (
    <div className="jump-list">
      <span>{label}:</span>
      <div>
        {items.slice(0, 40).map((i) => (
          <button key={i} type="button" className="jump" onClick={() => onJump(i)}>
            {i + 1}
          </button>
        ))}
        {items.length > 40 && <span className="muted">+{items.length - 40} more</span>}
      </div>
    </div>
  )
}
