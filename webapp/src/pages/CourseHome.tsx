import { useMemo, useState } from 'react'
import { motion } from 'motion/react'
import {
  ArrowRight,
  BookOpenText,
  ChevronDown,
  Clock3,
  FlaskConical,
  GraduationCap,
  Layers,
  ListChecks,
  Play,
  Route as RouteIcon,
  Trophy,
} from 'lucide-react'
import type { Catalog, CourseIndex } from '../types'
import { ProgressRing, Meter } from '../components/ProgressRing'
import { RichMarkdown, courseLinkResolver } from '../components/RichMarkdown'
import { courseProgress, TAB_LABEL } from '../lib/course'
import { formatWhen } from '../lib/scoring'

export function CourseHome({ catalog, index }: { catalog: Catalog; index: CourseIndex }) {
  const prog = useMemo(() => courseProgress(index), [index])
  const [syllabusOpen, setSyllabusOpen] = useState(false)
  const totals = index.modules.reduce(
    (t, m) => ({
      lessons: t.lessons + m.counts.lessons,
      labs: t.labs + m.counts.labs,
      cards: t.cards + m.counts.cards,
      questions: t.questions + m.counts.questions,
      hours: t.hours + (m.hours ?? 0),
    }),
    { lessons: 0, labs: 0, cards: 0, questions: 0, hours: 0 },
  )
  const order = [...index.modules].sort((a, b) => (b.weight ?? 0) - (a.weight ?? 0) || a.id.localeCompare(b.id))
  const last = prog.last
  const lastModule = last && index.modules.find((m) => m.id === last.moduleId)
  const lastHref = last ? `#/course/${last.moduleId}/${last.tab}${last.item ? '/' + encodeURIComponent(last.item) : ''}` : null
  // first module that is not complete, in recommended order
  const nextUp = order.find((m) => (prog.rows.find((r) => r.m.id === m.id)?.prog.overall ?? 0) < 1) ?? order[0]
  const folders = Object.fromEntries(index.modules.map((m) => [m.folder, m.id]))

  return (
    <div className="course-home">
      <section className="hero course-hero">
        <div className="hero-copy">
          <p className="eyebrow">
            <GraduationCap size={16} aria-hidden /> NCP-AAI course · 10 modules
          </p>
          <h1>Learn every domain, then prove it.</h1>
          <p className="lede">
            {totals.lessons} lessons, {totals.labs} runnable labs, {totals.cards} flashcards and {totals.questions} bank questions — about{' '}
            {totals.hours} hours, weighted like the exam blueprint.
          </p>
          <div className="hero-cta">
            {lastHref && lastModule ? (
              <a className="btn btn-primary btn-lg" href={lastHref}>
                <Play size={17} aria-hidden /> Continue {lastModule.domain}
              </a>
            ) : (
              <a className="btn btn-primary btn-lg" href={`#/course/${nextUp.id}/lessons`}>
                <Play size={17} aria-hidden /> Start with {nextUp.domain}
              </a>
            )}
            <a className="btn btn-secondary btn-lg" href="#/home">
              <Trophy size={17} aria-hidden /> Mock exams
            </a>
          </div>
        </div>
        <div className="course-overall">
          <ProgressRing value={prog.overall} size={112} stroke={10} label={`Course ${Math.round(prog.overall * 100)}% complete`} />
          <dl className="overall-stats">
            <Stat icon={<BookOpenText size={15} />} label="Lessons read" value={`${prog.lessonsRead}/${prog.lessons}`} v={prog.lessonsRead / (prog.lessons || 1)} />
            <Stat icon={<FlaskConical size={15} />} label="Labs done" value={`${prog.labsDone}/${prog.labs}`} v={prog.labsDone / (prog.labs || 1)} />
            <Stat icon={<Layers size={15} />} label="Cards mastered" value={`${prog.mastered}/${prog.cards}`} v={prog.mastered / (prog.cards || 1)} />
            <Stat
              icon={<ListChecks size={15} />}
              label="Bank tests"
              value={prog.bankAvg == null ? '—' : `${Math.round(prog.bankAvg)}% avg · ${prog.bankTaken}/10`}
              v={(prog.bankAvg ?? 0) / 100}
            />
          </dl>
        </div>
      </section>

      {last && lastModule && lastHref && (
        <a className="continue-bar" href={lastHref}>
          <span className="continue-ic" aria-hidden>
            <Play size={16} />
          </span>
          <span className="continue-text">
            <span className="muted small">Continue where you left off · {formatWhen(last.at)}</span>
            <strong>
              {lastModule.domain} · {TAB_LABEL[last.tab] ?? last.tab}: {last.title}
            </strong>
          </span>
          <ArrowRight size={18} aria-hidden />
        </a>
      )}

      <div className="course-layout">
        <section aria-labelledby="syl-h" className="course-main">
          <div className="section-head">
            <h2 id="syl-h">Syllabus</h2>
            <p className="muted">Each module: read → lab → flashcards → question bank.</p>
          </div>
          <div className="module-grid">
            {index.modules.map((m, i) => {
              const p = prog.rows.find((r) => r.m.id === m.id)!.prog
              const domain = catalog.domains.find((d) => d.id === m.domain)
              return (
                <motion.a
                  key={m.id}
                  href={`#/course/${m.id}`}
                  className="module-card"
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.03 * i, duration: 0.25 }}
                >
                  <div className="module-card-head">
                    <span className="module-id">{m.domain}</span>
                    <div className="module-card-title">
                      <h3>{m.title}</h3>
                      <p className="muted small">
                        <span className="weight-tag">{m.weight ?? domain?.weight}% of exam</span> · <Clock3 size={12} aria-hidden /> {m.hours} h
                      </p>
                    </div>
                    <ProgressRing value={p.overall} size={52} stroke={5} label={`${m.domain} ${Math.round(p.overall * 100)}% complete`} />
                  </div>
                  <ul className="module-meters">
                    <MeterRow label="Lessons" value={`${p.lessonsRead}/${p.lessons}`} v={p.lessonsRead / (p.lessons || 1)} />
                    <MeterRow label="Labs" value={`${p.labsDone}/${p.labs}`} v={p.labsDone / (p.labs || 1)} />
                    <MeterRow label="Mastered" value={`${p.mastered}/${p.cards}`} v={p.mastered / (p.cards || 1)} />
                    <MeterRow label="Best bank" value={p.bankBest == null ? '—' : `${Math.round(p.bankBest)}%`} v={(p.bankBest ?? 0) / 100} />
                  </ul>
                  <span className="module-open">
                    Open module <ArrowRight size={15} aria-hidden />
                  </span>
                </motion.a>
              )
            })}
          </div>
        </section>

        <aside className="course-side">
          <section className="panel" aria-labelledby="order-h">
            <div className="panel-head">
              <h2 id="order-h">
                <RouteIcon size={16} aria-hidden /> Recommended order
              </h2>
            </div>
            <p className="muted small order-note">
              Highest exam weight first: {order[0].domain}–{order[3].domain} are {order.slice(0, 4).reduce((n, m) => n + (m.weight ?? 0), 0)}% of the
              exam, {order[order.length - 3].domain}–{order[order.length - 1].domain} only {order.slice(-3).reduce((n, m) => n + (m.weight ?? 0), 0)}%.
            </p>
            <ol className="order-list">
              {order.map((m) => {
                const p = prog.rows.find((r) => r.m.id === m.id)!.prog
                const done = p.overall >= 1
                return (
                  <li key={m.id} className={`${done ? 'done' : ''} ${m.id === nextUp.id ? 'next' : ''}`}>
                    <a href={`#/course/${m.id}`}>
                      <span className="order-id">{m.domain}</span>
                      <span className="order-title">{m.title}</span>
                      <span className="order-w">{m.weight}%</span>
                    </a>
                  </li>
                )
              })}
            </ol>
          </section>
        </aside>
      </div>

      {index.syllabus && (
        <section className="panel syllabus" aria-labelledby="sylt-h">
          <button type="button" className="syllabus-toggle" onClick={() => setSyllabusOpen((o) => !o)} aria-expanded={syllabusOpen}>
            <h2 id="sylt-h">Course README</h2>
            <ChevronDown size={18} aria-hidden className={syllabusOpen ? 'rot' : ''} />
          </button>
          {syllabusOpen && <RichMarkdown source={index.syllabus} resolveLink={courseLinkResolver('', folders)} className="prose-compact" />}
        </section>
      )}
    </div>
  )
}

function Stat({ icon, label, value, v }: { icon: React.ReactNode; label: string; value: string; v: number }) {
  return (
    <div>
      <dt>
        <span aria-hidden>{icon}</span> {label}
      </dt>
      <dd>
        <strong>{value}</strong>
        <Meter value={v} />
      </dd>
    </div>
  )
}

function MeterRow({ label, value, v }: { label: string; value: string; v: number }) {
  return (
    <li>
      <span className="mr-label">{label}</span>
      <Meter value={v} />
      <span className="mr-value">{value}</span>
    </li>
  )
}
