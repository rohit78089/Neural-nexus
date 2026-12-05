import { Bell, Loader2, Search, Sparkles, User } from 'lucide-react'
import type { Health } from '../types'

interface Props {
  query: string
  onQuery: (q: string) => void
  weakCount: number
  busy: boolean
  health: Health | null
  onBell: () => void
}

export default function Topbar({ query, onQuery, weakCount, busy, health, onBell }: Props) {
  const ai = busy
    ? { text: 'Coach thinking...', cls: 'text-violet-300' }
    : health?.ai_configured
      ? { text: 'AI Coach ready', cls: 'text-emerald-300' }
      : { text: health ? 'No API key: fallback mode' : 'Backend offline', cls: 'text-amber-300' }

  return (
    <header className="flex items-center gap-4 border-b border-white/10 bg-navy-900 px-4 py-2.5">
      <div className="flex items-center gap-2 font-semibold tracking-wide text-white">
        <Sparkles size={18} className="text-violet-400" />
        NEXUS<span className="text-blue-400">FLOW</span>
        <span className="hidden rounded border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wider text-slate-300 sm:inline">
          Coach
        </span>
      </div>
      <div className="relative ml-4 max-w-md flex-1">
        <Search size={15} className="absolute left-3 top-2.5 text-slate-500" />
        <input
          className="input pl-9"
          placeholder="Search topics, quizzes, and study notes"
          value={query}
          onChange={(e) => onQuery(e.target.value)}
        />
      </div>
      <div className={`ml-auto hidden items-center gap-2 text-xs sm:flex ${ai.cls}`}>
        {busy ? <Loader2 size={14} className="animate-spin" /> : <span className="h-2 w-2 rounded-full bg-current" />}
        {ai.text}
      </div>
      <button onClick={onBell} className="btn-ghost relative" title="Weak topics needing focus">
        <Bell size={16} />
        {weakCount > 0 && (
          <span className="absolute -right-1 -top-1 rounded-full bg-red-500 px-1.5 text-[10px] text-white">
            {weakCount}
          </span>
        )}
      </button>
      <div className="flex items-center gap-2 text-sm text-slate-300">
        <span className="rounded-full bg-violet-500/20 p-1.5">
          <User size={14} />
        </span>
        <span className="hidden lg:inline">Learner</span>
      </div>
    </header>
  )
}
