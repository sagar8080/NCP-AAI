import { motion } from 'motion/react'
import { band } from '../lib/scoring'

export interface BarRow {
  id: string
  label: string
  weight?: number
  correct: number
  total: number
}

/** Horizontal accuracy bars with a 70% target marker; colour by band (<60 / 60–75 / >75). */
export function DomainBars({ rows, target = 70, emptyLabel = 'No data yet' }: { rows: BarRow[]; target?: number; emptyLabel?: string }) {
  return (
    <ul className="bars">
      {rows.map((r) => {
        const has = r.total > 0
        const p = has ? Math.round((100 * r.correct) / r.total) : 0
        return (
          <li key={r.id} className={`bar-row ${has ? 'band-' + band(p) : 'band-none'}`}>
            <div className="bar-label">
              <span className="bar-id">{r.id}</span>
              <span className="bar-name" title={r.label}>{r.label}</span>
              {r.weight != null && <span className="bar-weight">{r.weight}%</span>}
            </div>
            <div className="bar-track" role="img" aria-label={has ? `${r.id}: ${p}% (${r.correct} of ${r.total})` : `${r.id}: ${emptyLabel}`}>
              <motion.div className="bar-fill" initial={{ width: 0 }} animate={{ width: `${p}%` }} transition={{ duration: 0.6, ease: 'easeOut' }} />
              <span className="bar-target" style={{ left: `${target}%` }} aria-hidden />
            </div>
            <div className="bar-value">
              {has ? (
                <>
                  <strong>{p}%</strong> <span>{r.correct}/{r.total}</span>
                </>
              ) : (
                <span className="muted">—</span>
              )}
            </div>
          </li>
        )
      })}
    </ul>
  )
}
