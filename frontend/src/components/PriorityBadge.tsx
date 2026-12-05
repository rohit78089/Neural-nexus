import type { Priority } from '../types'

const STYLE: Record<Priority, string> = {
  Critical: 'bg-red-500/15 text-red-300 border-red-500/30',
  High: 'bg-orange-500/15 text-orange-300 border-orange-500/30',
  Medium: 'bg-blue-500/15 text-blue-300 border-blue-500/30',
  Low: 'bg-slate-500/15 text-slate-300 border-slate-500/30',
}

export default function PriorityBadge({ priority }: { priority: Priority }) {
  return <span className={`rounded-full border px-2 py-0.5 text-xs font-medium ${STYLE[priority]}`}>{priority}</span>
}
