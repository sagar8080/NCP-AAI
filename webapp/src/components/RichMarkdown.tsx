import { memo, type ReactNode } from 'react'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeRaw from 'rehype-raw'
import rehypeSanitize, { defaultSchema } from 'rehype-sanitize'
import { ExternalLink } from 'lucide-react'
import { CodeBlock } from './CodeBlock'
import { Mermaid } from './Mermaid'

/**
 * Full markdown renderer for course content (lessons, READMEs):
 * GFM tables / task lists, fenced code with highlighting, ```mermaid diagrams,
 * and <details>/<summary> — the only raw HTML allowed through (plus <br>).
 * Other "<tag>" text in prose is escaped before parsing, then the HTML tree is
 * sanitised with a schema that only adds details/summary to the default one.
 */

const schema = {
  ...defaultSchema,
  tagNames: [...(defaultSchema.tagNames ?? []), 'details', 'summary'],
  attributes: { ...defaultSchema.attributes, details: ['open'] },
}

export const slugify = (text: string) =>
  text
    .toLowerCase()
    .replace(/[`*_~[\]()]/g, '')
    .replace(/&[a-z]+;/g, '')
    .replace(/[^\p{L}\p{N}\s-]/gu, '')
    .trim()
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-')

const ALLOWED_TAG = /^<\/?(details|summary)(\s+open)?\s*>|^<br\s*\/?>/i

/** Escape stray "<" in prose (outside fenced code and inline code spans), keep details/summary/br. */
function escapeProse(line: string): string {
  let out = ''
  let i = 0
  while (i < line.length) {
    const ch = line[i]
    if (ch === '`') {
      const run = line.slice(i).match(/^`+/)![0]
      const close = line.indexOf(run, i + run.length)
      if (close !== -1) {
        out += line.slice(i, close + run.length)
        i = close + run.length
        continue
      }
      out += run
      i += run.length
      continue
    }
    if (ch === '<') {
      const rest = line.slice(i)
      const allowed = rest.match(ALLOWED_TAG)
      if (allowed) {
        out += allowed[0]
        i += allowed[0].length
        continue
      }
      // autolinks like <https://…> stay as they are
      const auto = rest.match(/^<https?:\/\/[^>\s]+>/)
      if (auto) {
        out += auto[0]
        i += auto[0].length
        continue
      }
      out += '&lt;'
      i++
      continue
    }
    out += ch
    i++
  }
  return out
}

/**
 * Prepare markdown: strip the leading H1 (rendered by the page), escape stray tags, and put
 * <details> blocks on their own lines with blank lines around the body so its markdown is parsed.
 */
export function prepareMarkdown(src: string, { stripH1 = true } = {}): string {
  const lines = src.replace(/\r\n/g, '\n').split('\n')
  const out: string[] = []
  let fence: string | null = null
  let strippedH1 = !stripH1
  for (const line of lines) {
    const f = line.match(/^\s*(```+|~~~+)/)
    if (fence) {
      out.push(line)
      if (f && line.trim().startsWith(fence)) fence = null
      continue
    }
    if (f) {
      fence = f[1]
      out.push(line)
      continue
    }
    if (!strippedH1 && /^#\s+/.test(line)) {
      strippedH1 = true
      continue
    }
    if (line.trim()) strippedH1 = true
    let l = escapeProse(line)
    if (/<details/i.test(l)) {
      l = l
        .replace(/\s*<details(\s+open)?>\s*/gi, (_m, open) => `\n\n<details${open ?? ''}>\n`)
        .replace(/<summary>([\s\S]*?)<\/summary>\s*/gi, '<summary>$1</summary>\n\n')
        .replace(/\s*<\/details>\s*/gi, '\n\n</details>\n\n')
    } else if (/^\s*<\/details>\s*$/i.test(l)) l = '\n</details>\n'
    out.push(l)
  }
  return out.join('\n')
}

type HastNode = { type: string; value?: string; tagName?: string; properties?: Record<string, unknown>; children?: HastNode[] }
const hastText = (n: HastNode | undefined): string =>
  !n ? '' : n.type === 'text' ? n.value ?? '' : (n.children ?? []).map(hastText).join('')

