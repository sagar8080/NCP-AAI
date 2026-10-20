import { useEffect, useState } from 'react'

export type Route =
  | { name: 'home' }
  | { name: 'exam'; mockId: string }
  | { name: 'practice'; mockId: string }
  | { name: 'drill'; preselect: string[] }
  | { name: 'drill-run' }
  | { name: 'results'; attemptId: string }
  | { name: 'course' }
  | { name: 'genl'; section: string }
  | { name: 'module'; moduleId: string; tab: ModuleTab; item?: string }
  | { name: 'bank'; moduleId: string }
  | { name: 'bank-test'; moduleId: string }
  | { name: 'notfound'; path: string }

export type ModuleTab = 'overview' | 'lessons' | 'labs' | 'flashcards' | 'bank'
const TABS: ModuleTab[] = ['overview', 'lessons', 'labs', 'flashcards', 'bank']

/** "D1", "d01", "D01" → "D01" */
export const normModuleId = (raw: string) => {
  const m = raw.match(/^d?(\d{1,2})$/i)
  return m ? `D${m[1].padStart(2, '0')}` : raw
}

export function parseHash(hash: string): Route {
  const path = hash.replace(/^#\/?/, '').replace(/\/+$/, '')
  const parts = path.split('?')[0].split('/')
  const [head, arg] = parts
  switch (head) {
    case '':
    case 'home':
      return { name: 'home' }
    case 'exam':
      return arg ? { name: 'exam', mockId: decodeURIComponent(arg) } : { name: 'home' }
    case 'practice':
      return arg ? { name: 'practice', mockId: decodeURIComponent(arg) } : { name: 'home' }
    case 'drill':
      return arg === 'run'
        ? { name: 'drill-run' }
        : { name: 'drill', preselect: arg ? decodeURIComponent(arg).split(',').filter(Boolean) : [] }
    case 'results':
      return arg ? { name: 'results', attemptId: decodeURIComponent(arg) } : { name: 'home' }
    case 'genl':
      return { name: 'genl', section: arg ? decodeURIComponent(arg) : 'overview' }
    case 'course': {
      if (!arg) return { name: 'course' }
      const tab = (TABS as string[]).includes(parts[2]) ? (parts[2] as ModuleTab) : parts[2] ? null : 'overview'
      if (!tab) return { name: 'notfound', path }
      const item = parts[3] ? decodeURIComponent(parts[3]) : undefined
      return { name: 'module', moduleId: normModuleId(decodeURIComponent(arg)), tab, item }
    }
    case 'bank':
      return arg ? { name: 'bank', moduleId: normModuleId(decodeURIComponent(arg)) } : { name: 'course' }
    case 'bank-test':
      return arg ? { name: 'bank-test', moduleId: normModuleId(decodeURIComponent(arg)) } : { name: 'course' }
    default:
      return { name: 'notfound', path }
  }
}

export const navigate = (path: string) => {
  window.location.hash = '#/' + path.replace(/^#?\/?/, '')
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parseHash(window.location.hash))
  useEffect(() => {
    const on = () => {
      setRoute(parseHash(window.location.hash))
      window.scrollTo({ top: 0 })
    }
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return route
}
