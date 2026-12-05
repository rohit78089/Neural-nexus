import { useRef, useState } from 'react'
import { Loader2, Upload } from 'lucide-react'
import { api } from '../api'

export default function DocumentUploader({ onAdded, onError }: { onAdded: (id: string) => void; onError: (m: string) => void }) {
  const [mode, setMode] = useState<'pdf' | 'text'>('pdf')
  const [text, setText] = useState('')
  const [title, setTitle] = useState('')
  const [busy, setBusy] = useState(false)
  const [drag, setDrag] = useState(false)
  const fileRef = useRef<HTMLInputElement>(null)

  const run = async (fn: () => Promise<{ id: string }>) => {
    setBusy(true)
    try {
      const d = await fn()
      setText('')
      setTitle('')
      onAdded(d.id)
    } catch (e) {
      onError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const pickFile = (f?: File | null) => {
    if (f) run(() => api.uploadPdf(f))
  }

  return (
    <div className="card p-4">
      <div className="mb-3 flex gap-2">
        <button onClick={() => setMode('pdf')} className={mode === 'pdf' ? 'btn-primary' : 'btn-ghost'}>
          Upload PDF
        </button>
        <button onClick={() => setMode('text')} className={mode === 'text' ? 'btn-primary' : 'btn-ghost'}>
          Paste study notes
        </button>
      </div>
      {mode === 'pdf' ? (
        <div
          onDragOver={(e) => { e.preventDefault(); setDrag(true) }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); pickFile(e.dataTransfer.files[0]) }}
          onClick={() => fileRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center gap-2 rounded-lg border border-dashed p-8 text-sm text-slate-400 transition ${
            drag ? 'border-blue-400 bg-blue-500/10' : 'border-white/20 hover:border-blue-400'
          }`}
        >
          {busy ? <Loader2 className="animate-spin" /> : <Upload />}
          <span>Drop a syllabus or lecture PDF here or click to choose (max 10 MB, selectable text)</span>
          <input
            ref={fileRef}
            type="file"
            accept="application/pdf,.pdf"
            hidden
            onChange={(e) => { pickFile(e.target.files?.[0]); e.target.value = '' }}
          />
        </div>
      ) : (
        <div className="space-y-2">
          <input
            className="input"
            placeholder="Topic or title (optional)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <textarea
            className="input h-40"
            placeholder="Paste lecture notes, syllabus topics, or study material here"
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          <button
            className="btn-primary"
            disabled={busy || text.trim().length < 10}
            onClick={() => run(() => api.addText(text, title))}
          >
            {busy && <Loader2 size={14} className="animate-spin" />}Add study notes
          </button>
        </div>
      )}
    </div>
  )
}
