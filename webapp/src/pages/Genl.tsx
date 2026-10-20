import { useEffect, useState } from 'react'
import { BookOpenText, Check, Clock3, Printer } from 'lucide-react'
import { extractHeadings, RichMarkdown } from '../components/RichMarkdown'

const sources = import.meta.glob('../../../genl/*.md', { query: '?raw', import: 'default', eager: true }) as Record<string, string>
const readings = [
  { id: 'overview', title: 'Five-day revision', weight: null, minutes: null },
  { id: 'core', title: 'Core ML and AI', weight: 30, minutes: 90 },
  { id: 'software', title: 'Software Development', weight: 24, minutes: 72 },
  { id: 'experimentation', title: 'Experimentation', weight: 22, minutes: 66 },
  { id: 'data', title: 'Data Analysis', weight: 14, minutes: 42 },
  { id: 'trust', title: 'Trustworthy AI', weight: 10, minutes: 30 },
  { id: 'cheatsheet', title: 'Memory cheatsheet', weight: null, minutes: null },
]
const storageKey = 'nca-genl-reading-v1'
function loadRead(): string[] {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(storageKey) ?? '[]')
    return Array.isArray(saved) ? saved.filter((id): id is string => typeof id === 'string' && readings.some((r) => r.id === id)) : []
  } catch { return [] }
}

export function Genl({ section }: { section: string }) {
  const reading = readings.find((r) => r.id === section)
  const [read, setRead] = useState(loadRead)
  useEffect(() => { document.title = `${reading?.title ?? 'Not found'} · NCA-GENL Revision` }, [reading?.title])
  if (!reading) return <div className="centered inline"><h1>Reading not found</h1><a href="#/genl">Back to NCA-GENL</a></div>
  const source = sources[`../../../genl/${reading.id}.md`]
  const headings = extractHeadings(source)
  const reviewedWeight = readings.reduce((total, r) => total + (read.includes(r.id) ? r.weight ?? 0 : 0), 0)
  function toggleRead() {
    const next = read.includes(section) ? read.filter((id) => id !== section) : [...read, section]
    setRead(next)
    try { localStorage.setItem(storageKey, JSON.stringify(next)) } catch { /* Reading remains available if browser storage is disabled. */ }
  }
  return <div className="genl">
    <header className="genl-hero">
      <p className="eyebrow">NVIDIA-Certified Associate · Generative AI LLMs</p>
      <h1>NCA-GENL revision</h1>
      <p className="muted">Read by exam weight. Recall the decisions. Keep the cheatsheet close.</p>
      <div className="genl-meta"><span><Clock3 size={15} aria-hidden /> Five-day route</span><span>{reviewedWeight}% of exam weight marked read</span><span>Blueprint checked Oct 6, 2026</span></div>
    </header>
    <div className="genl-layout">
      <aside className="genl-sidebar">
        <nav aria-label="NCA-GENL readings">
          {readings.map((r) => <a key={r.id} href={`#/genl/${r.id}`} className={section === r.id ? 'active' : ''} aria-current={section === r.id ? 'page' : undefined}>
            <span>{r.title}</span><span className="genl-weight">{r.weight !== null ? `${r.weight}%` : <BookOpenText size={15} aria-hidden />}{read.includes(r.id) && <Check size={14} aria-label="Marked read" />}</span>
          </a>)}
        </nav>
        <p className="muted genl-hint">30 + 24 + 22 = 76%<br />Prioritize these; cover all five.</p>
      </aside>
      <article className="genl-reader" key={section}>
        <div className="genl-reader-head"><div><h2>{reading.title}{reading.weight !== null && <span className="muted"> · {reading.weight}%</span>}</h2>{reading.minutes !== null && <p className="muted">{reading.minutes} min allocation in a 5-hour revision budget</p>}</div><div className="genl-actions"><button className="btn btn-ghost" onClick={toggleRead} aria-pressed={read.includes(section)}>{read.includes(section) ? <Check size={16} aria-hidden /> : <BookOpenText size={16} aria-hidden />}{read.includes(section) ? 'Marked read' : 'Mark read'}</button><button className="btn btn-ghost" onClick={() => window.print()}><Printer size={16} aria-hidden />Print</button></div></div>
        <details className="genl-toc"><summary>In this reading</summary><div>{headings.map((h) => <button key={h.id} onClick={() => document.getElementById(h.id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })}>{h.text}</button>)}</div></details>
        <RichMarkdown source={source} resolveLink={(href) => {
          const id = href.replace(/\.md$/, '')
          return readings.some((r) => r.id === id) ? { href: `#/genl/${id}` } : null
        }} />
        <div className="genl-next">{readings[readings.findIndex((r) => r.id === section) + 1] && <a className="btn btn-primary" href={`#/genl/${readings[readings.findIndex((r) => r.id === section) + 1].id}`}>Next: {readings[readings.findIndex((r) => r.id === section) + 1].title} →</a>}<a className="btn btn-ghost" href="#/genl/cheatsheet">Open memory cheatsheet</a></div>
      </article>
    </div>
  </div>
}
