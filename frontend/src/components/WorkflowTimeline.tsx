import { CheckCircle2, Circle } from 'lucide-react'
import type { Workflow } from '../types'
import PriorityBadge from './PriorityBadge'

export default function WorkflowTimeline({ wf }: { wf: Workflow }) {
  return (
    <div className="card p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div><h3 className="font-semibold text-white">{wf.title}</h3><p className="text-sm text-slate-400">{wf.objective}</p></div>
        <div className="w-44">
          <div className="mb-1 flex justify-between text-xs text-slate-400"><span>Progress</span><span>{wf.progress}%</span></div>
          <div className="h-2 rounded-full bg-white/10"><div className="h-2 rounded-full bg-gradient-to-r from-blue-500 to-violet-500 transition-all" style={{ width: `${wf.progress}%` }} /></div>
        </div>
      </div>
      <ol className="mt-5 space-y-0">
        {wf.steps.map((s, i) => {
          const done = s.status === 'completed'
          return (
            <li key={s.task_id} className="relative flex gap-4 pb-5 last:pb-0">
              {i < wf.steps.length - 1 && <span className="absolute left-[11px] top-6 h-full w-px bg-white/10" />}
              {done ? <CheckCircle2 size={24} className="z-10 shrink-0 bg-navy-800 text-emerald-400" /> : <Circle size={24} className="z-10 shrink-0 bg-navy-800 text-slate-500" />}
              <div className="min-w-0">
                <div className={`font-medium ${done ? 'text-slate-400 line-through' : 'text-white'}`}>{s.order}. {s.title}</div>
                <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-400">
                  <PriorityBadge priority={s.priority} />
                  {s.due_date && <span>Due {s.due_date}</span>}
                  {s.depends_on_steps.length > 0 && <span>after step {s.depends_on_steps.join(', ')}</span>}
                  {s.status === 'removed' && <span className="text-amber-300">task deleted</span>}
                </div>
                <div className="mt-1 text-sm text-slate-300">{s.suggested_action}</div>
              </div>
            </li>
          )
        })}
      </ol>
      <div className="mt-4 border-t border-white/10 pt-3 text-xs text-slate-400">Done when: {wf.completion_criteria}</div>
    </div>
  )
}
