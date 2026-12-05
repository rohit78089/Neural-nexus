import { useState } from 'react'
import { api } from '../api'
import type { Ctx } from '../ctx'
import ActionCard from '../components/ActionCard'

const TYPES = [
  ['email_draft', 'Email draft'], ['checklist', 'Checklist'], ['meeting_prep', 'Meeting prep'], ['calendar', 'Calendar reminders'], ['followup', 'Follow-up message'],
]

export default function ActionCenter({ ctx }: { ctx: Ctx }) {
  const [scope, setScope] = useState('')
  const make = (type: string) => {
    const s = scope.startsWith('wf_') ? { workflow_id: scope } : scope ? { document_id: scope } : {}
    ctx.run(() => api.generateAction(type, s), 'Generated')
  }
  return (
    <div className="space-y-4">
      <div className="card space-y-3 p-4">
        <div className="text-sm text-slate-400">Generate content from</div>
        <select className="input max-w-md" value={scope} onChange={(e) => setScope(e.target.value)}>
          <option value="">All tasks</option>
          {ctx.docs.map((d) => <option key={d.id} value={d.id}>Document: {d.filename}</option>)}
          {ctx.workflows.map((w) => <option key={w.id} value={w.id}>Workflow: {w.title}</option>)}
        </select>
        <div className="flex flex-wrap gap-2">{TYPES.map(([t, l]) => <button key={t} className="btn-primary" onClick={() => make(t)}>{l}</button>)}</div>
        <p className="text-xs text-amber-200/80">Calendar reminders only include tasks whose date you have confirmed (My Tasks, Confirm date).</p>
        <p className="text-xs text-slate-500">Drafts are built from your extracted tasks. Nothing is sent anywhere. Placeholders like [Recipient name] are for you to fill in.</p>
      </div>
      {ctx.actions.length === 0 && <p className="text-sm text-slate-500">No generated content yet.</p>}
      {ctx.actions.map((a) => (
        <ActionCard key={a.id + a.content.length} action={a}
          onSave={async (id, c) => { await ctx.run(() => api.editAction(id, c), 'Saved') }}
          onApprove={async (id) => { await ctx.run(() => api.approveAction(id), 'Approved (nothing was sent)') }} />
      ))}
    </div>
  )
}