/** h2 headings of a markdown source (outside code fences), for a table of contents. */
export function extractHeadings(src: string, depth = 2): { id: string; text: string }[] {
  const out: { id: string; text: string }[] = []
  let fence = false
  const re = new RegExp(`^#{${depth}}\\s+(.+?)\\s*#*\\s*$`)
  for (const line of src.split('\n')) {
    if (/^\s*(```|~~~)/.test(line)) fence = !fence
    if (fence) continue
    const m = line.match(re)
    if (m) {
      const text = m[1].replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/[`*_]/g, '')
      out.push({ id: slugify(text), text })
    }
  }
  return out
}

export interface LinkResolver {
  (href: string): { href: string; external?: boolean } | null
}

interface Props {
  source: string
  className?: string
  stripH1?: boolean
  resolveLink?: LinkResolver
}

function scrollToId(id: string) {
  const el = document.getElementById(id)
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function RichMarkdownImpl({ source, className, stripH1 = true, resolveLink }: Props) {
  const heading =
    (Tag: 'h2' | 'h3' | 'h4') =>
    ({ node, children }: { node?: unknown; children?: ReactNode }) => {
      const id = slugify(hastText(node as HastNode))
      return (
        <Tag id={id}>
          {children}
        </Tag>
      )
    }
  const components: Components = {
    h1: ({ children }) => <h2>{children}</h2>,
    h2: heading('h2'),
    h3: heading('h3'),
    h4: heading('h4'),
    pre: ({ node }) => {
      const code = (node as HastNode | undefined)?.children?.find((c) => c.tagName === 'code')
      const cls = (code?.properties?.className as string[] | undefined) ?? []
      const lang = cls.find((c) => c.startsWith('language-'))?.slice(9)
      const text = hastText(code)
      if (lang === 'mermaid') return <Mermaid code={text.trim()} />
      return <CodeBlock code={text} language={lang} />
    },
    table: ({ children }) => (
      <div className="table-wrap" tabIndex={0}>
        <table>{children}</table>
      </div>
    ),
    a: ({ href = '', children }) => {
      if (href.startsWith('#')) {
        const id = slugify(decodeURIComponent(href.slice(1)))
        return (
          <a
            href={`#${id}`}
            onClick={(e) => {
              e.preventDefault()
              scrollToId(id)
            }}
          >
            {children}
          </a>
        )
      }
      if (/^(https?:)?\/\//i.test(href) || href.startsWith('mailto:'))
        return (
          <a href={href} target="_blank" rel="noopener noreferrer" className="ext">
            {children}
            <ExternalLink size={12} aria-hidden className="ext-ic" />
          </a>
        )
      const r = resolveLink?.(href)
      if (r) return r.external ? <a href={r.href} target="_blank" rel="noopener noreferrer">{children}</a> : <a href={r.href}>{children}</a>
      return (
        <span className="dead-link" title={href}>
          {children}
        </span>
      )
    },
    img: ({ alt }) => <span className="muted">[{alt || 'image'}]</span>,
  }
  return (
    <div className={`prose ${className ?? ''}`}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeRaw, [rehypeSanitize, schema]]} components={components}>
        {prepareMarkdown(source, { stripH1 })}
      </ReactMarkdown>
    </div>
  )
}

export const RichMarkdown = memo(RichMarkdownImpl)

/**
 * Map a relative link inside course markdown to an app route.
 * `base` is the file's folder relative to course/, e.g. "D01-agent-architecture/lessons/".
 */
export function courseLinkResolver(base: string, folders: Record<string, string>): LinkResolver {
  return (href) => {
    if (/^[a-z]+:/i.test(href)) return null
    let path: string
    try {
      path = decodeURIComponent(new URL(href, 'https://course.local/' + base).pathname.slice(1))
    } catch {
      return null
    }
    path = path.replace(/#.*$/, '')
    const [folder, ...rest] = path.split('/')
    const moduleId = folders[folder]
    if (!moduleId) return null
    const r = rest.join('/')
    if (!r || r === 'README.md') return { href: `#/course/${moduleId}` }
    let m = r.match(/^lessons\/([^/]+)\.md$/)
    if (m) return { href: `#/course/${moduleId}/lessons/${m[1]}` }
    m = r.match(/^labs\/([^/]+)(\/.*)?$/)
    if (m) return { href: `#/course/${moduleId}/labs/${m[1]}` }
    if (r === 'flashcards.md') return { href: `#/course/${moduleId}/flashcards` }
    if (r === 'questions.md') return { href: `#/course/${moduleId}/bank` }
    return null
  }
}
