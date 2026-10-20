export type OptionKey = string

export interface Option {
  key: OptionKey
  text: string
}

export interface Question {
  id: string
  number: number
  domain: string
  subtopic: string
  type: 'single' | 'multi'
  difficulty: string
  focus: 'nvidia-implementation' | 'foundation'
  /** Official study-guide objective; subtopic above is our local teaching outline. */
  objective: string
  answer: OptionKey[]
  choose: number
  stem: string
  options: Option[]
  explanation: string
  distractors: Record<OptionKey, string>
}

export interface Mock {
  id: string
  title: string
  theme: string
  questions: Question[]
}

export interface Domain {
  id: string
  name: string
  weight: number
  perMock: number
}

export interface Catalog {
  generatedAt: string
  exam: { minutes: number; passPct: number; questionCountRange: string; price?: string }
  domains: Domain[]
  subtopics: Record<string, string>
  mocks: Mock[]
  /** Course index (module metadata only); module content is fetched lazily from data/course/Dxx.json. */
  course?: CourseIndex | null
}

// ───────────── Course ─────────────

export interface LessonMeta {
  id: string
  slug: string
  title: string
  minutes: number | null
  subtopics: string[]
}

export interface LabMeta {
  id: string
  dir: string
  title: string
  minutes: number | null
}

export interface CourseModuleMeta {
  id: string
  folder: string
  domain: string
  title: string
  weight: number | null
  hours: number | null
  objectives: string[]
  lessons: LessonMeta[]
  labs: LabMeta[]
  cardIds: string[]
  bankId: string
  counts: { lessons: number; labs: number; cards: number; questions: number }
}

export interface CourseIndex {
  generatedAt: string
  syllabus: string | null
  modules: CourseModuleMeta[]
}

export interface Lesson extends LessonMeta {
  file: string
  words: number
  body: string
}

export interface LabFile {
  path: string
  language: string
  content: string
}

export interface Lab extends LabMeta {
  /** Path relative to course/, e.g. D01-agent-architecture/labs/lab01_bounded_react */
  path: string
  subtopics: string[]
  live: string
  readme: string
  files: LabFile[]
}

export interface Flashcard {
  id: string
  number: number
  subtopic: string
  tags: string[]
  front: string
  back: string
}

export interface CourseModule {
  id: string
  folder: string
  domain: string
  title: string
  weight: number | null
  hours: number | null
  objectives: string[]
  readme: string
  lessons: Lesson[]
  labs: Lab[]
  flashcards: Flashcard[]
  bank: Mock
}

export type Mode = 'exam' | 'practice' | 'drill' | 'bank' | 'bank-test'

/** An in-progress run, autosaved to localStorage. */
export interface Session {
  contentRevision?: string
  key: string
  mode: Mode
  mockId?: string
  title: string
  questionIds: string[]
  answers: Record<string, OptionKey[]>
  flagged: string[]
  /** practice/drill: questions whose answer has been checked (locked). */
  checked: string[]
  current: number
  startedAt: number
  /** exam only: time left; the clock pauses while the page is closed. */
  remainingMs?: number
  /** time spent so far (all modes). */
  elapsedMs: number
  warned?: number[]
  /** timed runs other than the mock exam (e.g. 90-minute bank test). */
  timeLimitMs?: number
  /** course module for bank sessions (D01…). */
  moduleId?: string
  /** hash route to return to on exit. */
  exitTo?: string
}

/** A finished run, stored in attempt history. */
export interface Attempt {
  contentRevision?: string
  id: string
  mode: Mode
  mockId?: string
  title: string
  startedAt: number
  finishedAt: number
  durationMs: number
  timeLimitMs?: number
  autoSubmitted?: boolean
  questionIds: string[]
  answers: Record<string, OptionKey[]>
  flagged: string[]
  correct: number
  total: number
  moduleId?: string
}
