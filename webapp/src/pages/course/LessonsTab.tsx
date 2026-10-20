import { useEffect, useMemo, useState } from 'react'
import { ArrowLeft, ArrowRight, BookOpenText, Check, CheckCircle2, ChevronDown, Circle, Clock3, ListTree } from 'lucide-react'
import type { Catalog, CourseIndex, CourseModule } from '../../types'
import { navigate } from '../../lib/router'
import { loadProgress, setLessonRead } from '../../lib/storage'
import { RichMarkdown, courseLinkResolver, extractHeadings } from '../../components/RichMarkdown'

interface Props {
  catalog: Catalog
  index: CourseIndex
  module: CourseModule
  slug?: string
  onProgress: () => void
}

export function LessonsTab({ catalog, index, module, slug, onProgress }: Props) {
  const [read, setRead] = useState(() => new Set(loadProgress().lessonsRead))
  const lessons = module.lessons
  // Without a slug, open the first unread lesson (decided once, so marking it read doesn't jump away).
  const [firstUnread] = useState(() => Math.max(0, lessons.findIndex((l) => !read.has(l.id))))
  const idx = slug ? Math.max(0, lessons.findIndex((l) => l.slug === slug)) : firstUnread
  const lesson = lessons[idx] ?? lessons[0]
  const toc = useMemo(() => (lesson ? extractHeadings(lesson.body) : []), [lesson])
  const folders = useMemo(() => Object.fromEntries(index.modules.map((m) => [m.folder, m.id])), [index])
  const resolver = useMemo(() => courseLinkResolver(`${module.folder}/lessons/`, folders), [module.folder, folders])
  const [active, setActive] = useState<string>('')
  const [tocOpen, setTocOpen] = useState(false)

  // Scroll-spy for the table of contents.
  useEffect(() => {
    setActive('')
    if (!toc.length || typeof IntersectionObserver === 'undefined') return
    const els = toc.map((t) => document.getElementById(t.id)).filter((e): e is HTMLElement => !!e)
    const io = new IntersectionObserver(
      (entries) => {
        const vis = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top)
        if (vis[0]) setActive(vis[0].target.id)
      },
      { rootMargin: '-80px 0px -65% 0px' },
    )
    els.forEach((e) => io.observe(e))
    return () => io.disconnect()
  }, [toc])

  if (!lesson) return <p className="muted">This module has no lessons yet.</p>

  const isRead = read.has(lesson.id)
  const toggleRead = () => {
    const p = setLessonRead(lesson.id, !isRead)
    setRead(new Set(p.lessonsRead))
    onProgress()
  }
  const prev = lessons[idx - 1]
  const next = lessons[idx + 1]
  const href = (s: string) => `#/course/${module.id}/lessons/${s}`
  const jump = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    setTocOpen(false)
  }

  return (
    <div className="lessons-layout">
      <aside className="lesson-nav" aria-label="Lessons">
        <label className="select lesson-select">
          <span className="sr-only">Lesson</span>
          <select value={lesson.slug} onChange={(e) => navigate(`course/${module.id}/lessons/${e.target.value}`)}>
            {lessons.map((l, i) => (
              <option key={l.slug} value={l.slug}>
                {read.has(l.id) ? '✓ ' : ''}
                {i + 1}. {l.title}
              </option>
            ))}
          </select>
          <ChevronDown size={16} aria-hidden />
        </label>
        <ol className="lesson-list">
          {lessons.map((l, i) => (
            <li key={l.slug}>
              <a href={href(l.slug)} className={l.slug === lesson.slug ? 'on' : ''} aria-current={l.slug === lesson.slug ? 'page' : undefined}>
                <span className={`ll-status ${read.has(l.id) ? 'read' : ''}`} aria-label={read.has(l.id) ? 'Read' : 'Not read'}>
                  {read.has(l.id) ? <CheckCircle2 size={17} /> : <Circle size={17} />}
                </span>
                <span className="ll-body">
                  <span className="ll-num">Lesson {i + 1}</span>
                  <span className="ll-title">{l.title}</span>
                  <span className="ll-meta">
                    {l.minutes ?? '—'} min · {l.subtopics.join(', ')}
                  </span>
                </span>
              </a>
            </li>
          ))}
        </ol>
      </aside>

      <article className="lesson-reader" aria-labelledby="lesson-title">
        <header className="lesson-head">
          <p className="eyebrow">
            <BookOpenText size={15} aria-hidden /> Lesson {idx + 1} of {lessons.length}
          </p>
          <h1 id="lesson-title">{lesson.title}</h1>
          <div className="lesson-meta">
            <span>
              <Clock3 size={14} aria-hidden /> {lesson.minutes ?? '—'} min · {lesson.words.toLocaleString()} words
            </span>
            {lesson.subtopics.map((s) => (
              <span key={s} className="chip chip-quiet" title={catalog.subtopics[s]}>
                {s}
              </span>
            ))}
            {isRead && (
              <span className="chip read-chip">
                <Check size={13} aria-hidden /> Read
              </span>
            )}
          </div>
          {toc.length > 0 && (
            <div className="toc-inline">
              <button type="button" className="toc-toggle" onClick={() => setTocOpen((o) => !o)} aria-expanded={tocOpen}>
                <ListTree size={15} aria-hidden /> On this page <ChevronDown size={15} aria-hidden className={tocOpen ? 'rot' : ''} />
              </button>
              {tocOpen && (
                <ol>
                  {toc.map((t) => (
                    <li key={t.id}>
                      <button type="button" onClick={() => jump(t.id)}>
                        {t.text}
                      </button>
                    </li>
                  ))}
                </ol>
              )}
            </div>
          )}
        </header>

        <RichMarkdown key={lesson.slug} source={lesson.body} resolveLink={resolver} className="lesson-prose" />

        <footer className="lesson-foot">
          <button type="button" className={`btn btn-lg ${isRead ? 'btn-secondary' : 'btn-primary'} mark-read`} onClick={toggleRead} aria-pressed={isRead}>
            {isRead ? <CheckCircle2 size={17} aria-hidden /> : <Check size={17} aria-hidden />}
            {isRead ? 'Marked as read' : 'Mark as read'}
          </button>
          <div className="lesson-pager">
            {prev ? (
              <a className="pager prev" href={href(prev.slug)}>
                <ArrowLeft size={16} aria-hidden />
                <span>
                  <span className="muted small">Previous</span>
                  <strong>{prev.title}</strong>
                </span>
              </a>
            ) : (
              <span />
            )}
            {next ? (
              <a className="pager next" href={href(next.slug)}>
                <span>
                  <span className="muted small">Next</span>
                  <strong>{next.title}</strong>
                </span>
                <ArrowRight size={16} aria-hidden />
              </a>
            ) : (
              <a className="pager next" href={`#/course/${module.id}/labs`}>
                <span>
                  <span className="muted small">Up next</span>
                  <strong>Labs for {module.domain}</strong>
                </span>
                <ArrowRight size={16} aria-hidden />
              </a>
            )}
          </div>
        </footer>
      </article>

      {toc.length > 0 && (
        <nav className="lesson-toc" aria-label="On this page">
          <p className="toc-title">On this page</p>
          <ol>
            {toc.map((t) => (
              <li key={t.id}>
                <button type="button" className={active === t.id ? 'on' : ''} onClick={() => jump(t.id)}>
                  {t.text}
                </button>
              </li>
            ))}
          </ol>
        </nav>
      )}
    </div>
  )
}
