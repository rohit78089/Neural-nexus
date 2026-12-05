import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import type { Ctx } from './ctx'
import type { Action, Activity, Doc, Health, Stats, Task, Workflow } from './types'
import Sidebar, { PAGES, PageId } from './components/Sidebar'
import Topbar from './components/Topbar'
import Dashboard from './pages/Dashboard'
import Documents from './pages/Documents'
import Tasks from './pages/Tasks'
import Workflows from './pages/Workflows'
import ActionCenter from './pages/ActionCenter'
import ActivityLog from './pages/ActivityLog'
import SettingsPage from './pages/SettingsPage'

export default function App() {
  const [page, setPage] = useState<PageId>(() => (PAGES.find((x) => x.id === window.location.hash.slice(1))?.id ?? 'overview') as PageId)
  const [query, setQuery] = useState('')
  const [busy, setBusy] = useState(0)
  const [toast, setToast] = useState<{ m: string; kind: 'ok' | 'err' } | null>(null)
  const [docs, setDocs] = useState<Doc[]>([])
  const [tasks, setTasks] = useState<Task[]>([])
  const [workflows, setWorkflows] = useState<Workflow[]>([])
  const [actions, setActions] = useState<Action[]>([])
  const [activity, setActivity] = useState<Activity[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [health, setHealth] = useState<Health | null>(null)
  const [offline, setOffline] = useState(false)

  const notify = useCallback((m: string, kind: 'ok' | 'err' = 'ok') => { setToast({ m, kind }); setTimeout(() => setToast(null), 5000) }, [])

  const refresh = useCallback(async () => {
    try {
      const [d, t, w, a, ac, s, h] = await Promise.all([api.documents(), api.tasks(), api.workflows(), api.actions(), api.activity(), api.stats(), api.health()])
      setDocs(d); setTasks(t); setWorkflows(w); setActions(a); setActivity(ac); setStats(s); setHealth(h); setOffline(false)
    } catch { setOffline(true); setHealth(null) }
  }, [])

  useEffect(() => { refresh() }, [refresh])

  const run = useCallback(async <T,>(fn: () => Promise<T>, okMsg?: string) => {
    setBusy((b) => b + 1)
    try { const r = await fn(); if (okMsg) notify(okMsg); return r } catch (e) { notify((e as Error).message, 'err'); return undefined } finally { setBusy((b) => b - 1); refresh() }
  }, [notify, refresh])

  const ctx: Ctx = { docs, tasks, workflows, actions, activity, stats, health, query, busy: busy > 0, refresh, run, go: (p) => setPage(p as PageId), notify }
  const title = PAGES.find((p) => p.id === page)!.label

  return (
    <div className="flex h-screen flex-col bg-gradient-to-b from-navy-950 to-navy-900">
      <Topbar query={query} onQuery={setQuery} overdue={stats?.overdue ?? 0} busy={busy > 0} health={health}
        onBell={() => { setPage('tasks'); notify(stats?.overdue ? `${stats.overdue} overdue task(s)` : 'No overdue tasks') }} />
      <div className="flex min-h-0 flex-1">
        <Sidebar page={page} onChange={setPage} />
        <main className="min-w-0 flex-1 overflow-y-auto p-6">
          <h1 className="mb-5 text-xl font-semibold text-white">{title}</h1>
          {offline && <div className="mb-4 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-200">Cannot reach the backend on port 8000. Start it, then <button className="underline" onClick={refresh}>retry</button>.</div>}
          {page === 'overview' && <Dashboard ctx={ctx} />}
          {page === 'documents' && <Documents ctx={ctx} />}
          {page === 'tasks' && <Tasks ctx={ctx} />}
          {page === 'workflows' && <Workflows ctx={ctx} />}
          {page === 'actions' && <ActionCenter ctx={ctx} />}
          {page === 'activity' && <ActivityLog ctx={ctx} />}
          {page === 'settings' && <SettingsPage ctx={ctx} />}
        </main>
      </div>
      {toast && <div className={`fixed bottom-5 right-5 max-w-sm rounded-lg border px-4 py-3 text-sm shadow-xl ${toast.kind === 'ok' ? 'border-emerald-500/40 bg-emerald-950 text-emerald-100' : 'border-red-500/40 bg-red-950 text-red-100'}`}>{toast.m}</div>}
    </div>
  )
}
