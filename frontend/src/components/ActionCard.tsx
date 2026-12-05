import { useState } from 'react'
import { Calendar, Check, Copy, Download, ShieldCheck } from 'lucide-react'
import type { Action } from '../types'

interface Props { action: Action; onSave: (id: string, c: string) => Promise<void>; onApprove: (id: string) => Promise<void> }

export default function ActionCard({ action, onSave, onApprove }: Props) {
  const [text, setText] = useState(action.content)
  const [copied, setCopied] = useState(false)
  const dirty = text !== action.content
  const copy = async () => {
    try { await navigator.clipboard.writeText(text) } catch { /* clipboard blocked */ }
    setCopied(true); setTimeout(() => setCopied(false), 1500)
  }
  return (
    <div className="card p-4">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="font-medium text-white">{action.title}</div>
        <span className={`rounded-full px-2 py-0.5 text-xs ${action.approval_status === 'approved' ? 'bg-emerald-500/15 text-emerald-300' : 'bg-amber-500/15 text-amber-300'}`}>{action.approval_status}</span>
      </div>
      <textarea className="input h-44 font-mono text-xs" value={text} onChange={(e) => setText(e.target.value)} />
      <div className="mt-3 flex flex-wrap gap-2">
        {dirty && <button className="btn-primary" onClick={() => onSave(action.id, text)}>Save edits</button>}
        <button className="btn-ghost" onClick={copy}>{copied ? <Check size={14} /> : <Copy size={14} />}{copied ? 'Copied' : 'Copy'}</button>
        {action.action_type === 'calendar' && <a className="btn-ghost" href={`/api/actions/calendar/${action.id}`} download><Download size={14} />Download .ics</a>}
        {action.action_type === 'calendar' && <span className="flex items-center gap-1 text-xs text-slate-500"><Calendar size={12} />one "YYYY-MM-DD | title" per line</span>}
        {action.approval_status !== 'approved' && <button className="btn-ghost ml-auto" disabled={dirty} onClick={() => onApprove(action.id)}><ShieldCheck size={14} />Approve</button>}
      </div>
      {action.approval_status === 'approved' && <p className="mt-2 text-xs text-slate-500">Approved. Nothing is sent automatically: no email or calendar integration is connected.</p>}
    </div>
  )
}
