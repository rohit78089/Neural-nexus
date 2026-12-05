import { useState } from 'react'
import { Check, ChevronDown, Pencil, RotateCcw, Trash2 } from 'lucide-react'
import type { Priority, Task } from '../types'
import PriorityBadge from './PriorityBadge'

interface Props { task: Task; onPatch: (id: string, b: Partial<Task>) => void; onDelete: (id: string) => void }

export default function TaskCard({ task, onPatch, onDelete }: Props) {
  const [open, setOpen] = useState(false)
  const [edit, setEdit] = useState(false)
  const [title, setTitle] = useState(task.title)
  const [due, setDue] = useState(task.due_date ?? '')
  const [pick, setPick] = useState(task.inferred_date ?? '')
  const done = task.status === 'completed'
  const save = () => { onPatch(task.id, { title, due_date: due } as Partial<Task>); setEdit(false) }
  return (
    <div className={`card p-4 ${done ? 'opacity-60' : ''}`}>
      <div className="flex items-start gap-3">
        <button onClick={() => onPatch(task.id, { status: done ? 'pending' : 'completed' })} title={done ? 'Reopen' : 'Mark complete'}
          className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded border ${done ? 'border-emerald-400 bg-emerald-500/30 text-emerald-300' : 'border-slate-500 hover:border-blue-400'}`}>
          {done && <Check size={13} />}
        </button>
        <div className="min-w-0 flex-1">
          {edit ? (
            <div className="flex flex-wrap gap-2">
              <input className="input flex-1" value={title} onChange={(e) => setTitle(e.target.value)} />
              <input type="date" className="input w-40" value={due} onChange={(e) => setDue(e.target.value)} />
              <button className="btn-primary" onClick={save}>Save</button>
              <button className="btn-ghost" onClick={() => setEdit(false)}>Cancel</button>
            </div>
          ) : (
            <div className={`font-medium text-white ${done ? 'line-through' : ''}`}>{task.title}</div>
          )}
          <div className="mt-1.5 flex flex-wrap items-center gap-2 text-xs text-slate-400">
            <PriorityBadge priority={task.priority} />
            {task.due_date ? <span>Due {task.due_date}</span> : task.due_uncertain ? <span className="text-amber-300">{task.inferred_date ? `${task.inferred_label} (inferred, unconfirmed)` : 'Deadline unclear'}</span> : <span>No deadline</span>}
            {task.source_document && <span>from {task.source_document}</span>}
            {task.user_edited && <span className="text-violet-300">edited by you</span>}
          </div>
          {!task.due_date && task.inferred_date && task.status === 'pending' && (
            <div className="mt-2 flex flex-wrap items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 p-2 text-xs text-amber-100">
              <span>"{task.inferred_label}" was inferred from the text, not stated as a date. Please confirm the calendar date:</span>
              <input type="date" className="input !w-40 py-1 text-xs" value={pick} onChange={(e) => setPick(e.target.value)} />
              <button className="btn-primary py-1 text-xs" disabled={!pick} onClick={() => onPatch(task.id, { due_date: pick } as Partial<Task>)}>Confirm date</button>
            </div>
          )}
        </div>
        <div className="flex items-center gap-1">
          <select className="input w-24 py-1 text-xs" value={task.priority} onChange={(e) => onPatch(task.id, { priority: e.target.value as Priority })} title="Change priority">
            {['Critical', 'High', 'Medium', 'Low'].map((p) => <option key={p}>{p}</option>)}
          </select>
          <button className="btn-ghost px-2" title="Edit" onClick={() => setEdit(true)}><Pencil size={14} /></button>
          <button className="btn-ghost px-2" title="Delete" onClick={() => onDelete(task.id)}><Trash2 size={14} /></button>
          <button className="btn-ghost px-2" title="Details" onClick={() => setOpen(!open)}><ChevronDown size={14} className={open ? 'rotate-180' : ''} /></button>
        </div>
      </div>
      {open && (
        <div className="mt-3 space-y-2 border-t border-white/10 pt-3 text-sm">
          {task.description && <p className="text-slate-300">{task.description}</p>}
          <p><span className="text-slate-500">Evidence: </span><span className="italic text-slate-300">"{task.evidence || 'none provided'}"</span></p>
          <p><span className="text-slate-500">Next action: </span>{task.next_action || 'None suggested'}</p>
          {task.dependencies.length > 0 && <p><span className="text-slate-500">Depends on: </span>{task.dependencies.join(', ')}</p>}
          <p className="text-xs text-slate-500">Priority rule: {task.priority_reason}</p>
          {done && <button className="btn-ghost" onClick={() => onPatch(task.id, { status: 'pending' })}><RotateCcw size={13} />Reopen</button>}
        </div>
      )}
    </div>
  )
}
