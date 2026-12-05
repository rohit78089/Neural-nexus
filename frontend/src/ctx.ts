import type { Action, Activity, Doc, Health, Stats, Task, Workflow } from './types'

export interface Ctx {
  docs: Doc[]; tasks: Task[]; workflows: Workflow[]; actions: Action[]; activity: Activity[]; stats: Stats | null; health: Health | null
  query: string; busy: boolean
  refresh: () => Promise<void>
  run: <T>(fn: () => Promise<T>, okMsg?: string) => Promise<T | undefined>
  go: (p: string) => void
  notify: (m: string, kind?: 'ok' | 'err') => void
}
