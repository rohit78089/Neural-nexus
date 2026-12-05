import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { TopicScore } from '../types'

function barColor(pct: number): string {
  if (pct >= 80) return '#34d399'
  if (pct >= 50) return '#fbbf24'
  return '#f87171'
}

export default function TopicChart({ topics, height = 220 }: { topics: TopicScore[]; height?: number }) {
  if (topics.length === 0) {
    return <p className="text-sm text-slate-500">Complete a diagnostic quiz to see topic-wise mastery.</p>
  }
  const data = topics.map((t) => ({
    name: t.topic.length > 18 ? t.topic.slice(0, 16) + '...' : t.topic,
    fullTopic: t.topic,
    percentage: t.percentage,
    detail: `${t.correct}/${t.total} · ${t.status} (${t.risk_level})`,
  }))
  return (
    <div>
      <div className="mb-2 flex flex-wrap gap-3 text-[11px] text-slate-300">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-emerald-400" />Strong (≥80% · Low Risk)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-amber-400" />Medium (50–79% · Medium Risk)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-red-400" />Weak (&lt;50% · High Risk)
        </span>
      </div>
      <div style={{ height }}>
        <ResponsiveContainer>
          <BarChart data={data} margin={{ top: 6, right: 8, left: -12, bottom: 4 }}>
            <XAxis dataKey="name" stroke="#64748b" fontSize={11} interval={0} />
            <YAxis domain={[0, 100]} stroke="#64748b" fontSize={11} unit="%" />
            <Tooltip
              cursor={{ fill: 'rgba(255,255,255,0.04)' }}
              contentStyle={{ background: '#0b1226', border: '1px solid #1a2547', borderRadius: 8, fontSize: 12 }}
              formatter={(value: number, _name: string, item: { payload?: { fullTopic: string; detail: string } }) => [
                `${value}% · ${item.payload?.detail ?? ''}`,
                item.payload?.fullTopic ?? 'Score',
              ]}
            />
            <Bar dataKey="percentage" minPointSize={5} radius={[4, 4, 0, 0]}>
              {data.map((d) => (
                <Cell key={d.fullTopic} fill={barColor(d.percentage)} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
