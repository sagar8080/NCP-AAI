import { motion } from 'motion/react'

/** Small circular progress indicator (0–1). */
export function ProgressRing({ value, size = 56, stroke = 6, label }: { value: number; size?: number; stroke?: number; label?: string }) {
  const v = Math.max(0, Math.min(1, value || 0))
  const r = (size - stroke) / 2
  const c = 2 * Math.PI * r
  const pctText = `${Math.round(v * 100)}%`
  return (
    <div className="pring" style={{ width: size, height: size }} role="img" aria-label={label ?? `${pctText} complete`}>
      <svg viewBox={`0 0 ${size} ${size}`} width={size} height={size} aria-hidden>
        <circle cx={size / 2} cy={size / 2} r={r} className="pring-track" strokeWidth={stroke} />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          className={`pring-fill ${v >= 1 ? 'full' : ''}`}
          strokeWidth={stroke}
          strokeDasharray={c}
          initial={{ strokeDashoffset: c }}
          animate={{ strokeDashoffset: c * (1 - v) }}
          transition={{ duration: 0.7, ease: 'easeOut' }}
        />
      </svg>
      <span className="pring-label" style={{ fontSize: Math.max(11, size * 0.24) }}>
        {pctText}
      </span>
    </div>
  )
}

/** Thin horizontal meter used in progress breakdowns. */
export function Meter({ value, tone = 'accent' }: { value: number; tone?: 'accent' | 'info' | 'warn' }) {
  const v = Math.max(0, Math.min(1, value || 0))
  return (
    <span className={`meter meter-${tone}`} aria-hidden>
      <span style={{ width: `${v * 100}%` }} />
    </span>
  )
}
