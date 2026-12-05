import { GitBranch } from 'lucide-react'
import { api } from '../api'
import type { Ctx } from '../ctx'
import WorkflowTimeline from '../components/WorkflowTimeline'

export default function Workflows({ ctx }: { ctx: Ctx }) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <button className="btn-primary" onClick={() => ctx.run(() => api.generateWorkflow(), 'Workflow generated')}><GitBranch size={14} />Generate from all pending tasks</button>
        <span className="text-sm text-slate-500">Or use the Workflow button on a document.</span>
      </div>
      {ctx.workflows.length === 0 && <p className="text-sm text-slate-500">No workflows yet.</p>}
      {ctx.workflows.map((w) => <WorkflowTimeline key={w.id} wf={w} />)}
    </div>
  )
}
