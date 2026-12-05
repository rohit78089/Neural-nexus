import type { ReactNode } from 'react'

export default function StatCard({ label, value, icon, tone = 'text-blue-400' }: { label: string; value: number | string; icon: ReactNode; tone?: string }) {
  return (
    <div className="card flex items-center gap-4 p-4">
      <div className={`rounded-lg bg-white/5 p-2.5 ${tone}`}>{icon}</div>
      <div>
        <div className="text-2xl font-semibold text-white">{value}</div>
        <div className="text-xs text-slate-400">{label}</div>
      </div>
    </div>
  )
}
