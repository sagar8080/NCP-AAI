import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { AlertTriangle, BookOpenCheck, GraduationCap, Home as HomeIcon, Loader2, Target } from 'lucide-react'
import type { Catalog, Question } from './types'
import { useRoute } from './lib/router'
import { indexQuestions } from './lib/scoring'
import { bankModuleId, bankQuestions, loadModule, referencedModules, useCourseVersion, useModule } from './lib/course'
import { loadAttempts, loadSession, sessionKey } from './lib/storage'
import { Brand } from './components/Brand'
import { ThemeToggle } from './components/ThemeToggle'
import { Home } from './pages/Home'
import { Runner } from './pages/Runner'
import { Results } from './pages/Results'
import { Drill } from './pages/Drill'

// Course pages pull in the markdown / highlighting stack: load them on demand.
const Genl = lazy(() => import('./pages/Genl').then((m) => ({ default: m.Genl })))
const CourseHome = lazy(() => import('./pages/CourseHome').then((m) => ({ default: m.CourseHome })))
const ModulePage = lazy(() => import('./pages/ModulePage').then((m) => ({ default: m.ModulePage })))

export function App() {
  const route = useRoute()
  const [catalog, setCatalog] = useState<Catalog | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}data/catalog.json`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json() as Promise<Catalog>
      })
      .then(setCatalog)
      .catch((e: unknown) => setError(e instanceof Error ? e.message : String(e)))
  }, [])

  const courseVersion = useCourseVersion()
  const qIndex = useMemo(() => {
    const m: Map<string, Question> = catalog ? indexQuestions(catalog) : new Map()
    for (const [id, q] of bankQuestions) m.set(id, q)
    return m
  }, [catalog, courseVersion])

  // Bank attempts and sessions reference lazily loaded modules: fetch those so history,
  // readiness and results can resolve their questions.
  useEffect(() => {
    if (!catalog?.course) return
    const ids = new Set(referencedModules(loadAttempts()))
    for (const m of catalog.course.modules) {
      if (loadSession(sessionKey('bank', m.id)) || loadSession(sessionKey('bank-test', m.id))) ids.add(m.id)
    }
    for (const id of ids) if (catalog.course.modules.some((m) => m.id === id)) loadModule(id).catch(() => undefined)
  }, [catalog])

  useEffect(() => {
    const titles: Record<string, string> = {
      home: 'NCP-AAI Mock Lab',
      exam: 'Exam · NCP-AAI Mock Lab',
      practice: 'Practice · NCP-AAI Mock Lab',
      drill: 'Domain drill · NCP-AAI Mock Lab',
      'drill-run': 'Domain drill · NCP-AAI Mock Lab',
      results: 'Results · NCP-AAI Mock Lab',
      course: 'Course · NCP-AAI Mock Lab',
      bank: 'Bank practice · NCP-AAI Mock Lab',
      'bank-test': 'Bank test · NCP-AAI Mock Lab',
    }
    if (route.name === 'module' || route.name === 'genl') return // the module page sets its own title
    document.title = titles[route.name] ?? 'NCP-AAI Mock Lab'
  }, [route.name])

  if (error)
    return (
      <Centered>
        <AlertTriangle size={28} aria-hidden />
        <h1>Couldn’t load question bank</h1>
        <p className="muted">
          <code>data/catalog.json</code> failed to load ({error}). Run <code>npm run content</code> and reload.
        </p>
      </Centered>
    )
  if (!catalog)
    return (
      <Centered>
        <Loader2 className="spin" size={24} aria-hidden />
        <p className="muted">Loading question bank…</p>
      </Centered>
    )

  if (route.name === 'exam' || route.name === 'practice') {
    const mock = catalog.mocks.find((m) => m.id === route.mockId)
    if (!mock) return <NotFound what={`mock “${route.mockId}”`} />
    return <Runner key={`${route.name}:${mock.id}`} catalog={catalog} qIndex={qIndex} mode={route.name} mock={mock} />
  }
  if (route.name === 'drill-run') return <Runner key="drill" catalog={catalog} qIndex={qIndex} mode="drill" />
  if (route.name === 'bank' || route.name === 'bank-test')
    return (
      <WithModule id={route.moduleId}>
        <Runner key={`${route.name}:${route.moduleId}`} catalog={catalog} qIndex={qIndex} mode={route.name} moduleId={route.moduleId} />
      </WithModule>
    )

  const inCourse = route.name === 'course' || route.name === 'module'
  const resultsModule =
    route.name === 'results' ? (() => {
      const a = loadAttempts().find((x) => x.id === route.attemptId)
      return a ? a.moduleId ?? bankModuleId(a.mockId) : undefined
    })() : undefined
  const results = route.name === 'results' && <Results key={route.attemptId} catalog={catalog} qIndex={qIndex} attemptId={route.attemptId} />

  return (
    <div className="app">
      <header className={`topbar ${route.name === 'module' ? 'wide' : ''}`}>
        <div className="topbar-inner">
          <Brand />
          <nav className="topnav" aria-label="Main">
            {catalog.course && (
              <a href="#/course" className={inCourse ? 'active' : ''}>
                <GraduationCap size={16} aria-hidden /> <span>Course</span>
              </a>
            )}
            <a href="#/home" className={route.name === 'home' ? 'active' : ''}>
              <HomeIcon size={16} aria-hidden /> <span>Mocks</span>
            </a>
            <a href="#/drill" className={route.name === 'drill' ? 'active' : ''}>
              <Target size={16} aria-hidden /> <span>Domain drill</span>
            </a>
            <a href="#/genl" aria-label="NCA-GENL" title="NCA-GENL revision" className={route.name === 'genl' ? 'active' : ''}>
              <BookOpenCheck size={16} aria-hidden /> <span>NCA-GENL</span>
            </a>
            <ThemeToggle />
          </nav>
        </div>
      </header>
      <main className={`page ${route.name === 'module' ? 'page-wide' : ''}`}>
        {route.name === 'genl' && <Suspense fallback={<div className="centered inline"><Loader2 className="spin" size={22} aria-hidden /></div>}><Genl section={route.section} /></Suspense>}
        {route.name === 'home' && <Home catalog={catalog} qIndex={qIndex} />}
        {route.name === 'drill' && <Drill catalog={catalog} preselect={route.preselect} />}
        {route.name === 'results' && (resultsModule ? <WithModule id={resultsModule}>{results}</WithModule> : results)}
        {inCourse && !catalog.course && <NotFound what="the course (run npm run content)" inline />}
        {inCourse && catalog.course && (
          <Suspense
            fallback={
              <div className="centered inline">
                <Loader2 className="spin" size={22} aria-hidden />
              </div>
            }
          >
            {route.name === 'course' && <CourseHome catalog={catalog} index={catalog.course} />}
            {route.name === 'module' && (
              <ModulePage
                catalog={catalog}
                index={catalog.course}
                qIndex={qIndex}
                moduleId={route.moduleId}
                tab={route.tab}
                item={route.item}
              />
            )}
          </Suspense>
        )}
        {route.name === 'notfound' && <NotFound what={`page “/${route.path}”`} inline />}
      </main>
      <footer className={`footer ${route.name === 'module' ? 'wide' : ''}`}>
        <BookOpenCheck size={14} aria-hidden /> {route.name === 'genl' ? 'Unofficial revision material for NVIDIA-Certified Associate: Generative AI LLMs.' : 'Unofficial practice material for NVIDIA-Certified Professional: Agentic AI. Pass score is not published; 70% is this app’s target line.'}
      </footer>
    </div>
  )
}

/** Renders children once a course module (and so its bank questions) is loaded. */
function WithModule({ id, children }: { id: string; children: React.ReactNode }) {
  const { module, error } = useModule(id)
  if (error)
    return (
      <Centered>
        <AlertTriangle size={28} aria-hidden />
        <p className="muted">
          Couldn’t load course module {id} ({error}).
        </p>
        <a className="btn btn-primary" href="#/course">
          Back to course
        </a>
      </Centered>
    )
  if (!module)
    return (
      <Centered>
        <Loader2 className="spin" size={24} aria-hidden />
        <p className="muted">Loading module…</p>
      </Centered>
    )
  return <>{children}</>
}

function Centered({ children }: { children: React.ReactNode }) {
  return <div className="centered">{children}</div>
}

function NotFound({ what, inline }: { what: string; inline?: boolean }) {
  const body = (
    <>
      <h1>Not found</h1>
      <p className="muted">Couldn’t find {what}.</p>
      <a className="btn btn-primary" href="#/home">
        Back to mocks
      </a>
    </>
  )
  return inline ? <div className="centered inline">{body}</div> : <Centered>{body}</Centered>
}
