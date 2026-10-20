import { useMemo, useState } from 'react'
import { motion } from 'motion/react'
import {
  ArrowRight,
  BookOpen,
  CircleDollarSign,
  Clock3,
  FileQuestion,
  GraduationCap,
  BookOpenText,
  History,
  Play,
  RotateCcw,
  Target,
  Trophy,
  Trash2,
} from 'lucide-react'
import type { Attempt, Catalog, Question, Session } from '../types'
import { DomainBars } from '../components/DomainBars'
import { Meter, ProgressRing } from '../components/ProgressRing'
import { courseProgress, TAB_LABEL } from '../lib/course'
import { Modal } from '../components/Modal'
import { navigate } from '../lib/router'
import { domainTallies, formatClock, formatDuration, formatWhen, isAnswered, pct } from '../lib/scoring'
import { clearSession, loadAttempts, loadSession, sessionKey } from '../lib/storage'
import { CONTENT_REVISION } from '../lib/contentRevision'

interface Props {
  catalog: Catalog
  qIndex: Map<string, Question>
}

const MODE_LABEL = { exam: 'Exam', practice: 'Practice', drill: 'Drill', bank: 'Bank practice', 'bank-test': 'Bank test' } as const

export function Home({ catalog, qIndex }: Props) {
  const [version, setVersion] = useState(0)
  const [discard, setDiscard] = useState<Session | null>(null)
  const attempts = useMemo(() => loadAttempts(), [version]) // eslint-disable-line react-hooks/exhaustive-deps
  const sessions = useMemo(() => {
    const map: Record<string, Session | null> = {}
    for (const m of catalog.mocks) {
      map[sessionKey('exam', m.id)] = loadSession(sessionKey('exam', m.id))
      map[sessionKey('practice', m.id)] = loadSession(sessionKey('practice', m.id))
    }
    return map
  }, [catalog, version])
  const drillSession = useMemo(() => loadSession('drill'), [version])

  const tallies = useMemo(() => domainTallies(attempts.filter((a) => a.contentRevision === CONTENT_REVISION), qIndex), [attempts, qIndex])
  const totalAnswered = [...tallies.values()].reduce((n, t) => n + t.total, 0)
  const totalCorrect = [...tallies.values()].reduce((n, t) => n + t.correct, 0)
  const { exam } = catalog
  const totalQuestions = catalog.mocks.reduce((n, m) => n + m.questions.length, 0)

  return (
    <div className="home">
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">
            <GraduationCap size={16} aria-hidden /> NVIDIA-Certified Professional · Agentic AI
          </p>
          <h1>Rehearse the NCP-AAI exam under real conditions.</h1>
          <p className="lede">
            {catalog.mocks.length} full-length, blueprint-weighted mocks ({totalQuestions} scenario questions) with a 120-minute clock,
            flag-and-review navigation, and explanations for every distractor.
          </p>
          <div className="hero-cta">
            <a className="btn btn-primary btn-lg" href={`#/exam/${catalog.mocks[0]?.id}`}>
              <Play size={17} aria-hidden /> Start {catalog.mocks[0]?.title}
            </a>
            <a className="btn btn-secondary btn-lg" href="#/drill">
              <Target size={17} aria-hidden /> Domain drill
            </a>
          </div>
        </div>
        <dl className="facts">
          <Fact icon={<FileQuestion size={18} />} label="Questions" value={exam.questionCountRange} note="multiple choice & multiple response" />
          <Fact icon={<Clock3 size={18} />} label="Time" value={`${exam.minutes} min`} note="≈1.8 min per question" />
          <Fact icon={<CircleDollarSign size={18} />} label="Exam fee" value={exam.price ?? '$200'} note="valid 2 years" />
          <Fact icon={<Target size={18} />} label="Target line" value={`${exam.passPct}%`} note="official pass score is unpublished" accent />
        </dl>
      </section>

      {catalog.course && <CoursePanel catalog={catalog} />}

      <section aria-labelledby="mocks-h">
        <div className="section-head">
          <h2 id="mocks-h">Mock exams</h2>
          <p className="muted">65 questions each across ten domains. Across the four mocks: 130 general and 130 NVIDIA implementation questions.</p>
        </div>
        <div className="mock-grid">
          {catalog.mocks.map((m, i) => {
            const mine = attempts.filter((a) => a.mockId === m.id)
            const examAttempts = mine.filter((a) => a.mode === 'exam' && a.contentRevision === CONTENT_REVISION)
            const best = examAttempts.length ? Math.max(...examAttempts.map((a) => pct(a))) : null
            const last = mine[0]
            const ex = sessions[sessionKey('exam', m.id)]
            const pr = sessions[sessionKey('practice', m.id)]
            return (
              <motion.article
                key={m.id}
                className="mock-card"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.04 * i, duration: 0.25 }}
              >
                <div className="mock-card-head">
                  <span className="mock-index">{String(i + 1).padStart(2, '0')}</span>
                  <div>
                    <h3>{m.title}</h3>
                    <p className="mock-theme">{m.theme}</p>
                  </div>
                </div>
                <dl className="mock-stats">
                  <div>
                    <dt>
                      <Trophy size={14} aria-hidden /> Best exam
                    </dt>
                    <dd className={best == null ? 'muted' : best >= exam.passPct ? 'pass' : 'fail'}>
                      {best == null ? '—' : `${Math.round(best)}%`}
                    </dd>
                  </div>
                  <div>
                    <dt>
                      <History size={14} aria-hidden /> Last attempt
                    </dt>
                    <dd>
                      {last ? (
                        <a href={`#/results/${last.id}`}>
                          {Math.round(pct(last))}% · {MODE_LABEL[last.mode]} · {formatWhen(last.finishedAt)}
                        </a>
                      ) : (
                        <span className="muted">Not attempted</span>
                      )}
                    </dd>
                  </div>
                </dl>
                {(ex || pr) && (
                  <div className="in-progress">
                    {ex && <ProgressLine s={ex} qIndex={qIndex} onDiscard={() => setDiscard(ex)} />}
                    {pr && <ProgressLine s={pr} qIndex={qIndex} onDiscard={() => setDiscard(pr)} />}
                  </div>
                )}
                <div className="mock-actions">
                  <a className="btn btn-primary" href={`#/exam/${m.id}`}>
                    {ex ? <RotateCcw size={16} aria-hidden /> : <Play size={16} aria-hidden />} {ex ? 'Resume exam' : 'Start exam'}
                  </a>
                  <a className="btn btn-secondary" href={`#/practice/${m.id}`}>
                    <BookOpen size={16} aria-hidden /> {pr ? 'Resume practice' : 'Practice mode'}
                  </a>
                </div>
              </motion.article>
            )
          })}
        </div>
        {drillSession && (
          <div className="drill-resume">
            <Target size={18} aria-hidden />
            <span>
              Drill in progress · {drillSession.questionIds.length} questions · {drillSession.checked.length} checked
            </span>
            <a className="btn btn-secondary btn-sm" href="#/drill/run">
              Resume drill <ArrowRight size={15} aria-hidden />
            </a>
          </div>
        )}
      </section>

      <div className="two-col">
        <section className="panel" aria-labelledby="bp-h">
          <div className="panel-head">
            <h2 id="bp-h">Exam blueprint</h2>
            <span className="muted small">Weights from NVIDIA · 65 Q per mock</span>
          </div>
          <table className="blueprint">
            <thead>
              <tr>
                <th scope="col">Domain</th>
                <th scope="col" className="num">
                  Weight
                </th>
                <th scope="col" className="num">
                  Q / mock
                </th>
              </tr>
            </thead>
            <tbody>
              {catalog.domains.map((d) => (
                <tr key={d.id}>
                  <td>
                    <span className="bp-id">{d.id}</span> {d.name}
                  </td>
                  <td className="num">
                    <span className="weight-cell">
                      <span className="weight-bar" style={{ width: `${(d.weight / 15) * 100}%` }} aria-hidden />
                      {d.weight}%
                    </span>
                  </td>
                  <td className="num">{d.perMock}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className="panel" aria-labelledby="ready-h">
          <div className="panel-head">
            <h2 id="ready-h">Domain readiness</h2>
            <span className="muted small">
              {totalAnswered ? `${Math.round((100 * totalCorrect) / totalAnswered)}% overall · ${totalAnswered} answers` : 'Current content revision only'}
            </span>
          </div>
          {totalAnswered === 0 ? (
            <div className="empty">
              <Target size={22} aria-hidden />
              <p>Finish an exam, practice session or drill to see accuracy per domain.</p>
            </div>
          ) : (
            <>
              <DomainBars
                rows={catalog.domains.map((d) => ({
                  id: d.id,
                  label: d.name,
                  correct: tallies.get(d.id)?.correct ?? 0,
                  total: tallies.get(d.id)?.total ?? 0,
                }))}
                target={exam.passPct}
              />
              <p className="legend-inline small muted">
                <span className="dot band-low" /> &lt;60% <span className="dot band-mid" /> 60–75% <span className="dot band-high" /> &gt;75% ·
                tick = {exam.passPct}% target
              </p>
            </>
          )}
        </section>
      </div>

      {attempts.length > 0 && (
        <section className="panel" aria-labelledby="hist-h">
          <div className="panel-head">
            <h2 id="hist-h">Attempt history</h2>
            <span className="muted small">{attempts.length} saved in this browser</span>
          </div>
          <ul className="history">
            {attempts.slice(0, 10).map((a) => (
              <HistoryRow key={a.id} a={a} pass={exam.passPct} />
            ))}
          </ul>
        </section>
      )}

      <Modal
        open={!!discard}
        title="Discard progress?"
        tone="danger"
        onClose={() => setDiscard(null)}
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setDiscard(null)} data-autofocus>
              Cancel
            </button>
            <button
              type="button"
              className="btn btn-danger"
              onClick={() => {
                if (discard) clearSession(discard.key)
                setDiscard(null)
                setVersion((v) => v + 1)
              }}
            >
              <Trash2 size={15} aria-hidden /> Discard
            </button>
          </>
        }
      >
        <p>
          Your in-progress {discard?.mode} session for <strong>{discard?.title}</strong> will be deleted. Completed attempts are not affected.
        </p>
      </Modal>
    </div>
  )
}

