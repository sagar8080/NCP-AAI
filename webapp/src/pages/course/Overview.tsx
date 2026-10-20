import { ArrowRight, BookOpenText, FlaskConical, Layers, ListChecks } from 'lucide-react'
import type { Catalog, CourseIndex, CourseModule } from '../../types'
import type { ModuleProgress } from '../../lib/course'
import { loadProgress } from '../../lib/storage'
import { Meter } from '../../components/ProgressRing'
import { RichMarkdown, courseLinkResolver } from '../../components/RichMarkdown'

export function Overview({ catalog, index, module, prog }: { catalog: Catalog; index: CourseIndex; module: CourseModule; prog: ModuleProgress }) {
  const folders = Object.fromEntries(index.modules.map((m) => [m.folder, m.id]))
  const read = new Set(loadProgress().lessonsRead)
  const done = new Set(loadProgress().labsDone)
  const nextLesson = module.lessons.find((l) => !read.has(l.id))
  const nextLab = module.labs.find((l) => !done.has(l.id))
  const subs = Object.entries(catalog.subtopics).filter(([k]) => k.startsWith(module.domain + '.'))
  const next = nextLesson
    ? { href: `#/course/${module.id}/lessons/${nextLesson.slug}`, label: `Read: ${nextLesson.title}`, icon: <BookOpenText size={16} aria-hidden /> }
    : nextLab
      ? { href: `#/course/${module.id}/labs/${nextLab.dir}`, label: `Lab: ${nextLab.title}`, icon: <FlaskConical size={16} aria-hidden /> }
      : prog.mastered < prog.cards
        ? { href: `#/course/${module.id}/flashcards`, label: 'Review flashcards', icon: <Layers size={16} aria-hidden /> }
        : { href: `#/course/${module.id}/bank`, label: 'Take the timed bank test', icon: <ListChecks size={16} aria-hidden /> }

  return (
    <div className="overview-grid">
      <article className="panel overview-readme">
        <RichMarkdown source={module.readme} resolveLink={courseLinkResolver(`${module.folder}/`, folders)} className="prose-compact" />
      </article>
      <aside className="overview-side">
        <section className="panel">
          <div className="panel-head">
            <h2>Next step</h2>
          </div>
          <a className="btn btn-primary btn-block next-step" href={next.href}>
            {next.icon} <span>{next.label}</span> <ArrowRight size={16} aria-hidden />
          </a>
          <ul className="progress-breakdown">
            <li>
              <span>Lessons read</span>
              <Meter value={prog.lessonsRead / (prog.lessons || 1)} />
              <strong>
                {prog.lessonsRead}/{prog.lessons}
              </strong>
            </li>
            <li>
              <span>Labs done</span>
              <Meter value={prog.labsDone / (prog.labs || 1)} />
              <strong>
                {prog.labsDone}/{prog.labs}
              </strong>
            </li>
            <li>
              <span>Cards mastered</span>
              <Meter value={prog.mastered / (prog.cards || 1)} />
              <strong>
                {prog.mastered}/{prog.cards}
              </strong>
            </li>
            <li>
              <span>Best bank test</span>
              <Meter value={(prog.bankBest ?? 0) / 100} />
              <strong>{prog.bankBest == null ? '—' : `${Math.round(prog.bankBest)}%`}</strong>
            </li>
          </ul>
        </section>
        <section className="panel">
          <div className="panel-head">
            <h2>Subtopics</h2>
            <span className="muted small">{subs.length} in the blueprint</span>
          </div>
          <ul className="subtopic-list">
            {subs.map(([k, v]) => {
              const lessons = module.lessons.filter((l) => l.subtopics.includes(k))
              return (
                <li key={k}>
                  <span className="chip chip-quiet">{k}</span>
                  <span className="st-text">
                    {v}
                    {lessons.length > 0 && (
                      <span className="st-links">
                        {lessons.map((l) => (
                          <a key={l.slug} href={`#/course/${module.id}/lessons/${l.slug}`}>
                            L{module.lessons.indexOf(l) + 1}
                          </a>
                        ))}
                      </span>
                    )}
                  </span>
                </li>
              )
            })}
          </ul>
        </section>
      </aside>
    </div>
  )
}
