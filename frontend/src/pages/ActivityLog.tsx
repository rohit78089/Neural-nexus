import type { Ctx } from '../ctx'

export default function ActivityLog({ ctx }: { ctx: Ctx }) {
  const counts = ctx.activity.reduce<Record<string, number>>((m, a) => ({ ...m, [a.event_type]: (m[a.event_type] ?? 0) + 1 }), {})
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2 text-xs">
        {Object.entries(counts).map(([k, v]) => <span key={k} className="glass px-3 py-1">{k.replace(/_/g, ' ')}: {v}</span>)}
      </div>
      <div className="card divide-y divide-white/5">
        {ctx.activity.length === 0 && <p className="p-4 text-sm text-slate-500">No activity yet.</p>}
        {ctx.activity.map((a) => (
          <div key={a.id} className="flex items-start justify-between gap-4 px-4 py-2.5 text-sm">
            <div><span className={`mr-2 rounded px-1.5 py-0.5 text-xs ${a.event_type === 'error' ? 'bg-red-500/20 text-red-300' : 'bg-white/10 text-slate-300'}`}>{a.event_type.replace(/_/g, ' ')}</span>{a.description}</div>
            <span className="shrink-0 text-xs text-slate-500">{new Date(a.created_at).toLocaleString()}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
