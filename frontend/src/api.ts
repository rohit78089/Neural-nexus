import type { Activity, CatalogResponse, Doc, Health, Preset, Quiz, QuizAttempt, Stats, StudyPlan } from './types'

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch {
    throw new Error('Cannot reach the backend. Is it running on port 8000?')
  }
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const j = await res.json()
      if (j.detail) msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail)
    } catch { /* ignore */ }
    throw new Error(msg)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

export const api = {
  health: () => req<Health>('/api/health'),
  stats: () => req<Stats>('/api/stats'),
  activity: () => req<Activity[]>('/api/activity'),
  documents: () => req<Doc[]>('/api/documents'),
  uploadPdf: (file: File) => {
    const f = new FormData()
    f.append('file', file)
    return req<Doc>('/api/documents/upload', { method: 'POST', body: f })
  },
  addText: (text: string, title: string) =>
    req<Doc>('/api/documents/text', json('POST', { text, title, kind: 'text' })),
  deleteDocument: (id: string) => req<void>(`/api/documents/${id}`, { method: 'DELETE' }),

  presets: () => req<Preset[]>('/api/coach/presets'),
  catalog: (params?: { q?: string; category?: string }) => {
    const sp = new URLSearchParams()
    if (params?.q) sp.set('q', params.q)
    if (params?.category) sp.set('category', params.category)
    const qs = sp.toString()
    return req<CatalogResponse>(`/api/coach/catalog${qs ? `?${qs}` : ''}`)
  },
  generateQuiz: (body: { topic?: string; course_id?: string; document_id?: string; difficulty?: string; num_questions?: number; focus_topics?: string[] }) =>
    req<Quiz>('/api/coach/quiz/generate', json('POST', body)),
  quizzes: () => req<Quiz[]>('/api/coach/quizzes'),
  submitQuiz: (quiz_id: string, answers: Record<string, number>) =>
    req<QuizAttempt>('/api/coach/quiz/submit', json('POST', { quiz_id, answers })),
  attempts: () => req<QuizAttempt[]>('/api/coach/attempts'),
  attempt: (id: string) => req<QuizAttempt>(`/api/coach/attempts/${id}`),
  generateStudyPlan: (attempt_id: string, regenerate = false) =>
    req<StudyPlan>('/api/coach/study-plan/generate', json('POST', { attempt_id, regenerate })),
  studyPlans: () => req<StudyPlan[]>('/api/coach/study-plans'),
  toggleStudyStep: (plan_id: string, step_order: number, completed: boolean) =>
    req<StudyPlan>(`/api/coach/study-plans/${plan_id}/steps/${step_order}`, json('PATCH', { completed })),
}
