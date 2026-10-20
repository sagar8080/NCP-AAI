import { useMemo, useState } from 'react'
import { ArrowRight, Check, Play, Shuffle, Target } from 'lucide-react'
import type { Catalog } from '../types'
import { navigate } from '../lib/router'
import { createDrillSession } from '../lib/session'
import { loadSession } from '../lib/storage'
import { Modal } from '../components/Modal'

const SIZES = [10, 20, 30]

export function Drill({ catalog, preselect }: { catalog: Catalog; preselect: string[] }) {
  const valid = new Set(catalog.domains.map((d) => d.id))
  const [picked, setPicked] = useState<string[]>(() => preselect.filter((d) => valid.has(d)))
  const [size, setSize] = useState(20)
  const [confirmReplace, setConfirmReplace] = useState(false)
  const existing = useMemo(() => loadSession('drill'), [])

  const poolByDomain = useMemo(() => {
    const m: Record<string, number> = {}
    for (const mock of catalog.mocks) for (const q of mock.questions) m[q.domain] = (m[q.domain] ?? 0) + 1
    return m
  }, [catalog])
  const pool = picked.reduce((n, d) => n + (poolByDomain[d] ?? 0), 0)
  const count = Math.min(size, pool)

  const toggle = (id: string) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id].sort((a, b) => a.localeCompare(b, undefined, { numeric: true }))))
  const start = () => {
    createDrillSession(catalog, picked, count)
    navigate('drill/run')
  }

  return (
    <div className="drill">
      <header className="page-head">
        <p className="eyebrow">
          <Target size={16} aria-hidden /> Domain drill
        </p>
        <h1>Target your weak domains.</h1>
        <p className="lede">
          Pick one or more domains and get a random set of questions pooled from all {catalog.mocks.length} mocks, in practice mode
          with instant explanations.
        </p>
      </header>

      {existing && (
        <div className="drill-resume">
          <Target size={18} aria-hidden />
          <span>
            You have a drill in progress ({existing.questionIds.length} questions, {existing.checked.length} checked).
          </span>
          <a className="btn btn-secondary btn-sm" href="#/drill/run">
            Resume <ArrowRight size={15} aria-hidden />
          </a>
        </div>
      )}

      <section className="panel">
        <div className="panel-head">
          <h2>1 · Choose domains</h2>
          <div className="row gap-sm">
            <button type="button" className="link-btn" onClick={() => setPicked(catalog.domains.map((d) => d.id))}>
              Select all
            </button>
            <button type="button" className="link-btn" onClick={() => setPicked([])}>
              Clear
            </button>
          </div>
        </div>
        <div className="domain-picks">
          {catalog.domains.map((d) => {
            const on = picked.includes(d.id)
            return (
              <button key={d.id} type="button" className={`domain-pick ${on ? 'on' : ''}`} aria-pressed={on} onClick={() => toggle(d.id)}>
                <span className="check" aria-hidden>
                  {on && <Check size={14} strokeWidth={3} />}
                </span>
                <span className="dp-body">
                  <span className="dp-title">
                    <strong>{d.id}</strong> {d.name}
                  </span>
                  <span className="muted small">
                    {d.weight}% of exam · {poolByDomain[d.id] ?? 0} questions
                  </span>
                </span>
              </button>
            )
          })}
        </div>
      </section>

      <section className="panel">
        <div className="panel-head">
          <h2>2 · How many questions?</h2>
        </div>
        <div className="drill-foot">
          <div className="segmented lg" role="radiogroup" aria-label="Number of questions">
            {SIZES.map((n) => (
              <button key={n} type="button" role="radio" aria-checked={size === n} className={size === n ? 'on' : ''} onClick={() => setSize(n)}>
                {n}
              </button>
            ))}
          </div>
          <p className="muted">
            {picked.length === 0
              ? 'Select at least one domain.'
              : `${count} random question${count === 1 ? '' : 's'} from a pool of ${pool}${pool < size ? ' (whole pool)' : ''}.`}
          </p>
          <button
            type="button"
            className="btn btn-primary btn-lg"
            disabled={picked.length === 0}
            onClick={() => (existing ? setConfirmReplace(true) : start())}
          >
            <Play size={17} aria-hidden /> Start drill
          </button>
        </div>
      </section>

      <Modal
        open={confirmReplace}
        title="Start a new drill?"
        onClose={() => setConfirmReplace(false)}
        actions={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setConfirmReplace(false)} data-autofocus>
              Cancel
            </button>
            <button type="button" className="btn btn-primary" onClick={start}>
              <Shuffle size={15} aria-hidden /> Replace &amp; start
            </button>
          </>
        }
      >
        <p>Your unfinished drill will be discarded. Finish it first if you want it counted in your history.</p>
      </Modal>
    </div>
  )
}
