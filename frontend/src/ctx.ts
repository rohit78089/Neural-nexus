import type { Activity, Doc, Health, Quiz, QuizAttempt, Stats, StudyPlan } from './types'

export interface Ctx {
  docs: Doc[]
  quizzes: Quiz[]
  attempts: QuizAttempt[]
  studyPlans: StudyPlan[]
  activity: Activity[]
  stats: Stats | null
  health: Health | null
  query: string
  busy: boolean
  activeQuiz: Quiz | null
  setActiveQuiz: (q: Quiz | null) => void
  activeAttempt: QuizAttempt | null
  setActiveAttempt: (a: QuizAttempt | null) => void
  refresh: () => Promise<void>
  run: <T>(fn: () => Promise<T>, okMsg?: string) => Promise<T | undefined>
  go: (p: string) => void
  notify: (m: string, kind?: 'ok' | 'err') => void
  launchQuiz: (opts: { topic?: string; course_id?: string; document_id?: string; difficulty?: string; num_questions?: number; focus_topics?: string[] }) => Promise<void>
}
