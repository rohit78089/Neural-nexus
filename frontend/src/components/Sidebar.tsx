import { Activity, BookOpen, BrainCircuit, LayoutDashboard, ListChecks, Settings } from 'lucide-react'

export const PAGES = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'coach', label: 'Diagnostic Quiz', icon: BrainCircuit },
  { id: 'study-plan', label: 'Study Plan', icon: ListChecks },
  { id: 'documents', label: 'Study Notes', icon: BookOpen },
  { id: 'activity', label: 'Activity Log', icon: Activity },
  { id: 'settings', label: 'Settings', icon: Settings },
] as const

export type PageId = (typeof PAGES)[number]['id']

export default function Sidebar({ page, onChange }: { page: PageId; onChange: (p: PageId) => void }) {
  return (
    <nav className="flex w-14 shrink-0 flex-col gap-1 border-r border-white/10 bg-navy-900 p-2 md:w-56 md:p-3">
      {PAGES.map(({ id, label, icon: Icon }) => (
        <button
          key={id}
          onClick={() => onChange(id)}
          title={label}
          className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition ${
            page === id
              ? 'bg-gradient-to-r from-blue-500/20 to-violet-500/20 text-white'
              : 'text-slate-400 hover:bg-white/5 hover:text-slate-200'
          }`}
        >
          <Icon size={18} />
          <span className="hidden md:inline">{label}</span>
        </button>
      ))}
    </nav>
  )
}
