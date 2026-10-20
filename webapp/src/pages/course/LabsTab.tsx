import { useMemo, useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  Circle,
  Clock3,
  Eye,
  FileCode2,
  FileJson,
  FileText,
  FlaskConical,
  Folder,
  Lock,
  Radio,
  Terminal,
} from 'lucide-react'
import type { CourseIndex, CourseModule, Lab, LabFile } from '../../types'
import { loadProgress, setLabDone } from '../../lib/storage'
import { CodeBlock, CopyButton } from '../../components/CodeBlock'
import { RichMarkdown, courseLinkResolver } from '../../components/RichMarkdown'

interface Props {
  index: CourseIndex
  module: CourseModule
  dir?: string
  onProgress: () => void
}

export function LabsTab({ index, module, dir, onProgress }: Props) {
  const [done, setDone] = useState(() => new Set(loadProgress().labsDone))
  const lab = dir ? module.labs.find((l) => l.dir === dir) : undefined
  const toggle = (l: Lab) => {
    const p = setLabDone(l.id, !done.has(l.id))
    setDone(new Set(p.labsDone))
    onProgress()
  }

  if (dir && !lab)
    return (
      <div className="centered inline">
        <p className="muted">No lab “{dir}” in this module.</p>
        <a className="btn btn-secondary" href={`#/course/${module.id}/labs`}>
          All labs
        </a>
      </div>
    )
  if (lab) return <LabDetail key={lab.dir} index={index} module={module} lab={lab} done={done.has(lab.id)} onToggle={() => toggle(lab)} />

  return (
    <div className="lab-grid">
      {module.labs.map((l, i) => {
        const goal = (l.readme.match(/^##\s+Goal\s*\n+([\s\S]*?)(?=\n##\s|$)/m)?.[1] ?? '').trim().split('\n')[0]
        const isDone = done.has(l.id)
        return (
          <a key={l.dir} href={`#/course/${module.id}/labs/${l.dir}`} className={`lab-card ${isDone ? 'done' : ''}`}>
            <div className="lab-card-head">
              <span className="lab-num">Lab {i + 1}</span>
              {isDone ? (
                <span className="chip read-chip">
                  <Check size={13} aria-hidden /> Done
                </span>
              ) : (
                <span className="chip chip-quiet">
                  <Clock3 size={12} aria-hidden /> {l.minutes ?? '—'} min
                </span>
              )}
            </div>
            <h3>{l.title}</h3>
            <p className="lab-goal">{goal.replace(/[`*]/g, '')}</p>
            <div className="lab-card-foot">
              <span className="muted small">
                {l.subtopics.join(' · ')} · {l.files.length} files{l.live === 'optional' ? ' · live mode' : ''}
              </span>
              <ArrowRight size={16} aria-hidden />
            </div>
          </a>
        )
      })}
    </div>
  )
}

function fileIcon(f: LabFile) {
  if (f.language === 'python') return <FileCode2 size={15} aria-hidden />
  if (f.language === 'json') return <FileJson size={15} aria-hidden />
  return <FileText size={15} aria-hidden />
}

const ROLE: Record<string, string> = {
  'starter.py': 'your work',
  'solution.py': 'reference',
  'test_lab.py': 'grader',
}

function LabDetail({ index, module, lab, done, onToggle }: { index: CourseIndex; module: CourseModule; lab: Lab; done: boolean; onToggle: () => void }) {
  const [active, setActive] = useState(lab.files.find((f) => f.path === 'starter.py')?.path ?? lab.files[0]?.path)
  const [revealed, setRevealed] = useState(false)
  const folders = useMemo(() => Object.fromEntries(index.modules.map((m) => [m.folder, m.id])), [index])
  const labIdx = module.labs.indexOf(lab)
  const next = module.labs[labIdx + 1]
  const file = lab.files.find((f) => f.path === active)
  const isSolution = file?.path === 'solution.py'
  const commands = [
    'cd course && pip install -r labs_common/requirements.txt',
    `LAB_TARGET=starter python -m pytest ${lab.path}`,
  ].join('\n')
  const extra = [`python -m pytest ${lab.path}          # reference solution`, `python ${lab.path}/solution.py   # offline demo`].join('\n')

  // Group files by folder for the tree.
  const groups = useMemo(() => {
    const g = new Map<string, LabFile[]>()
    for (const f of lab.files) {
      const d = f.path.includes('/') ? f.path.slice(0, f.path.lastIndexOf('/')) : ''
      g.set(d, [...(g.get(d) ?? []), f])
    }
    return [...g.entries()]
  }, [lab.files])

  return (
    <div className="lab-detail">
      <div className="lab-top">
        <a className="back-link" href={`#/course/${module.id}/labs`}>
          <ArrowLeft size={15} aria-hidden /> All labs
        </a>
        <div className="lab-title-row">
          <div>
            <p className="eyebrow">
              <FlaskConical size={15} aria-hidden /> Lab {labIdx + 1} of {module.labs.length}
            </p>
            <h1>{lab.title}</h1>
            <div className="lesson-meta">
              <span>
                <Clock3 size={14} aria-hidden /> {lab.minutes ?? '—'} min
              </span>
              {lab.subtopics.map((s) => (
                <span key={s} className="chip chip-quiet">
                  {s}
                </span>
              ))}
              {lab.live === 'optional' && (
                <span className="chip">
                  <Radio size={12} aria-hidden /> live mode optional
                </span>
              )}
            </div>
          </div>
          <button type="button" className={`btn ${done ? 'btn-secondary' : 'btn-primary'} mark-done`} onClick={onToggle} aria-pressed={done}>
            {done ? <CheckCircle2 size={16} aria-hidden /> : <Circle size={16} aria-hidden />} {done ? 'Lab done' : 'Mark lab done'}
          </button>
        </div>
      </div>

      <section className="run-box" aria-labelledby="run-h">
        <div className="run-head">
          <h2 id="run-h">
            <Terminal size={17} aria-hidden /> Run locally
          </h2>
          <CopyButton text={commands} label="Copy commands" />
        </div>
        <p className="muted small">From the repository root. Tests fail with NotImplementedError until you fill in the TODOs in starter.py.</p>
        <pre className="run-cmds">
          <code>
            {commands.split('\n').map((c) => (
              <span key={c} className="cmd-line">
                <span className="prompt" aria-hidden>
                  $
                </span>
                {c}
                {'\n'}
              </span>
            ))}
          </code>
        </pre>
        <details className="run-more">
          <summary>Check the reference solution or run the demo</summary>
          <pre className="run-cmds">
            <code>{extra}</code>
          </pre>
        </details>
      </section>

      <div className="lab-columns">
        <article className="panel lab-readme">
          <RichMarkdown source={lab.readme} resolveLink={courseLinkResolver(`${lab.path}/`, folders)} className="prose-compact" />
        </article>

        <section className="panel file-viewer" aria-labelledby="files-h">
          <div className="panel-head">
            <h2 id="files-h">Files</h2>
            <span className="muted small mono">{lab.path.split('/').slice(-1)[0]}/</span>
          </div>
          <div className="fv-body">
            <ul className="file-tree" role="tablist" aria-label="Lab files">
              {groups.map(([d, files]) => (
                <li key={d || '.'}>
                  {d && (
                    <span className="ft-dir">
                      <Folder size={14} aria-hidden /> {d}/
                    </span>
                  )}
                  <ul>
                    {files.map((f) => (
                      <li key={f.path}>
                        <button
                          type="button"
                          role="tab"
                          aria-selected={f.path === active}
                          className={`ft-file ${f.path === active ? 'on' : ''} ${d ? 'nested' : ''}`}
                          onClick={() => setActive(f.path)}
                        >
                          {f.path === 'solution.py' && !revealed ? <Lock size={14} aria-hidden /> : fileIcon(f)}
                          <span className="ft-name">{f.path.slice(d ? d.length + 1 : 0)}</span>
                          {ROLE[f.path] && <span className="ft-role">{ROLE[f.path]}</span>}
                        </button>
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
            </ul>
            <div className="fv-code" role="tabpanel">
              {file &&
                (isSolution && !revealed ? (
                  <div className="solution-lock">
                    <Lock size={26} aria-hidden />
                    <h3>Solution hidden</h3>
                    <p className="muted">Try the TODOs in starter.py first and run the tests. Reveal the reference when you are stuck or done.</p>
                    <button type="button" className="btn btn-primary" onClick={() => setRevealed(true)}>
                      <Eye size={16} aria-hidden /> Reveal solution
                    </button>
                  </div>
                ) : (
                  <CodeBlock key={file.path} code={file.content} language={file.language} title={file.path} lineNumbers className="file-code" />
                ))}
            </div>
          </div>
        </section>
      </div>

      <div className="lab-bottom">
        <button type="button" className={`btn btn-lg ${done ? 'btn-secondary' : 'btn-primary'}`} onClick={onToggle} aria-pressed={done}>
          {done ? <CheckCircle2 size={17} aria-hidden /> : <Check size={17} aria-hidden />} {done ? 'Lab done' : 'Mark lab done'}
        </button>
        {next ? (
          <a className="pager next" href={`#/course/${module.id}/labs/${next.dir}`}>
            <span>
              <span className="muted small">Next lab</span>
              <strong>{next.title}</strong>
            </span>
            <ArrowRight size={16} aria-hidden />
          </a>
        ) : (
          <a className="pager next" href={`#/course/${module.id}/flashcards`}>
            <span>
              <span className="muted small">Up next</span>
              <strong>Flashcards</strong>
            </span>
            <ArrowRight size={16} aria-hidden />
          </a>
        )}
      </div>
    </div>
  )
}
