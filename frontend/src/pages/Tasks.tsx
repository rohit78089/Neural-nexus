import { useState } from 'react'
import { api } from '../api'
import type { Ctx } from '../ctx'
import TaskCard from '../components/TaskCard'

const ORDER = { Critical: 0, High: 1, Medium: 2, Low: 3 }

export default function Tasks({ ctx }: { ctx: Ctx }) {
  const [status, setStatus] = useState('all')
  const [priority, setPriority] = useState('all')
  const [sort, setSort] = useState<'deadline' | 'priority' | 'newest'>('priority')
  const q = ctx.query.toLowerCase()
  let list = ctx.tasks.filter((t) => (status === 'all' || t.status === status) && (priority === 'all' || t.priority === priority)
    && (!q || t.title.toLowerCase().includes(q) || t.description.toLowerCase().includes(q)))
  list = [...list].sort((a, b) => {
    if (sort === 'deadline') return (a.due_date ?? '9999').localeCompare(b.due_date ?? '9999')
    if (sort === 'priority') return ORDER[a.priority] - ORDER[b.priority] || (a.due_date ?? '9999').localeCompare(b.due_date ?? '9999')
    return b.created_at.localeCompare(a.created_at)
  })
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        <select className="input w-36" value={status} onChange={(e) => setStatus(e.target.value)}><option value="all">All statuses</option><option value="pending">Pending</option><option value="completed">Completed</option></select>
        <select className="input w-36" value={priority} onChange={(e) => setPriority(e.target.value)}><option value="all">All priorities</option>{['Critical', 'High', 'Medium', 'Low'].map((p) => <option key={p}>{p}</option>)}</select>
        <select className="input w-44" value={sort} onChange={(e) => setSort(e.target.value as typeof sort)}><option value="priority">Sort: priority</option><option value="deadline">Sort: deadline</option><option value="newest">Sort: newest</option></select>
        <span className="ml-auto self-center text-sm text-slate-400">{list.length} task(s)</span>
      </div>
      {list.length === 0 && <p className="text-sm text-slate-500">{ctx.tasks.length ? 'No tasks match these filters.' : 'No tasks yet. Analyze a document to extract tasks.'}</p>}
      {list.map((t) => (
        <TaskCard key={t.id} task={t} onPatch={(id, b) => ctx.run(() => api.patchTask(id, b))} onDelete={(id) => ctx.run(() => api.deleteTask(id), 'Task deleted')} />
      ))}
    </div>
  )
}