function Fact({ icon, label, value, note, accent }: { icon: React.ReactNode; label: string; value: string; note: string; accent?: boolean }) {
  return (
    <div className={`fact ${accent ? 'accent' : ''}`}>
      <dt>
        <span aria-hidden>{icon}</span> {label}
      </dt>
      <dd>
        <strong>{value}</strong>
        <span>{note}</span>
      </dd>
    </div>
  )
}

function ProgressLine({ s, qIndex, onDiscard }: { s: Session; qIndex: Map<string, Question>; onDiscard: () => void }) {
  const answered = s.questionIds.filter((id) => {
    const q = qIndex.get(id)
    return q && isAnswered(q, s.answers[id])
  }).length
  return (
    <div className="progress-line">
      <span className={`dot ${s.mode === 'exam' ? 'dot-accent' : 'dot-info'}`} aria-hidden />
      <span>
        {s.mode === 'exam' ? 'Exam' : 'Practice'} in progress · {answered}/{s.questionIds.length} answered
        {s.remainingMs != null && ` · ${formatClock(s.remainingMs)} left`}
      </span>
      <button type="button" className="link-btn" onClick={onDiscard}>
        Discard
      </button>
    </div>
  )
}

function HistoryRow({ a, pass }: { a: Attempt; pass: number }) {
  const p = Math.round(pct(a))
  return (
    <li>
      <button type="button" className="history-row" onClick={() => navigate(`results/${a.id}`)}>
        <span className={`score-pill ${a.mode === 'exam' || a.mode === 'bank-test' ? (p >= pass ? 'pass' : 'fail') : 'neutral'}`}>{p}%</span>
        <span className="history-title">
          <strong>{a.mode === 'drill' ? 'Domain drill' : a.title}</strong>
          <span className="muted">
            {MODE_LABEL[a.mode]} · {a.correct}/{a.total} · {formatDuration(a.durationMs)}
          </span>
        </span>
        <span className="muted small">{formatWhen(a.finishedAt)}</span>
        <ArrowRight size={16} aria-hidden className="muted" />
      </button>
    </li>
  )
}

