import { useEffect, useState } from 'react'
import { AlertTriangle, Loader2 } from 'lucide-react'
import { useResolvedTheme } from './ThemeToggle'
import { CodeBlock } from './CodeBlock'

type MermaidApi = (typeof import('mermaid'))['default']

// mermaid is large: load it on first use (its own chunk) and render diagrams one at a time,
// because initialize() is global and concurrent renders can interleave.
let mermaidP: Promise<MermaidApi> | null = null
const getMermaid = () => (mermaidP ??= import('mermaid').then((m) => m.default))
let queue: Promise<unknown> = Promise.resolve()
let seq = 0

const PALETTE = {
  light: {
    background: '#ffffff',
    primaryColor: '#eef6e0',
    primaryBorderColor: '#76b900',
    primaryTextColor: '#141912',
    secondaryColor: '#f0f2ed',
    tertiaryColor: '#f7f8f5',
    lineColor: '#697263',
    textColor: '#141912',
    noteBkgColor: '#fff7e6',
    noteBorderColor: '#e0a100',
    clusterBkg: '#f5f6f3',
    clusterBorder: '#c9cfc2',
    edgeLabelBackground: '#ffffff',
  },
  dark: {
    background: '#131612',
    primaryColor: '#1f2a12',
    primaryBorderColor: '#76b900',
    primaryTextColor: '#edf0e9',
    secondaryColor: '#232821',
    tertiaryColor: '#1a1e18',
    lineColor: '#8d9786',
    textColor: '#edf0e9',
    noteBkgColor: '#2a2410',
    noteBorderColor: '#f0b429',
    clusterBkg: '#1a1e18',
    clusterBorder: '#363d32',
    edgeLabelBackground: '#131612',
  },
}

/**
 * Mermaid scales the SVG to the container (width 100%, max-width = natural width), which makes wide
 * left-to-right flowcharts unreadably small. Let it shrink to down to 60% of its natural size and
 * scroll horizontally inside its frame beyond that.
 */
function readableWidth(svg: string): string {
  return svg.replace(/^<svg([^>]*?)style="max-width:\s*([\d.]+)px;?([^"]*)"/, (_m, pre: string, w: string, rest: string) => {
    const natural = Number(w)
    return `<svg${pre}style="max-width:${natural}px;min-width:${Math.round(natural * 0.6)}px;${rest}"`
  })
}

function render(code: string, theme: 'light' | 'dark'): Promise<string> {
  const job = queue.then(async () => {
    const mermaid = await getMermaid()
    mermaid.initialize({
      startOnLoad: false,
      securityLevel: 'strict',
      suppressErrorRendering: true,
      theme: 'base',
      fontFamily: "'Inter Variable', ui-sans-serif, system-ui, sans-serif",
      themeVariables: { ...PALETTE[theme], darkMode: theme === 'dark', fontSize: '15px' },
      flowchart: { htmlLabels: true, curve: 'basis' },
    })
    const id = `mmd-${++seq}`
    try {
      const { svg } = await mermaid.render(id, code)
      return readableWidth(svg)
    } finally {
      // on a parse error mermaid can leave its temporary container behind
      document.getElementById(id)?.remove()
      document.getElementById('d' + id)?.remove()
    }
  })
  queue = job.catch(() => undefined)
  return job
}

export function Mermaid({ code }: { code: string }) {
  const theme = useResolvedTheme()
  const [state, setState] = useState<{ svg?: string; error?: string }>({})
  useEffect(() => {
    let alive = true
    render(code, theme)
      .then((svg) => alive && setState({ svg }))
      .catch((e: unknown) => alive && setState({ error: e instanceof Error ? e.message.split('\n')[0] : 'Diagram could not be rendered' }))
    return () => {
      alive = false
    }
  }, [code, theme])

  if (state.error)
    return (
      <div className="mermaid-fallback">
        <p className="mermaid-error">
          <AlertTriangle size={15} aria-hidden /> Diagram could not be rendered — showing its source.
        </p>
        <CodeBlock code={code} language="text" title="mermaid" />
      </div>
    )
  if (!state.svg)
    return (
      <div className="mermaid mermaid-loading" aria-busy="true">
        <Loader2 className="spin" size={18} aria-hidden /> Rendering diagram…
      </div>
    )
  // mermaid (securityLevel 'strict') sanitises its SVG output with DOMPurify.
  return <div className="mermaid" role="img" aria-label="Diagram" dangerouslySetInnerHTML={{ __html: state.svg }} />
}
