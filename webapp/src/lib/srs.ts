import type { CardState } from './storage'

/**
 * Leitner spaced repetition, boxes 1–5 (0 = never studied).
 * Again → box 1 (seen again this session); Hard → same box, half interval;
 * Good → next box; Easy → skip a box (at least box 3). Mastered = box ≥ 4.
 */
export type Grade = 1 | 2 | 3 | 4
const MIN = 60_000
const DAY = 86_400_000
/** interval after landing in box n (index = box) */
const INTERVAL = [0, 10 * MIN, 1 * DAY, 3 * DAY, 7 * DAY, 16 * DAY]

export function nextState(prev: CardState | undefined, g: Grade, now = Date.now()): CardState {
  const box0 = prev?.box ?? 0
  let box: number
  let delay: number
  if (g === 1) {
    box = 1
    delay = MIN
  } else if (g === 2) {
    box = Math.max(1, box0)
    delay = box <= 1 ? 10 * MIN : INTERVAL[box] / 2
  } else if (g === 3) {
    box = Math.min(5, box0 + 1)
    delay = INTERVAL[box]
  } else {
    box = Math.min(5, Math.max(3, box0 + 2))
    delay = INTERVAL[box]
  }
  return {
    box,
    due: now + delay,
    reviews: (prev?.reviews ?? 0) + 1,
    lapses: (prev?.lapses ?? 0) + (g === 1 && box0 >= 2 ? 1 : 0),
    last: now,
  }
}

export function formatDelay(ms: number): string {
  if (ms < 2 * MIN) return '<1m'
  if (ms < 60 * MIN) return `${Math.round(ms / MIN)}m`
  if (ms < DAY) return `${Math.round(ms / (60 * MIN))}h`
  return `${Math.round(ms / DAY)}d`
}

export const isDue = (s: CardState | undefined, now = Date.now()) => !s || s.due <= now
