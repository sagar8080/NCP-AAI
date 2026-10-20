import { useCallback, useEffect, useMemo, useState } from 'react'
import { AlertTriangle, BookOpenText, ChevronRight, Clock3, FlaskConical, Layers, ListChecks, Loader2, ScrollText } from 'lucide-react'
import type { Catalog, CourseIndex, Question } from '../types'
import type { ModuleTab } from '../lib/router'
import { moduleProgress, useModule } from '../lib/course'
import { setLastVisit } from '../lib/storage'
import { ProgressRing } from '../components/ProgressRing'
import { Overview } from './course/Overview'
import { LessonsTab } from './course/LessonsTab'
import { LabsTab } from './course/LabsTab'
import { FlashcardsTab } from './course/FlashcardsTab'
import { BankTab } from './course/BankTab'

interface Props {
  catalog: Catalog
  index: CourseIndex
  qIndex: Map<string, Question>
  moduleId: string
  tab: ModuleTab
  item?: string
}

const TABS: { id: ModuleTab; label: string; icon: React.ReactNode }[] = [
  { id: 'overview', label: 'Overview', icon: <ScrollText size={15} aria-hidden /> },
  { id: 'lessons', label: 'Lessons', icon: <BookOpenText size={15} aria-hidden /> },
  { id: 'labs', label: 'Labs', icon: <FlaskConical size={15} aria-hidden /> },
  { id: 'flashcards', label: 'Flashcards', icon: <Layers size={15} aria-hidden /> },
  { id: 'bank', label: 'Question bank', icon: <ListChecks size={15} aria-hidden /> },
]

export function ModulePage({ catalog, index, qIndex, moduleId, tab, item }: Props) {
  const meta = index.modules.find((m) => m.id === moduleId)
  const { module, error } = useModule(meta ? moduleId : undefined)
  const [version, setVersion] = useState(0)
  const bump = useCallback(() => setVersion((v) => v + 1), [])
  const prog = useMemo(() => (meta ? moduleProgress(meta) : null), [meta, version]) // eslint-disable-line react-hooks/exhaustive-deps

  // Remember where the learner is, for "continue where you left off".
  useEffect(() => {
    if (!module) return
    let title = module.title
    let it = item
    if (tab === 'lessons') {
      const l = module.lessons.find((x) => x.slug === item) ?? module.lessons[0]
      title = l?.title ?? title
      it = l?.slug
    } else if (tab === 'labs' && item) title = module.labs.find((x) => x.dir === item)?.title ?? title
    setLastVisit({ moduleId, tab, item: it, title })
  }, [module, moduleId, tab, item])

  useEffect(() => {
    document.title = `${meta ? `${meta.domain} ${meta.title}` : moduleId} · NCP-AAI Course`
  }, [meta, moduleId])

  if (!meta)
    return (
      <div className="centered inline">
        <h1>Module not found</h1>
        <p className="muted">There is no course module “{moduleId}”.</p>
        <a className="btn btn-primary" href="#/course">
          Back to course
        </a>
      </div>
    )

  const counts: Record<ModuleTab, string | null> = {
    overview: null,
    lessons: prog ? `${prog.lessonsRead}/${meta.counts.lessons}` : String(meta.counts.lessons),
    labs: prog ? `${prog.labsDone}/${meta.counts.labs}` : String(meta.counts.labs),
    flashcards: String(meta.counts.cards),
    bank: String(meta.counts.questions),
  }

  return (
    <div className={`module-page tab-${tab}`}>
      <header className="module-head">
        <div className="module-head-copy">
          <nav className="crumbs" aria-label="Breadcrumb">
            <a href="#/course">Course</a>
            <ChevronRight size={14} aria-hidden />
            <span>{meta.domain}</span>
          </nav>
          <h1>
            <span className="module-id lg">{meta.domain}</span> {meta.title}
          </h1>
          <p className="module-meta muted">
            <span className="weight-tag">{meta.weight}% of exam</span>
            <span>
              <Clock3 size={13} aria-hidden /> {meta.hours} h
            </span>
            <span>
              {meta.counts.lessons} lessons · {meta.counts.labs} labs · {meta.counts.cards} cards · {meta.counts.questions} questions
            </span>
          </p>
        </div>
        {prog && <ProgressRing value={prog.overall} size={64} stroke={6} label={`${meta.domain} ${Math.round(prog.overall * 100)}% complete`} />}
      </header>

      <nav className="module-tabs" aria-label="Module sections">
        {TABS.map((t) => (
          <a key={t.id} href={`#/course/${moduleId}${t.id === 'overview' ? '' : '/' + t.id}`} className={tab === t.id ? 'on' : ''} aria-current={tab === t.id ? 'page' : undefined}>
            {t.icon}
            <span>{t.label}</span>
            {counts[t.id] && <span className="tab-count">{counts[t.id]}</span>}
          </a>
        ))}
      </nav>

      {error ? (
        <div className="centered inline">
          <AlertTriangle size={24} aria-hidden />
          <p className="muted">
            Couldn’t load <code>data/course/{moduleId}.json</code> ({error}). Run <code>npm run content</code> and reload.
          </p>
        </div>
      ) : !module ? (
        <div className="centered inline">
          <Loader2 className="spin" size={22} aria-hidden />
          <p className="muted">Loading module…</p>
        </div>
      ) : (
        <div className="module-body">
          {tab === 'overview' && <Overview catalog={catalog} index={index} module={module} prog={prog!} />}
          {tab === 'lessons' && <LessonsTab catalog={catalog} index={index} module={module} slug={item} onProgress={bump} />}
          {tab === 'labs' && <LabsTab index={index} module={module} dir={item} onProgress={bump} />}
          {tab === 'flashcards' && <FlashcardsTab catalog={catalog} module={module} onProgress={bump} />}
          {tab === 'bank' && <BankTab catalog={catalog} module={module} qIndex={qIndex} />}
        </div>
      )}
    </div>
  )
}
