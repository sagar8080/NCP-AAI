import { useCallback, useEffect, useMemo, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { ChevronDown, Layers, Play, RotateCcw, Shuffle, Sparkles, Trophy, X } from 'lucide-react'
import type { Catalog, CourseModule, Flashcard } from '../../types'
import { loadCardStates, resetCardStates, saveCardState, type CardState } from '../../lib/storage'
import { MASTERED_BOX } from '../../lib/course'
import { formatDelay, isDue, nextState, type Grade } from '../../lib/srs'
import { shuffle } from '../../lib/scoring'
import { Markdown } from '../../components/Markdown'
import { Modal } from '../../components/Modal'

const SESSION_MAX = 20
const GRADES: { g: Grade; label: string; key: string }[] = [
  { g: 1, label: 'Again', key: '1' },
  { g: 2, label: 'Hard', key: '2' },
  { g: 3, label: 'Good', key: '3' },
  { g: 4, label: 'Easy', key: '4' },
]

interface SessionState {
  kind: 'due' | 'cram'
  queue: string[]
  pos: number
  flipped: boolean
  counts: Record<Grade, number>
  seen: string[]
}

export function FlashcardsTab({ catalog, module, onProgress }: { catalog: Catalog; module: CourseModule; onProgress: () => void }) {
  const [states, setStates] = useState<Record<string, CardState>>(loadCardStates)
  const [subtopic, setSubtopic] = useState('')
  const [tag, setTag] = useState('')
  const [session, setSession] = useState<SessionState | null>(null)
  const [confirmReset, setConfirmReset] = useState(false)
  const cards = module.flashcards
  const byId = useMemo(() => new Map(cards.map((c) => [c.id, c])), [cards])

  const tags = useMemo(() => {
    const m = new Map<string, number>()
    for (const c of cards) for (const t of c.tags) m.set(t, (m.get(t) ?? 0) + 1)
    return [...m.entries()].sort((a, b) => b[1] - a[1])
  }, [cards])
  const subtopics = useMemo(() => {
    const m = new Map<string, number>()
    for (const c of cards) m.set(c.subtopic, (m.get(c.subtopic) ?? 0) + 1)
    return [...m.entries()].sort((a, b) => a[0].localeCompare(b[0], undefined, { numeric: true }))
  }, [cards])

  const filtered = cards.filter((c) => (!subtopic || c.subtopic === subtopic) && (!tag || c.tags.includes(tag)))
  const now = Date.now()
  const due = filtered.filter((c) => isDue(states[c.id], now))
  const dueReviews = due.filter((c) => states[c.id]).sort((a, b) => states[a.id].due - states[b.id].due)
  const dueNew = due.filter((c) => !states[c.id])
  const boxes = [0, 1, 2, 3, 4, 5].map((b) => filtered.filter((c) => (states[c.id]?.box ?? 0) === b).length)
  const mastered = filtered.filter((c) => (states[c.id]?.box ?? 0) >= MASTERED_BOX).length
  const moduleMastered = cards.filter((c) => (states[c.id]?.box ?? 0) >= MASTERED_BOX).length

  const start = (kind: 'due' | 'cram') => {
    const ids = kind === 'due' ? [...dueReviews, ...dueNew].slice(0, SESSION_MAX).map((c) => c.id) : shuffle(filtered).map((c) => c.id)
    if (!ids.length) return
    setSession({ kind, queue: ids, pos: 0, flipped: false, counts: { 1: 0, 2: 0, 3: 0, 4: 0 }, seen: [] })
  }

  const current = session && session.pos < session.queue.length ? byId.get(session.queue[session.pos]) : undefined

  const flip = useCallback(() => setSession((s) => (s ? { ...s, flipped: !s.flipped } : s)), [])
  const grade = useCallback(
    (g: Grade) => {
      if (!session || !current || !session.flipped) return
      const st = nextState(states[current.id], g)
      saveCardState(current.id, st)
      setStates((m) => ({ ...m, [current.id]: st }))
      setSession({
        ...session,
        pos: session.pos + 1,
        flipped: false,
        queue: g === 1 ? [...session.queue, current.id] : session.queue,
        counts: { ...session.counts, [g]: session.counts[g] + 1 },
        seen: session.seen.includes(current.id) ? session.seen : [...session.seen, current.id],
      })
      onProgress()
    },
    [session, current, states, onProgress],
  )

  useEffect(() => {
    if (!session) return
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return
      if ((e.target as HTMLElement).closest('input, textarea, select')) return
      if (!current) return
      if (e.key === ' ' || (e.key === 'Enter' && !session.flipped)) {
        if ((e.target as HTMLElement).closest('button') && e.key === 'Enter') return
        e.preventDefault()
        flip()
      } else if (/^[1-4]$/.test(e.key) && session.flipped) {
        e.preventDefault()
        grade(Number(e.key) as Grade)
      } else if (e.key === 'Escape') setSession(null)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [session, current, flip, grade])

  // ── Session running ──
  if (session && current) {
    const st = states[current.id]
    const total = session.queue.length
    return (
      <div className="fc-session">
        <div className="fc-session-bar">
          <span className="muted small">
            {session.kind === 'due' ? 'Review' : 'Cram'} · card {session.pos + 1} of {total}
            {subtopic || tag ? ` · ${[subtopic, tag].filter(Boolean).join(' · ')}` : ''}
          </span>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setSession(null)}>
            <X size={15} aria-hidden /> End session
          </button>
        </div>
        <div className="fc-progress" aria-hidden>
          <div style={{ width: `${(100 * session.pos) / total}%` }} />
        </div>
        <AnimatePresence mode="wait">
          <motion.div
            key={`${current.id}-${session.pos}-${session.flipped}`}
            className={`flashcard ${session.flipped ? 'is-back' : 'is-front'}`}
            initial={{ opacity: 0, rotateX: session.flipped ? -8 : 0, y: session.flipped ? 0 : 8 }}
            animate={{ opacity: 1, rotateX: 0, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.18 }}
            onClick={() => !session.flipped && flip()}
            role={session.flipped ? undefined : 'button'}
            tabIndex={session.flipped ? undefined : 0}
            aria-label={session.flipped ? undefined : 'Show answer'}
          >
            <div className="fc-meta">
              <span className="chip chip-quiet" title={catalog.subtopics[current.subtopic]}>
                {current.subtopic}
              </span>
              {current.tags.map((t) => (
                <span key={t} className={`fc-tag tag-${t}`}>
                  {t}
                </span>
              ))}
              <span className="fc-box">{st ? `Box ${st.box}` : 'New'}</span>
            </div>
            <div className="fc-front">
              <Markdown source={current.front} className={session.flipped ? 'fc-q small-q' : 'fc-q'} />
            </div>
            {session.flipped ? (
              <div className="fc-back">
                <span className="fc-label">Answer</span>
                <Markdown source={current.back} className="fc-a" />
              </div>
            ) : (
              <p className="fc-hint">
                Click or press <kbd>Space</kbd> to flip
              </p>
            )}
          </motion.div>
        </AnimatePresence>
        {session.flipped ? (
          <div className="grade-row" role="group" aria-label="How well did you know it?">
            {GRADES.map(({ g, label, key }) => (
              <button key={g} type="button" className={`grade-btn g${g}`} onClick={() => grade(g)}>
                <strong>{label}</strong>
                <span>
                  <kbd>{key}</kbd> {formatDelay(nextState(st, g).due - Date.now())}
                </span>
              </button>
            ))}
          </div>
        ) : (
          <div className="grade-row single">
            <button type="button" className="btn btn-primary btn-lg" onClick={flip}>
              Show answer
            </button>
          </div>
        )}
      </div>
    )
  }

  // ── Session summary ──
  if (session && !current) {
    const reviewed = session.counts[1] + session.counts[2] + session.counts[3] + session.counts[4]
    const nowMastered = session.seen.filter((id) => (states[id]?.box ?? 0) >= MASTERED_BOX).length
    return (
      <div className="panel fc-summary">
        <Trophy size={30} aria-hidden className="fc-trophy" />
        <h2>Session complete</h2>
        <p className="muted">
          {reviewed} reviews of {session.seen.length} cards · {nowMastered} of them now mastered (box ≥ {MASTERED_BOX}).
        </p>
        <dl className="fc-summary-grid">
          {GRADES.map(({ g, label }) => (
            <div key={g} className={`g${g}`}>
              <dt>{label}</dt>
              <dd>{session.counts[g]}</dd>
            </div>
          ))}
        </dl>
        <p className="muted small">
          Module: {moduleMastered}/{cards.length} mastered · {cards.filter((c) => isDue(states[c.id])).length} due now
        </p>
        <div className="fc-summary-actions">
          <button type="button" className="btn btn-primary" onClick={() => setSession(null)}>
            <Layers size={16} aria-hidden /> Back to deck
          </button>
          {due.length > 0 && (
            <button type="button" className="btn btn-secondary" onClick={() => start('due')}>
              <Play size={16} aria-hidden /> Next {Math.min(SESSION_MAX, due.length)} due
            </button>
          )}
        </div>
      </div>
    )
  }

  // ── Deck overview ──
  const BOX_LABEL = ['New', 'Box 1', 'Box 2', 'Box 3', 'Box 4', 'Box 5']
  return (
    <div className="fc-deck">
      <section className="panel fc-overview">
        <div className="fc-stats">
          <div>
            <strong>{due.length}</strong>
            <span>due now</span>
          </div>
          <div>
            <strong>{dueNew.length}</strong>
            <span>new</span>
          </div>
          <div className="accent">
            <strong>
              {mastered}/{filtered.length}
            </strong>
            <span>mastered</span>
          </div>
        </div>
        <div className="box-bar" role="img" aria-label={BOX_LABEL.map((l, i) => `${l}: ${boxes[i]}`).join(', ')}>
          {boxes.map((n, i) =>
            n ? <span key={i} className={`bb bb${i}`} style={{ flexGrow: n }} title={`${BOX_LABEL[i]}: ${n}`} /> : null,
          )}
        </div>
        <ul className="box-legend">
          {BOX_LABEL.map((l, i) => (
            <li key={l}>
              <span className={`bb-dot bb${i}`} /> {l} <strong>{boxes[i]}</strong>
            </li>
          ))}
        </ul>
        <div className="fc-filters">
          <label className="select">
            <span className="sr-only">Subtopic</span>
            <select value={subtopic} onChange={(e) => setSubtopic(e.target.value)}>
              <option value="">All subtopics ({cards.length})</option>
              {subtopics.map(([s, n]) => (
                <option key={s} value={s}>
                  {s} · {(catalog.subtopics[s] ?? '').slice(0, 48)}
                  {(catalog.subtopics[s] ?? '').length > 48 ? '…' : ''} ({n})
                </option>
              ))}
            </select>
            <ChevronDown size={16} aria-hidden />
          </label>
          <div className="tag-chips" role="group" aria-label="Filter by tag">
            <button type="button" className={`tag-chip ${tag === '' ? 'on' : ''}`} onClick={() => setTag('')} aria-pressed={tag === ''}>
              All tags
            </button>
            {tags.map(([t, n]) => (
              <button key={t} type="button" className={`tag-chip ${tag === t ? 'on' : ''}`} onClick={() => setTag(tag === t ? '' : t)} aria-pressed={tag === t}>
                {t} <span>{n}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="fc-actions">
          <button type="button" className="btn btn-primary btn-lg" disabled={!due.length} onClick={() => start('due')}>
            <Play size={17} aria-hidden /> {due.length ? `Study ${Math.min(SESSION_MAX, due.length)} due card${due.length === 1 ? '' : 's'}` : 'Nothing due'}
          </button>
          <button type="button" className="btn btn-secondary btn-lg" disabled={!filtered.length} onClick={() => start('cram')}>
            <Shuffle size={17} aria-hidden /> Cram all {filtered.length}
          </button>
        </div>
        <p className="muted small fc-help">
          <Sparkles size={13} aria-hidden /> Leitner boxes: <strong>Again</strong> sends a card back to box 1, <strong>Good</strong> moves it up one box,{' '}
          <strong>Easy</strong> skips one. Box 4+ counts as mastered. Keys: <kbd>Space</kbd> flip · <kbd>1</kbd>–<kbd>4</kbd> grade · <kbd>Esc</kbd> end.
        </p>
      </section>

      <section className="panel">
        <div className="panel-head">
          <h2>Cards in this filter</h2>
          <button type="button" className="link-btn danger" onClick={() => setConfirmReset(true)}>
            <RotateCcw size={13} aria-hidden /> Reset progress
          </button>
        </div>
        <ul className="card-list">
          {filtered.map((c) => (
            <CardRow key={c.id} c={c} st={states[c.id]} />
          ))}
        </ul>
      </section>

      <Modal
        open={confirmReset}
        title="Reset flashcard progress?"
        tone="danger"
        onClose={() => setConfirmReset(false)}
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setConfirmReset(false)} data-autofocus>
              Cancel
            </button>
            <button
              type="button"
              className="btn btn-danger"
              onClick={() => {
                resetCardStates(filtered.map((c) => c.id))
                setStates(loadCardStates())
                setConfirmReset(false)
                onProgress()
              }}
            >
              <RotateCcw size={15} aria-hidden /> Reset {filtered.length} cards
            </button>
          </>
        }
      >
        <p>The Leitner boxes for the {filtered.length} cards in the current filter go back to “new”.</p>
      </Modal>
    </div>
  )
}

function CardRow({ c, st }: { c: Flashcard; st?: CardState }) {
  return (
    <li className="card-row">
      <span className={`fc-box sm ${st ? `b${st.box}` : ''}`}>{st ? `B${st.box}` : 'New'}</span>
      <span className="card-row-text">
        <Markdown source={c.front} className="card-row-q" />
      </span>
      <span className="chip chip-quiet">{c.subtopic}</span>
    </li>
  )
}
