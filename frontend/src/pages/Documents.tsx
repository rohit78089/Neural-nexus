import { BrainCircuit, FileText, Trash2 } from 'lucide-react'
import { api } from '../api'
import type { Ctx } from '../ctx'
import DocumentUploader from '../components/DocumentUploader'

export default function Documents({ ctx }: { ctx: Ctx }) {
  const q = ctx.query.toLowerCase()
  const docs = ctx.docs.filter((d) => !q || d.filename.toLowerCase().includes(q) || d.preview.toLowerCase().includes(q))

  return (
    <div className="space-y-6">
      <DocumentUploader
        onAdded={async () => {
          await ctx.refresh()
          ctx.notify('Study notes added — click Diagnostic quiz to test yourself')
        }}
        onError={(m) => ctx.notify(m, 'err')}
      />
      <div className="space-y-3">
        {docs.length === 0 && (
          <p className="text-sm text-slate-500">
            {ctx.docs.length ? 'No study notes match your search.' : 'No study notes yet. Upload a PDF or paste lecture notes above.'}
          </p>
        )}
        {docs.map((d) => (
          <div key={d.id} className="card p-4">
            <div className="flex flex-wrap items-center gap-3">
              <FileText size={18} className="text-blue-400" />
              <div className="min-w-0 flex-1">
                <div className="truncate font-medium text-white">{d.filename}</div>
                <div className="text-xs text-slate-400">
                  {d.document_type} · {d.char_count.toLocaleString()} characters
                </div>
              </div>
              <button
                className="btn-primary"
                disabled={ctx.busy}
                onClick={() => ctx.launchQuiz({ document_id: d.id, topic: d.filename, num_questions: 8 })}
              >
                <BrainCircuit size={14} />Diagnostic quiz
              </button>
              <button
                className="btn-ghost px-2"
                title="Remove"
                onClick={() => {
                  if (confirm(`Remove ${d.filename}?`)) ctx.run(() => api.deleteDocument(d.id), 'Removed')
                }}
              >
                <Trash2 size={14} />
              </button>
            </div>
            {d.preview && <p className="mt-2 line-clamp-2 text-xs text-slate-400">{d.preview}</p>}
          </div>
        ))}
      </div>
    </div>
  )
}
