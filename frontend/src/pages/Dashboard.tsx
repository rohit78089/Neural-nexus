import { CheckCircle2, Clock, FileText, ListTodo, ListChecks } from 'lucide-react'
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Ctx } from '../ctx'
import StatCard from '../components/StatCard'
import PriorityBadge from '../components/PriorityBadge'

const COLORS: Record<string, string> = { Critical: '#f87171', High: '#fb923c', Medium: '#60a5fa', Low: '#94a3b8' }

export default function Dashboard({ ctx }: { ctx: Ctx }) {
  const s = ctx.stats
  if (!s) return <p className="text-slate-400">Loading...</p>
  const chart = Object.entries(s.by_priority).map(([name, value]) => ({ name, value }))
  const topTasks = ctx.tasks.filter((t) => t.status === 'pending' && (t.priority === 'Critical' || t.priority === 'High')).slice(0, 5)
  return (
    <div className="space-y-6">
      {s.documents === 0 && (
        <div className="glass flex items-center justify-between p-4 text-sm">
          <span>No documents yet. Add a PDF, an email or some text to get started.</span>
          <button className="btn-primary" onClick={() => ctx.go('documents')}>Add a document</button>
        </div>
      )}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Total documents" value={s.documents} icon={<FileText size={20} />} />
        <StatCard label="Tasks extracted" value={s.tasks} icon={<ListTodo size={20} />} tone="text-violet-400" />
        <StatCard label="Pending tasks" value={s.pending} icon={<Clock size={20} />} tone="text-amber-400" />
        <StatCard label="Completed tasks" value={s.completed} icon={<CheckCircle2 size={20} />} tone="text-emerald-400" />
      </div>
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="card p-4 lg:col-span-1">
          <h3 className="mb-3 text-sm font-semibold text-white">Pending by priority</h3>
          <div className="h-44">
            <ResponsiveContainer>
              <BarChart data={chart}>
                <XAxis dataKey="name" stroke="#64748b" fontSize={11} /><YAxis allowDecimals={false} stroke="#64748b" fontSize={11} width={24} />
                <Tooltip contentStyle={{ background: '#0b1226', border: '1px solid #1a2547' }} cursor={{ fill: 'rgba(255,255,255,0.05)' }} />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>{chart.map((c) => <Cell key={c.name} fill={COLORS[c.name]} />)}</Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card p-4">
          <h3 className="mb-3 text-sm font-semibold text-white">Upcoming deadlines</h3>
          {s.upcoming.length === 0 ? <p className="text-sm text-slate-500">No confirmed deadlines.</p> : (
            <ul className="space-y-2 text-sm">{s.upcoming.map((u) => (
              <li key={u.id} className="flex items-center justify-between gap-2"><span className="truncate">{u.title}</span><span className="shrink-0 text-xs text-slate-400">{u.due_date}</span></li>
            ))}</ul>
          )}
        </div>
        <div className="card p-4">
          <h3 className="mb-3 text-sm font-semibold text-white">Priority tasks</h3>
          {topTasks.length === 0 ? <p className="text-sm text-slate-500">No critical or high tasks pending.</p> : (
            <ul className="space-y-2 text-sm">{topTasks.map((t) => (
              <li key={t.id} className="flex items-center justify-between gap-2"><span className="truncate">{t.title}</span><PriorityBadge priority={t.priority} /></li>
            ))}</ul>
          )}
        </div>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card p-4">
          <h3 className="mb-3 text-sm font-semibold text-white">Recent documents</h3>
          {ctx.docs.length === 0 ? <p className="text-sm text-slate-500">Nothing yet.</p> : (
            <ul className="space-y-2 text-sm">{ctx.docs.slice(0, 5).map((d) => (
              <li key={d.id} className="flex items-center justify-between gap-2"><span className="truncate">{d.filename}</span>
                <span className="text-xs text-slate-400">{d.analyzed ? (d.analysis_source === 'gemini' ? 'AI analyzed' : 'rule-based') : 'not analyzed'}</span></li>
            ))}</ul>
          )}
        </div>
        <div className="card p-4">
          <h3 className="mb-3 text-sm font-semibold text-white">Recent automation activity</h3>
          {ctx.activity.length === 0 ? <p className="text-sm text-slate-500">No activity yet.</p> : (
            <ul className="space-y-2 text-sm">{ctx.activity.slice(0, 6).map((a) => (
              <li key={a.id} className="flex justify-between gap-2"><span className="truncate">{a.description}</span><span className="shrink-0 text-xs text-slate-500">{new Date(a.created_at).toLocaleTimeString()}</span></li>
            ))}</ul>
          )}
        </div>
      </div>
      <button className="btn-ghost" onClick={() => ctx.go('tasks')}><ListChecks size={14} />Open all tasks</button>
    </div>
  )
}
