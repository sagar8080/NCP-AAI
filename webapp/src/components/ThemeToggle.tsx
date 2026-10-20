import { useEffect, useState } from 'react'
import { Monitor, Moon, Sun } from 'lucide-react'
import { loadTheme, saveTheme, type ThemePref } from '../lib/storage'

const ORDER: ThemePref[] = ['system', 'light', 'dark']
const LABEL: Record<ThemePref, string> = { system: 'Theme: system', light: 'Theme: light', dark: 'Theme: dark' }

export function applyTheme(t: ThemePref) {
  const root = document.documentElement
  if (t === 'system') root.removeAttribute('data-theme')
  else root.setAttribute('data-theme', t)
}

export function ThemeToggle() {
  const [pref, setPref] = useState<ThemePref>(loadTheme)
  useEffect(() => {
    applyTheme(pref)
    saveTheme(pref)
  }, [pref])
  const Icon = pref === 'system' ? Monitor : pref === 'light' ? Sun : Moon
  const next = ORDER[(ORDER.indexOf(pref) + 1) % ORDER.length]
  return (
    <button
      type="button"
      className="icon-btn"
      onClick={() => setPref(next)}
      title={`${LABEL[pref]} (click for ${next})`}
      aria-label={`${LABEL[pref]}. Switch to ${next}.`}
    >
      <Icon size={18} aria-hidden />
    </button>
  )
}

/** The theme actually in effect ('light' | 'dark'), following the toggle and the OS setting. */
export function useResolvedTheme(): 'light' | 'dark' {
  const get = (): 'light' | 'dark' => {
    const attr = document.documentElement.getAttribute('data-theme')
    if (attr === 'light' || attr === 'dark') return attr
    return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  }
  const [theme, setTheme] = useState(get)
  useEffect(() => {
    const on = () => setTheme(get())
    const mo = new MutationObserver(on)
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] })
    const mq = window.matchMedia?.('(prefers-color-scheme: dark)')
    mq?.addEventListener?.('change', on)
    return () => {
      mo.disconnect()
      mq?.removeEventListener?.('change', on)
    }
  }, [])
  return theme
}
