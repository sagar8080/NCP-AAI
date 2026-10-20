export function BrandMark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden className="brand-mark">
      <rect width="32" height="32" rx="8" fill="var(--accent)" />
      <path d="M8 22V10l8 7 8-7v12" fill="none" stroke="var(--on-accent)" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="16" cy="23" r="2" fill="var(--on-accent)" />
    </svg>
  )
}

export function Brand() {
  return (
    <a href="#/home" className="brand" aria-label="NCP-AAI Mock Lab home">
      <BrandMark />
      <span className="brand-text">
        <strong>NCP-AAI</strong> <span>Mock Lab</span>
      </span>
    </a>
  )
}
