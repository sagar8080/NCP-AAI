import { useEffect, useRef, useState } from 'react'
import { Highlight, Prism, type PrismTheme } from 'prism-react-renderer'
import { Check, Copy } from 'lucide-react'

// prism-react-renderer bundles python/yaml/json/markdown but not bash, colang or ini/toml:
// add small grammars so lab commands and Guardrails configs get basic colouring.
type Grammar = Record<string, unknown>
const langs = Prism.languages as unknown as Record<string, Grammar>
if (!langs.bash) {
  langs.bash = {
    comment: { pattern: /(^|[^"{\\$])#.*/, lookbehind: true },
    string: { pattern: /"(?:\\.|[^"\\])*"|'[^']*'/, greedy: true },
    variable: /\$(?:\w+|\{[^}]+\})|\b[A-Z_][A-Z0-9_]*(?==)/,
    function: { pattern: /(^|[\s;|&(])(?:cd|pip|python|python3|pytest|export|echo|curl|docker|kubectl|helm|nat|git|npm|uv|source|cat|mkdir|ls|nvidia-smi)(?=\s|$)/m, lookbehind: true },
    keyword: /\b(?:if|then|else|fi|for|in|do|done|while|case|esac|function|return)\b/,
    operator: /&&|\|\||[|;<>]|\\$/m,
    number: /\b\d+(?:\.\d+)?\b/,
  }
  langs.sh = langs.shell = langs.console = langs.bash
}
if (!langs.colang) {
  langs.colang = {
    comment: /#.*/,
    string: { pattern: /"(?:\\.|[^"\\])*"/, greedy: true },
    keyword: /\b(?:define|flow|subflow|user|bot|execute|if|else|when|or|and|not|stop|abort|return|await|match|send|start|activate|import)\b/,
    variable: /\$\w+/,
    operator: /[=<>!]=?|\+|-/,
    punctuation: /[()[\]{}:,.]/,
  }
}
if (!langs.ini) {
  langs.ini = {
    comment: /^[ \t]*[#;].*/m,
    section: { pattern: /^[ \t]*\[.+\]/m, alias: 'keyword' },
    key: { pattern: /^[ \t]*[^\s=]+(?=[ \t]*=)/m, alias: 'property' },
    string: /"(?:\\.|[^"\\])*"|'[^']*'/,
    number: /\b\d+(?:\.\d+)?\b/,
    boolean: /\b(?:true|false)\b/,
  }
  langs.toml = langs.cfg = langs.ini
}

// Colours come from CSS variables, so one theme object serves light and dark.
const theme: PrismTheme = {
  plain: { color: 'var(--code-fg)', backgroundColor: 'transparent' },
  styles: [
    { types: ['comment', 'prolog', 'doctype', 'cdata'], style: { color: 'var(--code-comment)', fontStyle: 'italic' } },
    { types: ['keyword', 'boolean', 'important', 'atrule', 'selector'], style: { color: 'var(--code-keyword)' } },
    { types: ['string', 'char', 'attr-value', 'inserted', 'regex'], style: { color: 'var(--code-string)' } },
    { types: ['number', 'constant', 'symbol', 'null'], style: { color: 'var(--code-number)' } },
    { types: ['function', 'class-name', 'builtin'], style: { color: 'var(--code-fn)' } },
    { types: ['property', 'key', 'tag', 'attr-name', 'variable', 'parameter', 'section'], style: { color: 'var(--code-prop)' } },
    { types: ['operator', 'punctuation'], style: { color: 'var(--code-punct)' } },
    { types: ['decorator', 'annotation', 'deleted'], style: { color: 'var(--code-deco)' } },
  ],
}

const ALIAS: Record<string, string> = { py: 'python', yml: 'yaml', shell: 'bash', sh: 'bash', md: 'markdown', text: 'text', txt: 'text', plaintext: 'text', co: 'colang' }
const normLang = (l?: string) => {
  const k = (l || 'text').toLowerCase()
  const a = ALIAS[k] ?? k
  return langs[a] ? a : 'text'
}
const LABEL: Record<string, string> = { python: 'Python', yaml: 'YAML', bash: 'Shell', json: 'JSON', markdown: 'Markdown', colang: 'Colang', text: 'Text', ini: 'INI', toml: 'TOML' }

export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    try {
      const ta = document.createElement('textarea')
      ta.value = text
      ta.setAttribute('readonly', '')
      ta.style.position = 'fixed'
      ta.style.opacity = '0'
      document.body.appendChild(ta)
      ta.select()
      const ok = document.execCommand('copy')
      ta.remove()
      return ok
    } catch {
      return false
    }
  }
}

export function CopyButton({ text, label = 'Copy', className = '' }: { text: string; label?: string; className?: string }) {
  const [state, setState] = useState<'idle' | 'ok' | 'fail'>('idle')
  const t = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(t.current), [])
  return (
    <button
      type="button"
      className={`copy-btn ${state} ${className}`}
      onClick={async () => {
        const ok = await copyText(text)
        setState(ok ? 'ok' : 'fail')
        window.clearTimeout(t.current)
        t.current = window.setTimeout(() => setState('idle'), 1600)
      }}
      aria-label={label}
      title={label}
    >
      {state === 'ok' ? <Check size={14} aria-hidden /> : <Copy size={14} aria-hidden />}
      <span>{state === 'ok' ? 'Copied' : state === 'fail' ? 'Press ⌘C' : 'Copy'}</span>
    </button>
  )
}

interface Props {
  code: string
  language?: string
  /** header label (file name); defaults to the language */
  title?: string
  lineNumbers?: boolean
  className?: string
}

export function CodeBlock({ code, language, title, lineNumbers = false, className = '' }: Props) {
  const lang = normLang(language)
  const src = code.replace(/\n$/, '')
  return (
    <figure className={`code-block ${className}`}>
      <figcaption className="code-head">
        <span className="code-lang">{title ?? LABEL[lang] ?? lang}</span>
        <CopyButton text={src} label={`Copy ${title ?? 'code'}`} />
      </figcaption>
      <Highlight code={src} language={lang} theme={theme}>
        {({ className: cls, style, tokens, getLineProps, getTokenProps }) => (
          <pre className={`${cls} ${lineNumbers ? 'with-lines' : ''}`} style={style} tabIndex={0}>
            <code>
              {tokens.map((line, i) => {
                const { key: _k, ...lineProps } = getLineProps({ line, key: i }) as ReturnType<typeof getLineProps> & { key?: unknown }
                void _k
                return (
                  <span key={i} {...lineProps} className={`${lineProps.className ?? ''} code-line`}>
                    {lineNumbers && (
                      <span className="ln" aria-hidden>
                        {i + 1}
                      </span>
                    )}
                    {line.map((token, j) => {
                      const { key: _tk, ...tp } = getTokenProps({ token, key: j }) as ReturnType<typeof getTokenProps> & { key?: unknown }
                      void _tk
                      return <span key={j} {...tp} />
                    })}
                    {'\n'}
                  </span>
                )
              })}
            </code>
          </pre>
        )}
      </Highlight>
    </figure>
  )
}