function CoursePanel({ catalog }: { catalog: Catalog }) {
  const index = catalog.course!
  const prog = useMemo(() => courseProgress(index), [index])
  const last = prog.last
  const lastModule = last && index.modules.find((m) => m.id === last.moduleId)
  const continueHref = last ? `#/course/${last.moduleId}/${last.tab}${last.item ? '/' + encodeURIComponent(last.item) : ''}` : '#/course'
  return (
    <section className="panel course-panel" aria-labelledby="course-h">
      <div className="course-panel-main">
        <ProgressRing value={prog.overall} size={84} stroke={8} label={`Course ${Math.round(prog.overall * 100)}% complete`} />
        <div className="course-panel-copy">
          <p className="eyebrow">
            <BookOpenText size={15} aria-hidden /> Course
          </p>
          <h2 id="course-h">Study the material behind the mocks</h2>
          <p className="muted">
            {prog.lessonsRead}/{prog.lessons} lessons read · {prog.labsDone}/{prog.labs} labs done · {prog.mastered}/{prog.cards} cards mastered ·{' '}
            {prog.bankTaken}/10 bank tests taken
          </p>
        </div>
        <div className="course-panel-cta">
          <a className="btn btn-primary" href={continueHref}>
            <Play size={16} aria-hidden /> {lastModule ? `Continue ${lastModule.domain}` : 'Open the course'}
          </a>
          {lastModule && last && (
            <span className="muted small course-panel-last">
              {TAB_LABEL[last.tab] ?? last.tab}: {last.title}
            </span>
          )}
        </div>
      </div>
      <ul className="course-mini">
        {prog.rows.map(({ m, prog: p }) => (
          <li key={m.id}>
            <a href={`#/course/${m.id}`} title={`${m.domain} ${m.title}: ${Math.round(p.overall * 100)}%`}>
              <span className="cm-id">{m.domain}</span>
              <Meter value={p.overall} />
            </a>
          </li>
        ))}
      </ul>
    </section>
  )
}
