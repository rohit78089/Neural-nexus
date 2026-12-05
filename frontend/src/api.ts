import type { Action, Activity, Doc, Health, Stats, Task, Workflow } from './types'

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch {
    throw new Error('Cannot reach the backend. Is it running on port 8000?')
  }
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try { const j = await res.json(); if (j.detail) msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail) } catch { /* ignore */ }
    throw new Error(msg)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}
const json = (method: string, body: unknown): RequestInit => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export const api = {
  health: () => req<Health>('/api/health'),
  stats: () => req<Stats>('/api/stats'),
  documents: () => req<Doc[]>('/api/documents'),
  uploadPdf: (file: File) => { const f = new FormData(); f.append('file', file); return req<Doc>('/api/documents/upload', { method: 'POST', body: f }) },
  addText: (text: string, title: string, kind: 'text' | 'email') => req<Doc>('/api/documents/text', json('POST', { text, title, kind })),
  deleteDocument: (id: string) => req<void>(`/api/documents/${id}`, { method: 'DELETE' }),
  analyze: (document_id: string) => req<{ source: string; note: string; document: Doc; tasks: Task[] }>('/api/analyze', json('POST', { document_id })),
  tasks: () => req<Task[]>('/api/tasks'),
  patchTask: (id: string, body: Partial<Task>) => req<Task>(`/api/tasks/${id}`, json('PATCH', body)),
  deleteTask: (id: string) => req<void>(`/api/tasks/${id}`, { method: 'DELETE' }),
  workflows: () => req<Workflow[]>('/api/workflows'),
  generateWorkflow: (document_id?: string) => req<Workflow>('/api/workflows/generate', json('POST', { document_id })),
  actions: () => req<Action[]>('/api/actions'),
  generateAction: (action_type: string, scope: { document_id?: string; workflow_id?: string }) => req<Action>('/api/actions/generate', json('POST', { action_type, ...scope })),
  editAction: (id: string, content: string) => req<Action>(`/api/actions/${id}`, json('PATCH', { content })),
  approveAction: (action_id: string) => req<Action & { note: string }>('/api/actions/approve', json('POST', { action_id })),
  activity: () => req<Activity[]>('/api/activity'),
}
