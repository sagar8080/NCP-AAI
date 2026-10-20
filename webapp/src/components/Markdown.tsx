import { Fragment, type ReactNode } from 'react'

/**
 * Tiny, safe markdown renderer: paragraphs, numbered / bulleted lists,
 * `inline code`, **bold**, *italic* / _italic_, and HTTP(S) reference links. Output is React elements only —
 * source text is never injected as HTML.
 */

const INLINE = /(`[^`]+`|\[[^\]\n]+\]\(https?:\/\/[^\s)]+\)|\*\*(?:[^*]|\*(?!\*))+\*\*|__[^_]+__|\*[^*\s](?:[^*]*[^*\s])?\*|(?<![\w])_[^_\s](?:[^_]*[^_\s])?_(?![\w]))/g

export function renderInline(text: string, keyPrefix = 'i'): ReactNode[] {
  const out: ReactNode[] = []
  let last = 0
  let n = 0
  for (const m of text.matchAll(INLINE)) {
    const tok = m[0]
    const at = m.index ?? 0
    if (at > last) out.push(text.slice(last, at))
    const key = `${keyPrefix}-${n++}`
    if (tok.startsWith('`')) out.push(<code key={key}>{tok.slice(1, -1)}</code>)
    else if (tok.startsWith('[')) {
      const link = tok.match(/^\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)$/)!
      out.push(<a key={key} href={link[2]} target="_blank" rel="noopener noreferrer">{link[1]}</a>)
    } else if (tok.startsWith('**') || tok.startsWith('__'))
      out.push(<strong key={key}>{renderInline(tok.slice(2, -2), key)}</strong>)
    else out.push(<em key={key}>{renderInline(tok.slice(1, -1), key)}</em>)
    last = at + tok.length
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

type Block =
  | { kind: 'p'; lines: string[] }
  | { kind: 'ol'; start: number; items: string[] }
  | { kind: 'ul'; items: string[] }

const OL = /^\s{0,3}(\d+)[.)]\s+(.*)$/
const UL = /^\s{0,3}[-*+]\s+(.*)$/

function parseBlocks(src: string): Block[] {
  const blocks: Block[] = []
  let cur: Block | null = null
  const flush = () => {
    if (cur) blocks.push(cur)
    cur = null
  }
  for (const raw of src.replace(/\r\n/g, '\n').split('\n')) {
    const line = raw.trimEnd()
    if (!line.trim()) {
      flush()
      continue
    }
    const ol = line.match(OL)
    const ul = !ol && line.match(UL)
    if (ol) {
      if (cur?.kind !== 'ol') {
        flush()
        cur = { kind: 'ol', start: Number(ol[1]), items: [] }
      }
      cur.items.push(ol[2])
    } else if (ul) {
      if (cur?.kind !== 'ul') {
        flush()
        cur = { kind: 'ul', items: [] }
      }
      cur.items.push(ul[1])
    } else if (cur && cur.kind !== 'p' && /^\s+/.test(raw)) {
      cur.items[cur.items.length - 1] += ' ' + line.trim()
    } else {
      if (cur?.kind !== 'p') {
        flush()
        cur = { kind: 'p', lines: [] }
      }
      cur.lines.push(line.trim())
    }
  }
  flush()
  return blocks
}

export function Markdown({ source, className }: { source: string; className?: string }) {
  const blocks = parseBlocks(source)
  return (
    <div className={className ? `md ${className}` : 'md'}>
      {blocks.map((b, i) => {
        const k = `b${i}`
        if (b.kind === 'p')
          return (
            <p key={k}>
              {b.lines.map((l, j) => (
                <Fragment key={j}>
                  {j > 0 && ' '}
                  {renderInline(l, `${k}-${j}`)}
                </Fragment>
              ))}
            </p>
          )
        if (b.kind === 'ol')
          return (
            <ol key={k} start={b.start}>
              {b.items.map((it, j) => (
                <li key={j}>{renderInline(it, `${k}-${j}`)}</li>
              ))}
            </ol>
          )
        return (
          <ul key={k}>
            {b.items.map((it, j) => (
              <li key={j}>{renderInline(it, `${k}-${j}`)}</li>
            ))}
          </ul>
        )
      })}
    </div>
  )
}

export function Inline({ text }: { text: string }) {
  return <>{renderInline(text)}</>
}
