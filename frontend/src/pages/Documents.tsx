import { FileText, Loader2, Sparkles, Trash2, GitBranch } from 'lucide-react'
import { useState } from 'react'
import { api } from '../api'
import type { Ctx } from '../ctx'
import DocumentUploader from '../components/DocumentUploader'

export default function Documents({ ctx }: { ctx: Ctx }) {
  const [openId, setOpenId] = useState<string | null>(null)
  const [analyzing, setAnalyzing] = useState<string | null>(null)
  const q = ctx.query.toLowerCase()
  const docs = ctx.docs.filter((d) => !q || d.filename.toLowerCase().includes(q) || (d.summary ?? '').toLowerCase().includes(q))

  const analyze = async (id: string) => {
    setAnalyzing(id)
    const r = await ctx.run(() => api.analyze(id))
    setAnalyzing(null)
    if (r) { ctx.notify(r.source === 'gemini' ? `Analyzed with Gemini: ${r.tasks.length} tasks` : `Fallback extraction (not AI): ${r.tasks.length} tasks`, r.source === 'gemini' ? 'ok' : 'err'); setOpenId(id) }
  }
  const SAMPLE = 'An investor has requested a company presentation, financial projections and a product demonstration before Friday. A meeting is expected next week.'
  const sample = async () => {
    const d = await ctx.run(() => api.addText(SAMPLE, 'Sample: investor request', 'text'))
    if (d) { await ctx.refresh(); analyze(d.id) }
  }
  const wf = async (id: string) => { const r = await ctx.run(() => api.generateWorkflow(id), 'Workflow generated'); if (r) ctx.go('workflows') }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3"><button className="btn-primary" onClick={sample}><Sparkles size={14} />Try the sample investor request</button><span className="text-xs text-slate-500">Runs through the same pipeline as your own uploads.</span></div>
      <DocumentUploader onAdded={async (id) => { await ctx.refresh(); ctx.notify('Document added'); analyze(id) }} onError={(m) => ctx.notify(m, 'err')} />
      <div className="space-y-3">
        {docs.length === 0 && <p className="text-sm text-slate-500">{ctx.docs.length ? 'No documents match your search.' : 'No documents yet.'}</p>}
        {docs.map((d) => (
          <div key={d.id} className="card p-4">
            <div className="flex flex-wrap items-center gap-3">
              <FileText size={18} className="text-blue-400" />
              <div className="min-w-0 flex-1">
                <div className="truncate font-medium text-white">{d.filename}</div>
                <div className="text-xs text-slate-400">{d.document_type} · {d.char_count.toLocaleString()} characters · {d.analyzed ? (d.analysis_source === 'gemini' ? 'AI analysis' : 'Rule-based fallback (not AI)') : 'Not analyzed'}</div>
              </div>
              <button className="btn-primary" disabled={analyzing === d.id} onClick={() => analyze(d.id)}>
                {analyzing === d.id ? <Loader2 size={14} className="animate-spin" /> : <Sparkles size={14} />}{d.analyzed ? 'Re-analyze' : 'Analyze'}
              </button>
              {d.analyzed && <button className="btn-ghost" onClick={() => wf(d.id)}><GitBranch size={14} />Workflow</button>}
              {d.analyzed && <button className="btn-ghost" onClick={() => setOpenId(openId === d.id ? null : d.id)}>{openId === d.id ? 'Hide' : 'Insights'}</button>}
              <button className="btn-ghost px-2" title="Remove" onClick={() => { if (confirm(`Remove ${d.filename} and its tasks?`)) ctx.run(() => api.deleteDocument(d.id), 'Document removed') }}><Trash2 size={14} /></button>
            </div>
            {d.analysis_note && <p className="mt-3 rounded-lg border border-amber-500/30 bg-amber-500/10 p-2 text-xs text-amber-200">{d.analysis_note}</p>}
            {openId === d.id && d.analysis && (
              <div className="mt-4 grid gap-4 border-t border-white/10 pt-4 text-sm md:grid-cols-2">
                <div className="md:col-span-2"><div className="text-xs text-slate-500">Title</div>{d.analysis.title}<div className="mt-2 text-xs text-slate-500">Summary</div>{d.analysis.summary || 'None'}</div>
                <List title="Important dates" items={d.analysis.important_dates.map((x) => `${x.date || 'date unclear'}: ${x.label}${x.uncertain ? ' (uncertain)' : ''}`)} />
                <List title="People and organizations" items={d.analysis.people_and_organizations} />
                <List title="Required deliverables" items={d.analysis.required_deliverables} />
                <List title="Risks" items={d.analysis.risks} />
                <List title="Missing information" items={d.analysis.missing_information} />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

function List({ title, items }: { title: string; items: string[] }) {
  return (
    <div><div className="mb-1 text-xs text-slate-500">{title}</div>
      {items.length === 0 ? <div className="text-slate-500">None found</div> : <ul className="list-inside list-disc space-y-0.5">{items.map((i, k) => <li key={k}>{i}</li>)}</ul>}
    </div>
  )
}
